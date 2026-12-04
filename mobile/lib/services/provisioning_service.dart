// Estado do ecrã "Configurar recetor": procura e liga por BLE ou cabo, envia a
// configuração, o modelo e o firmware.

import 'dart:async';
import 'dart:io';

import 'package:device_info_plus/device_info_plus.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_blue_plus/flutter_blue_plus.dart';
import 'package:permission_handler/permission_handler.dart';

import 'ble_provisioning_link.dart';
import 'provisioning_client.dart';
import 'provisioning_files.dart';
import 'provisioning_protocol.dart';
import 'usb_provisioning_link.dart';

/// Regista na API o recetor que está a ser configurado e devolve o token dele.
typedef ClaimReceiver =
    Future<String> Function({
      required String deviceId,
      required String roomId,
      required String roomName,
      required String labelProof,
    });

/// O que se verifica ao guardar a configuração, por ordem.
enum SetupCheck { account, send, wifi, server }

class ProvisioningService extends ChangeNotifier {
  static const scanDuration = Duration(seconds: 12);

  /// O recetor sai da configuração ao fim de 10 minutos sem pedidos.
  static const keepAlivePeriod = Duration(seconds: 60);
  static const _attempts = 4;

  final List<ScanResult> devices = [];
  ProvInfo? info;
  String message = 'Escolha como ligar ao recetor.';
  bool busy = false;
  bool failed = false;
  bool finished = false;
  bool scanned = false;
  bool permissionsPermanentlyDenied = false;

  /// Parte já enviada do ficheiro, de 0 a 1. Nulo fora de um envio.
  double? progress;

  /// Verificações da última vez que se guardou.
  final Set<SetupCheck> passedChecks = {};
  SetupCheck? currentCheck;
  SetupCheck? failedCheck;

  Timer? _keepAlive;
  Future<void>? _ping;

  ProvisioningClient? _client;
  Future<ProvisioningLink> Function()? _reopen;
  String? _labelCode;
  bool _disposed = false;
  bool _scanning = false;

  bool get connected => _client != null;

  /// A ligação caiu, mas sabe-se como voltar a ligar.
  bool get lost =>
      _client == null && _reopen != null && info != null && !finished;

  /// Ligado por cabo ou com o código da etiqueta já confirmado.
  Future<void> reconnect() => _run(_reconnect);

  // ---------------------------------------------------------------------------
  // Ligação
  // ---------------------------------------------------------------------------

  Future<void> scanBle() => _run(() async {
    await _close();
    devices.clear();
    scanned = false;
    if (!await _prepareBluetooth()) return;
    _say('A procurar recetores por perto…');
    Object? streamError;
    final subscription = FlutterBluePlus.scanResults.listen((results) {
      for (final result in results) {
        if (!nameOf(result).startsWith(BleProvisioningLink.namePrefix)) {
          continue;
        }
        final index = devices.indexWhere(
          (item) => item.device.remoteId == result.device.remoteId,
        );
        if (index < 0) {
          devices.add(result);
        } else {
          devices[index] = result;
        }
      }
      _notify();
    }, onError: (Object error) => streamError = error);
    _scanning = true;
    try {
      await FlutterBluePlus.startScan(
        withServices: [Guid(BleProvisioningLink.serviceUuid)],
        timeout: scanDuration,
      );
      await Future<void>.delayed(scanDuration);
    } finally {
      _scanning = false;
      await FlutterBluePlus.stopScan();
      await subscription.cancel();
    }
    if (streamError != null) throw streamError!;
    scanned = true;
    _say(
      devices.isEmpty
          ? 'Não encontrei recetores. Confirme que o LED está a piscar devagar.'
          : 'Escolha o recetor.',
    );
  });

  static String nameOf(ScanResult result) =>
      result.advertisementData.advName.isNotEmpty
      ? result.advertisementData.advName
      : result.device.platformName;

