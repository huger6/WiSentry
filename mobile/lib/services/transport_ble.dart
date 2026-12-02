import 'dart:io';
import 'dart:typed_data';

import 'package:esp_provisioning_ble/esp_provisioning_ble.dart';
import 'package:flutter_blue_plus/flutter_blue_plus.dart';

import 'wisentry_ble_protocol.dart';

class WiSentryBleTransport implements ProvTransport {
  WiSentryBleTransport(this.device);

  static const _serviceUuid = WisSentryBleProtocol.serviceUuid;
  static const _endpointUuids = {
    'prov-session': 'ff51',
    'proto-ver': 'ff53',
    'custom-data': 'ff54',
  };

  final BluetoothDevice device;
  late final Map<String, BluetoothCharacteristic> _characteristics;

  String _characteristicUuid(String endpoint) =>
      '${_serviceUuid.substring(0, 4)}${_endpointUuids[endpoint]}'
      '${_serviceUuid.substring(8)}';

  @override
  Future<bool> connect() async {
    try {
      if (device.isDisconnected) {
        await device.connect(
          timeout: const Duration(seconds: 15),
          autoConnect: false,
        );
      }

      if (Platform.isAndroid) {
        final mtu = await device.requestMtu(256);
        if (mtu < 189) {
          throw StateError(
            'O telemóvel negociou um MTU BLE insuficiente ($mtu; mínimo 189). '
            'Tente novamente ou use um telemóvel compatível.',
          );
        }
      }

      final services = await device.discoverServices();
      final requiredUuids = {
        for (final endpoint in _endpointUuids.keys)
          _characteristicUuid(endpoint).toLowerCase(): endpoint,
      };
      final characteristics = <String, BluetoothCharacteristic>{};
      for (final service in services) {
        if (service.uuid.toString().toLowerCase() != _serviceUuid) continue;
        for (final characteristic in service.characteristics) {
          final endpoint =
              requiredUuids[characteristic.uuid.toString().toLowerCase()];
          if (endpoint != null) characteristics[endpoint] = characteristic;
        }
      }
      if (characteristics.length != _endpointUuids.length) {
        throw StateError(
          'O dispositivo não expõe o serviço de configuração WiSentry esperado.',
        );
      }
      _characteristics = characteristics;
      return device.isConnected;
    } catch (_) {
      if (device.isConnected) await device.disconnect();
      rethrow;
    }
  }

  @override
  Future<bool> checkConnect() async => device.isConnected;

  @override
  Future<bool> disconnect() async {
    if (device.isDisconnected) return true;
    await device.disconnect();
    return device.isDisconnected;
  }

  @override
  Future<Uint8List> sendReceive(String endpoint, Uint8List data) async {
    final characteristic = _characteristics[endpoint];
    if (characteristic == null) {
      throw StateError('Endpoint BLE indisponível: $endpoint.');
    }
    if (data.isNotEmpty) {
      await characteristic.write(data, withoutResponse: false);
    }
    return Uint8List.fromList(await characteristic.read());
  }
}
