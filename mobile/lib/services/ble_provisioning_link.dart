// Ligação BLE ao recetor. A sessão Security 1 da Espressif prova que o utilizador tem o
// código da etiqueta e cifra todas as mensagens (docs/provisioning.md).

import 'dart:io';
import 'dart:math';
import 'dart:typed_data';

import 'package:esp_provisioning_ble/esp_provisioning_ble.dart';
import 'package:flutter_blue_plus/flutter_blue_plus.dart';

import 'provisioning_client.dart';
import 'provisioning_protocol.dart';

/// O código da etiqueta não corresponde a este recetor.
class WrongLabelCodeException implements Exception {
  const WrongLabelCodeException();

  @override
  String toString() =>
      'O código não corresponde à etiqueta deste recetor. Confirme-o e tente de novo.';
}

class BleProvisioningLink implements ProvisioningLink {
  BleProvisioningLink._(this._transport, this._provisioner);

  static const serviceUuid = '021a9004-0382-4aea-bff4-6b3f1c5adfb4';
  static const namePrefix = 'WiSentry-';

  /// Maior valor de uma característica BLE.
  static const _maxValue = 512;

  final _BleTransport _transport;
  final EspProv _provisioner;

  static Future<BleProvisioningLink> open(
    BluetoothDevice device,
    String labelCode,
  ) async {
    final transport = _BleTransport(device, root: labelCode == rootCode);
    try {
      if (!await transport.connect()) {
        throw StateError('O telemóvel não conseguiu ligar ao recetor.');
      }
      final provisioner = EspProv(
        transport: transport,
        security: Security1(pop: labelCode),
      );
      switch (await provisioner.establishSession()) {
        case EstablishSessionStatus.connected:
          return BleProvisioningLink._(transport, provisioner);
        case EstablishSessionStatus.keymismatch:
          throw const WrongLabelCodeException();
        case EstablishSessionStatus.disconnected:
          throw StateError(
            'A ligação caiu durante a autenticação. Confirme o código e tente de novo.',
          );
      }
    } catch (_) {
      await transport.disconnect();
      rethrow;
    }
  }

  @override
  int get maxMessage => min(_maxValue, _transport.device.mtuNow - 3);

  @override
  bool get canRepeat => false;

  // O limite de tempo é o das operações BLE: abandonar um pedido a meio deixava a
  // cifra desacertada.
  @override
  Future<Uint8List> exchange(Uint8List request, Duration timeout) =>
      _provisioner.sendReceiveCustomData(request, packageSize: _maxValue);

  @override
  Future<void> close() => _provisioner.dispose();
}

class _BleTransport implements ProvTransport {
  _BleTransport(this.device, {required this.root});

  /// Com menos do que isto, a maior mensagem de configuração não cabe.
  static const _minMtu = 185;
  static const _timeoutS = 30;
  static const _endpoints = {
    'prov-session': 'ff51',
    'proto-ver': 'ff53',
    'custom-data': 'ff54',
  };

  final BluetoothDevice device;

  /// Usa o código para testes em vez do da etiqueta.
  final bool root;
  Map<String, BluetoothCharacteristic> _characteristics = const {};

  String _uuid(String endpoint) =>
      '${BleProvisioningLink.serviceUuid.substring(0, 4)}${_endpoints[endpoint]}'
      '${BleProvisioningLink.serviceUuid.substring(8)}';

  @override
  Future<bool> connect() async {
    if (device.isDisconnected) {
      // Em Android, connect também pede o maior MTU possível.
      await device.connect(timeout: const Duration(seconds: 15));
    }
    if (Platform.isAndroid) {
      if (device.mtuNow < _minMtu) {
        throw StateError(
          'O telemóvel negociou um MTU BLE insuficiente (${device.mtuNow}; '
          'mínimo $_minMtu). Tente de novo ou use outro telemóvel.',
        );
      }
      // Intervalo curto entre pacotes: os envios ficam várias vezes mais rápidos.
      await device.requestConnectionPriority(
        connectionPriorityRequest: ConnectionPriority.high,
      );
    }
    final wanted = {
      for (final endpoint in _endpoints.keys)
        _uuid(endpoint).toLowerCase(): endpoint,
    };
    final found = <String, BluetoothCharacteristic>{};
    for (final service in await device.discoverServices()) {
      if (service.uuid.toString().toLowerCase() !=
          BleProvisioningLink.serviceUuid) {
        continue;
      }
      for (final characteristic in service.characteristics) {
        final endpoint = wanted[characteristic.uuid.toString().toLowerCase()];
        if (endpoint != null) found[endpoint] = characteristic;
      }
    }
    if (found.length != _endpoints.length) {
      throw StateError(
        'O dispositivo não tem o serviço de configuração WiSentry.',
      );
    }
    _characteristics = found;
    return device.isConnected;
  }

  @override
  Future<bool> checkConnect() async => device.isConnected;

  @override
  Future<bool> disconnect() async {
    if (device.isConnected) await device.disconnect();
    return device.isDisconnected;
  }

  @override
  Future<Uint8List> sendReceive(String endpoint, Uint8List data) async {
    final characteristic = _characteristics[endpoint];
    if (characteristic == null) {
      throw StateError('Serviço BLE indisponível: $endpoint.');
    }
    if (data.isNotEmpty) {
      final message = root && endpoint == 'prov-session'
          ? withRootHint(data)
          : data;
      await characteristic.write(message, timeout: _timeoutS);
    }
    return Uint8List.fromList(await characteristic.read(timeout: _timeoutS));
  }
}