  Future<void> connectBle(
    BluetoothDevice device,
    String labelCode,
  ) => _run(() async {
    final code = labelCode.trim().toLowerCase();
    if (code != rootCode &&
        !RegExp(
          '^[0-9a-f]{${ProvisioningProtocol.labelCodeLength}}\$',
        ).hasMatch(code)) {
      throw const FormatException(
        'O código da etiqueta tem 24 caracteres: números e letras de a a f.',
      );
    }
    await _close();
    _say('A ligar e a confirmar o código da etiqueta…');
    await _open(() => BleProvisioningLink.open(device, code));
    // Aceite pelo recetor: é mesmo o dele. Com o de testes, o verdadeiro é pedido ao
    // recetor quando for preciso.
    _labelCode = code == rootCode ? null : code;
  });

  Future<void> connectUsb() => _run(() async {
    await _close();
    if (!Platform.isAndroid) {
      throw StateError('A ligação por cabo só funciona em Android.');
    }
    _say('A ligar por cabo…');
    await _open(() => UsbProvisioningLink.openInSetup(onMessage: _say));
  });

  Future<void> _open(Future<ProvisioningLink> Function() open) async {
    final client = ProvisioningClient(await open());
    if (_disposed) {
      await client.link.close();
      return;
    }
    try {
      info = await client.info();
    } catch (_) {
      await client.link.close();
      rethrow;
    }
    _client = client;
    _reopen = open;
    finished = false;
    _keepAlive ??= Timer.periodic(keepAlivePeriod, (_) => _pingReceiver());
    _say('Ligado a ${info!.deviceId}.');
  }

  /// Mantém a configuração aberta enquanto o utilizador mede a sala.
  void _pingReceiver() {
    final client = _client;
    if (client == null || busy || _ping != null) return;
    _ping = () async {
      try {
        await client.status();
      } on Object {
        if (identical(client, _client)) await _close(keepInfo: true);
      } finally {
        _ping = null;
        _notify();
      }
    }();
  }

  Future<bool> _prepareBluetooth() async {
    if (!Platform.isAndroid) {
      throw StateError('A configuração por BLE só funciona em Android.');
    }
    _say('A verificar o Bluetooth…');
    final android = await DeviceInfoPlugin().androidInfo;
    final requested = android.version.sdkInt >= 31
        ? await [
            Permission.bluetoothScan,
            Permission.bluetoothConnect,
          ].request()
        : await [Permission.locationWhenInUse].request();
    if (requested.values.any((status) => !status.isGranted)) {
      permissionsPermanentlyDenied = requested.values.any(
        (status) => status.isPermanentlyDenied,
      );
      _fail('Dê as permissões de Bluetooth à app para procurar recetores.');
      return false;
    }
    permissionsPermanentlyDenied = false;
    if (await FlutterBluePlus.adapterState.first != BluetoothAdapterState.on) {
      _fail('O Bluetooth está desligado. Ligue-o e tente de novo.');
      return false;
    }
    return true;
  }

  // ---------------------------------------------------------------------------
  // Configuração
  // ---------------------------------------------------------------------------

