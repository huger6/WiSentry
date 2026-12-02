import 'dart:async';
import 'dart:io';

import 'package:device_info_plus/device_info_plus.dart';
import 'package:esp_provisioning_ble/esp_provisioning_ble.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_blue_plus/flutter_blue_plus.dart';
import 'package:permission_handler/permission_handler.dart';

import 'transport_ble.dart';
import 'wisentry_ble_protocol.dart';

enum BleProvisioningPhase {
  checking,
  permissionsDenied,
  bluetoothOff,
  scanning,
  scanComplete,
  selected,
  connecting,
  verifyingIdentity,
  sendingConfiguration,
  connectingToWifi,
  success,
  failure,
}

class BleProvisioningService extends ChangeNotifier {
  static const scanDuration = Duration(seconds: 12);

  final List<ScanResult> devices = [];
  BluetoothDevice? selectedDevice;
  WisSentryBleDeviceInfo? deviceInfo;
  BleProvisioningPhase phase = BleProvisioningPhase.checking;
  String message = 'A verificar permissões Bluetooth…';
  bool permissionsPermanentlyDenied = false;

  WiSentryBleTransport? _transport;
  EspProv? _provisioner;
  String? _sessionPop;
  bool _disposed = false;

  Future<void> prepareAndScan() async {
    _setPhase(
      BleProvisioningPhase.checking,
      'A verificar permissões Bluetooth…',
    );
    try {
      if (!Platform.isAndroid) {
        _setPhase(
          BleProvisioningPhase.failure,
          'A configuração BLE está disponível nesta versão apenas para Android.',
        );
        return;
      }

      final android = await DeviceInfoPlugin().androidInfo;
      final requested = android.version.sdkInt >= 31
          ? await [
              Permission.bluetoothScan,
              Permission.bluetoothConnect,
            ].request()
          : await [Permission.locationWhenInUse].request();
      final denied = requested.values.any((status) => !status.isGranted);
      if (denied) {
        permissionsPermanentlyDenied = requested.values.any(
          (status) => status.isPermanentlyDenied,
        );
        _setPhase(
          BleProvisioningPhase.permissionsDenied,
          'Conceda as permissões Bluetooth necessárias para pesquisar dispositivos.',
        );
        return;
      }

      final state = await FlutterBluePlus.adapterState.first;
      if (state != BluetoothAdapterState.on) {
        _setPhase(
          BleProvisioningPhase.bluetoothOff,
          'O Bluetooth está desligado. Ative-o nas definições do telemóvel.',
        );
        return;
      }
      await scan();
    } catch (error) {
      _setPhase(
        BleProvisioningPhase.failure,
        'Não foi possível preparar a pesquisa Bluetooth: ${_safeError(error)}',
      );
    }
  }