  /// Campos vazios mantêm o que o recetor já tem. Devolve se ficou guardado.
  Future<bool> configure({
    required String ssid,
    required String password,
    required String roomName,
    required String backendUrl,
    required String deviceToken,
    ClaimReceiver? claim,
  }) async {
    var saved = false;
    final secrets = [password, deviceToken];
    passedChecks.clear();
    currentCheck = claim == null ? SetupCheck.send : SetupCheck.account;
    failedCheck = null;
    await _run(secrets: secrets, () async {
      final client = _connectedClient();
      final room = roomName.trim();
      final roomId = room.isEmpty
          ? null
          : ProvisioningProtocol.roomIdFor(room, info!.deviceId);
      var token = deviceToken.trim();
      if (claim != null) {
        if (roomId == null) {
          throw const FormatException('Escreva o nome da sala.');
        }
        if (backendUrl.trim().isEmpty) {
          throw const FormatException(
            'Preencha o endereço da API nas opções avançadas.',
          );
        }
        _say('A registar o recetor na sua conta…');
        // Pelo cabo, ou com o código de testes, o da etiqueta vem do próprio recetor.
        final code = _labelCode ??= await client.labelCode();
        secrets.add(code);
        token = await claim(
          deviceId: info!.deviceId,
          roomId: roomId,
          roomName: room,
          labelProof: labelProof(info!.deviceId, code),
        );
        secrets.add(token);
        _pass(SetupCheck.send);
      }
      final fields = ProvisioningProtocol.configFields(
        ssid: ssid.isEmpty ? null : ssid,
        password: password.isEmpty ? null : password,
        roomId: roomId,
        roomName: room.isEmpty ? null : room,
        backendUrl: backendUrl.trim().isEmpty ? null : backendUrl.trim(),
        deviceToken: token.isEmpty ? null : token,
      );
      if (fields.isEmpty) {
        throw const FormatException('Preencha pelo menos um campo.');
      }
      _say('A enviar a configuração…');
      await client.setConfig(fields);
      await client.commit();
      _pass(SetupCheck.wifi);
      final status = await client.waitCommit(
        onState: (state) {
          if (state == ProvState.backendChecking) _pass(SetupCheck.server);
          _say(switch (state) {
            ProvState.wifiConnecting => 'O recetor está a ligar ao Wi-Fi…',
            ProvState.wifiConnected => 'Wi-Fi ligado. A guardar…',
            ProvState.backendChecking => 'A contactar a API…',
            _ => 'A concluir…',
          });
        },
      );
      switch (status.state) {
        case ProvState.online:
          saved = true;
          passedChecks.addAll([SetupCheck.wifi, SetupCheck.server]);
          _say(
            claim == null
                ? 'Guardado. O Wi-Fi e a API funcionam.'
                : 'Guardado. O recetor está associado à sua conta.',
          );
        case ProvState.localOnly:
          saved = true;
          passedChecks.add(SetupCheck.wifi);
          _say(
            'Guardado. O Wi-Fi funciona. Sem API, as quedas não chegam ao telemóvel.',
          );
        case ProvState.configured:
          saved = true;
          passedChecks.add(SetupCheck.wifi);
          _say('Guardado.');
        case ProvState.backendFailed:
          saved = true;
          passedChecks.add(SetupCheck.wifi);
          currentCheck = SetupCheck.server;
          _fail('Guardado e com Wi-Fi, mas a API falhou: ${_api(status)}');
        case ProvState.wifiFailed:
          currentCheck = SetupCheck.wifi;
          _fail('Nada foi guardado. ${_wifi(status.wifiError)}');
        case ProvState.saveFailed:
          _fail('O Wi-Fi funciona, mas o recetor não conseguiu guardar.');
        default:
          _fail('O teste demorou demasiado. Tente de novo.');
      }
      info = await client.info();
    });
    if (failed) failedCheck = currentCheck;
    currentCheck = null;
    _notify();
    return saved;
  }

  /// Passou à verificação seguinte.
  void _pass(SetupCheck next) {
    if (currentCheck case final done? when done != next) passedChecks.add(done);
    currentCheck = next;
  }

  // ---------------------------------------------------------------------------
  // Modelo e firmware
  // ---------------------------------------------------------------------------

  Future<void> installModel(Uint8List data) => _run(() async {
    checkModelFile(data);
    final id = await _upload(ProvUploadKind.model, data, 'modelo');
    info = await _connectedClient().info();
    _say('Modelo $id instalado. Começa a funcionar ao concluir.');
  });

  Future<void> useDefaultModel() => _run(() async {
    final client = _connectedClient();
    await client.useDefaultModel();
    info = await client.info();
    _say('O recetor volta a usar o modelo incluído no firmware.');
  });

  Future<void> installFirmware(Uint8List data) => _run(() async {
    checkFirmwareFile(data);
    final version = await _upload(ProvUploadKind.firmware, data, 'firmware');
    _say('Firmware $version instalado. Arranca ao concluir.');
  });

  Future<String> _upload(
    ProvUploadKind kind,
    Uint8List data,
    String name,
  ) async {
    for (var attempt = 1; ; attempt++) {
      try {
        return await _connectedClient().upload(
          kind,
          data,
          onProgress: (done, total) {
            progress = done / total;
            _say('A enviar o $name: ${(100 * done / total).round()} %');
          },
        );
      } on ProvisioningException {
        rethrow; // O recetor respondeu que não: insistir não muda nada.
      } on Object {
        if (attempt == _attempts || _disposed) rethrow;
        // A ligação caiu. Com uma nova, o envio continua onde parou.
        await _reconnect();
      }
    }
  }

  Future<void> _reconnect() async {
    final reopen = _reopen;
    if (reopen == null) throw StateError('A ligação ao recetor caiu.');
    for (var attempt = 1; ; attempt++) {
      _say('A ligação caiu. A ligar de novo…');
      await _close(keepInfo: true);
      await Future<void>.delayed(const Duration(seconds: 3));
      try {
        await _open(reopen);
        return;
      } on Object {
        if (attempt == _attempts || _disposed) rethrow;
      }
    }
  }

  /// Sai da configuração: o recetor reinicia e volta a detetar quedas.
  Future<void> finish() => _run(() async {
    await _connectedClient().finish();
    final id = info?.deviceId ?? 'O recetor';
    await _close();
    finished = true;
    _say('$id está a reiniciar e vai começar a detetar quedas.');
  });

  Future<void> disconnect() => _run(() async {
    await _close();
    _say('Escolha como ligar ao recetor.');
  });

  // ---------------------------------------------------------------------------
  // Textos e estado
  // ---------------------------------------------------------------------------

  static String _wifi(ProvWifiError error) => switch (error) {
    ProvWifiError.notFound =>
      'A rede Wi-Fi não foi encontrada. Confirme o nome e que a rede é de 5 GHz.',
    ProvWifiError.authFailed => 'O Wi-Fi recusou a palavra-passe.',
    ProvWifiError.assocFailed => 'O router recusou o recetor. Tente de novo.',
    ProvWifiError.dhcpTimeout => 'O router não deu um endereço ao recetor.',
    _ => 'Não foi possível ligar ao Wi-Fi.',
  };

  static String _api(ProvLinkStatus status) => switch (status.backendError) {
    ProvBackendError.dns => 'o endereço não existe.',
    ProvBackendError.connect => 'o servidor não responde.',
    ProvBackendError.tls => 'o certificado HTTPS não é aceite.',
    ProvBackendError.timeout => 'o servidor demorou demasiado.',
    ProvBackendError.httpStatus => switch (status.backendHttpStatus) {
      401 || 403 => 'o token não é aceite para este recetor.',
      final code => 'o servidor respondeu com o erro $code.',
    },
    _ => 'erro desconhecido.',
  };

  ProvisioningClient _connectedClient() =>
      _client ?? (throw StateError('Ligue primeiro ao recetor.'));

  /// Executa uma ação de cada vez e mostra os erros sem revelar segredos.
  Future<void> _run(
    Future<void> Function() action, {
    List<String> secrets = const [],
  }) async {
    if (busy) return;
    busy = true;
    failed = false;
    _notify();
    try {
      // Uma sessão BLE só trata um pedido de cada vez.
      await _ping;
      await action();
    } on Object catch (error) {
      var text = switch (error) {
        FormatException(:final message) => message,
        StateError(:final message) => message,
        TimeoutException() => 'O recetor não respondeu.',
        _ => '$error',
      };
      for (final secret in secrets) {
        if (secret.isNotEmpty) text = text.replaceAll(secret, '[oculto]');
      }
      _fail(text.length > 200 ? '${text.substring(0, 200)}…' : text);
    } finally {
      busy = false;
      progress = null;
      _notify();
    }
  }

  Future<void> _close({bool keepInfo = false}) async {
    final client = _client;
    _client = null;
    if (!keepInfo) {
      _keepAlive?.cancel();
      _keepAlive = null;
      passedChecks.clear();
      failedCheck = null;
      info = null;
      _reopen = null;
      _labelCode = null;
    }
    try {
      await client?.link.close();
    } on Object {
      // A ligação já tinha caído.
    }
  }

  /// O que foi dito num passo não deve aparecer no seguinte.
  void clearMessage() {
    if (busy) return;
    failed = false;
    _say('');
  }

  void _say(String text) {
    message = text;
    _notify();
  }

  void _fail(String text) {
    failed = true;
    _say(text);
  }

  void _notify() {
    if (!_disposed) notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    _keepAlive?.cancel();
    if (_scanning) unawaited(FlutterBluePlus.stopScan());
    unawaited(_close());
    super.dispose();
  }
}