  Future<void> scan() async {
    try {
      await _closeSession();
    } catch (error) {
      _setPhase(
        BleProvisioningPhase.failure,
        'Não foi possível fechar a ligação BLE anterior: ${_safeError(error)}',
      );
      return;
    }
    devices.clear();
    selectedDevice = null;
    deviceInfo = null;
    _setPhase(
      BleProvisioningPhase.scanning,
      'A procurar dispositivos WiSentry próximos…',
    );
    Object? streamError;
    final subscription = FlutterBluePlus.scanResults.listen((results) {
      for (final result in results) {
        final advertisedName = result.advertisementData.advName;
        final name = advertisedName.isNotEmpty
            ? advertisedName
            : result.device.platformName;
        if (!name.startsWith('WiSentry-')) continue;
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

    try {
      await FlutterBluePlus.startScan(
        withServices: [Guid(WisSentryBleProtocol.serviceUuid)],
        timeout: scanDuration,
      );
      await Future<void>.delayed(scanDuration);
      if (streamError != null) {
        throw StateError('A pesquisa BLE falhou: ${_safeError(streamError!)}');
      }
      _setPhase(
        BleProvisioningPhase.scanComplete,
        devices.isEmpty
            ? 'Não foram encontrados dispositivos. Confirme que o modo de configuração está ativo.'
            : 'Selecione o equipamento WiSentry que pretende configurar.',
      );
    } catch (error) {
      _setPhase(
        BleProvisioningPhase.failure,
        'Não foi possível pesquisar dispositivos BLE: ${_safeError(error)}',
      );
    } finally {
      await FlutterBluePlus.stopScan();
      await subscription.cancel();
    }
  }

  Future<void> selectDevice(ScanResult result) async {
    await FlutterBluePlus.stopScan();
    selectedDevice = result.device;
    deviceInfo = null;
    _setPhase(
      BleProvisioningPhase.selected,
      'Introduza o código PoP da etiqueta, a rede Wi-Fi e o nome da sala.',
    );
  }

  Future<void> provision({
    required String pop,
    required String ssid,
    required String password,
    required String roomName,
  }) async {
    final device = selectedDevice;
    if (device == null) {
      _setPhase(
        BleProvisioningPhase.failure,
        'Selecione primeiro um dispositivo.',
      );
      return;
    }
    if (!RegExp(r'^[0-9a-fA-F]{24}$').hasMatch(pop)) {
      _setPhase(
        BleProvisioningPhase.failure,
        'O código da etiqueta tem de conter 24 caracteres hexadecimais.',
      );
      return;
    }
    final trimmedRoom = roomName.trim();
    if (ssid.trim().isEmpty || trimmedRoom.isEmpty) {
      _setPhase(
        BleProvisioningPhase.failure,
        'Preencha o nome da rede Wi-Fi e o nome da sala.',
      );
      return;
    }

    try {
      if (_provisioner == null ||
          _sessionPop != pop ||
          !await _transport!.checkConnect()) {
        await _closeSession();
        _setPhase(BleProvisioningPhase.connecting, 'A ligar ao dispositivo…');
        final transport = WiSentryBleTransport(device);
        _transport = transport;
        if (!await transport.connect()) {
          throw StateError('O telemóvel não conseguiu ligar ao dispositivo.');
        }
        if (_disposed) {
          await transport.disconnect();
          return;
        }
        final provisioner = EspProv(
          transport: transport,
          security: Security1(pop: pop),
        );
        _provisioner = provisioner;
        _sessionPop = pop;
        _setPhase(
          BleProvisioningPhase.verifyingIdentity,
          'A verificar o dispositivo através da prova de posse…',
        );
        final session = await provisioner.establishSession();
        if (_disposed) return;
        if (session == EstablishSessionStatus.keymismatch) {
          await _closeSession();
          _setPhase(
            BleProvisioningPhase.failure,
            'O código PoP não corresponde à etiqueta deste dispositivo.',
          );
          return;
        }
        if (session != EstablishSessionStatus.connected) {
          throw StateError(
            'A ligação BLE foi interrompida durante a autenticação.',
          );
        }
        final infoResponse = await provisioner.sendReceiveCustomData(
          WisSentryBleProtocol.getInfoRequest(),
        );
        if (_disposed) return;
        deviceInfo = WisSentryBleProtocol.parseDeviceInfo(infoResponse);
      }

      if (_disposed) return;
      final provisioner = _provisioner!;
      final roomId = WisSentryBleProtocol.roomIdFor(
        trimmedRoom,
        deviceInfo!.deviceId,
      );
      final configRequest = WisSentryBleProtocol.setConfigRequest(
        ssid: ssid,
        password: password,
        roomId: roomId,
        roomName: trimmedRoom,
      );
      _setPhase(
        BleProvisioningPhase.sendingConfiguration,
        'A enviar a configuração através da sessão cifrada…',
      );
      final accepted = await provisioner.sendReceiveCustomData(configRequest);
      if (_disposed) return;
      WisSentryBleProtocol.parseConfigResponse(accepted);

      _setPhase(
        BleProvisioningPhase.connectingToWifi,
        'O ESP32 está a testar a ligação Wi-Fi…',
      );
      for (var attempt = 0; attempt < 35; attempt++) {
        await Future<void>.delayed(const Duration(seconds: 1));
        final statusResponse = await provisioner.sendReceiveCustomData(
          WisSentryBleProtocol.getStatusRequest(),
        );
        if (_disposed) return;
        final status = WisSentryBleProtocol.parseStatus(statusResponse);
        switch (status.state) {
          case WisSentryProvisioningState.connecting:
            break;
          case WisSentryProvisioningState.success:
            _setPhase(
              BleProvisioningPhase.success,
              'Dispositivo ${deviceInfo!.deviceId} configurado. '
              'O BLE será desligado e o ESP32 vai reiniciar.',
            );
            return;
          case WisSentryProvisioningState.failed:
            _setPhase(
              BleProvisioningPhase.failure,
              _failureReason(status.reason),
            );
            return;
          case WisSentryProvisioningState.idle:
            _setPhase(
              BleProvisioningPhase.failure,
              'O ESP32 não iniciou o teste de rede. Pode tentar novamente.',
            );
            return;
        }
      }
      _setPhase(
        BleProvisioningPhase.failure,
        'A ligação demorou demasiado. Verifique a rede e tente novamente.',
      );
    } on WisSentryProvisioningException catch (error) {
      _setPhase(BleProvisioningPhase.failure, error.message);
    } on Object catch (error) {
      _setPhase(
        BleProvisioningPhase.failure,
        'A configuração falhou: ${_safeError(error, [pop, ssid, password, roomName])}',
      );
    }
  }

  String _failureReason(int reason) => switch (reason) {
    1 => 'A rede Wi-Fi não foi encontrada. Confirme o nome da rede e a banda.',
    2 => 'A autenticação Wi-Fi falhou. Confirme a palavra-passe.',
    3 =>
      'O ESP32 não conseguiu associar-se à rede. Verifique o router e tente de novo.',
    4 =>
      'A ligação foi testada, mas o ESP32 não conseguiu guardar a configuração.',
    _ => 'Não foi possível ligar à rede Wi-Fi (motivo $reason).',
  };

  String _safeError(Object error, [Iterable<String> secrets = const []]) {
    final text = error.toString();
    var safe = text;
    for (final secret in secrets) {
      if (secret.isNotEmpty) safe = safe.replaceAll(secret, '[oculto]');
    }
    return safe.length > 180 ? '${safe.substring(0, 180)}…' : safe;
  }

  Future<void> _closeSession() async {
    final provisioner = _provisioner;
    final transport = _transport;
    _provisioner = null;
    _transport = null;
    _sessionPop = null;
    if (provisioner != null) {
      await provisioner.dispose();
    } else if (transport != null) {
      await transport.disconnect();
    }
  }

  void _setPhase(BleProvisioningPhase next, String nextMessage) {
    phase = next;
    message = nextMessage;
    _notify();
  }

  void _notify() {
    if (!_disposed) notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    unawaited(FlutterBluePlus.stopScan());
    unawaited(_closeSession());
    super.dispose();
  }
}
