import 'dart:convert';
import 'dart:typed_data';

class WisSentryBleDeviceInfo {
  const WisSentryBleDeviceInfo({
    required this.deviceId,
    required this.configured,
  });

  final String deviceId;
  final bool configured;
}

enum WisSentryProvisioningState { idle, connecting, success, failed }

class WisSentryProvisioningStatus {
  const WisSentryProvisioningStatus(this.state, this.reason);

  final WisSentryProvisioningState state;
  final int reason;
}

class WisSentryBleProtocol {
  static const serviceUuid = '021a9004-0382-4aea-bff4-6b3f1c5adfb4';
  static const protocolVersion = 1;
  static const _getInfo = 0x01;
  static const _setConfig = 0x02;
  static const _getStatus = 0x03;
  static const _infoResponse = 0x81;
  static const _configResponse = 0x82;
  static const _statusResponse = 0x83;

  static Uint8List getInfoRequest() => Uint8List.fromList([_getInfo]);

  static Uint8List getStatusRequest() => Uint8List.fromList([_getStatus]);

  static WisSentryBleDeviceInfo parseDeviceInfo(Uint8List response) {
    if (response.length < 4 ||
        response[0] != _infoResponse ||
        response[1] != protocolVersion ||
        response[2] > 1 ||
        response.length != 4 + response[3]) {
      throw const FormatException('Resposta de identidade BLE inválida.');
    }
    final id = utf8.decode(response.sublist(4), allowMalformed: false);
    if (!RegExp(r'^wisentry-[0-9a-f]{12}$').hasMatch(id)) {
      throw const FormatException('Identidade WiSentry inválida.');
    }
    return WisSentryBleDeviceInfo(deviceId: id, configured: response[2] == 1);
  }

  static Uint8List setConfigRequest({
    required String ssid,
    required String password,
    required String roomId,
    required String roomName,
  }) {
    final ssidBytes = utf8.encode(ssid);
    final passwordBytes = utf8.encode(password);
    final roomIdBytes = utf8.encode(roomId);
    final roomNameBytes = utf8.encode(roomName);
    if (ssidBytes.isEmpty || ssidBytes.length > 32) {
      throw ArgumentError.value(ssid, 'ssid', 'Tem de ter 1 a 32 bytes UTF-8.');
    }
    if (passwordBytes.length < 8 || passwordBytes.length > 64) {
      throw ArgumentError.value(
        password,
        'password',
        'Tem de ter 8 a 64 bytes UTF-8.',
      );
    }
    if (roomIdBytes.isEmpty ||
        roomIdBytes.length > 36 ||
        !RegExp(r'^[A-Za-z0-9._-]+$').hasMatch(roomId)) {
      throw ArgumentError.value(
        roomId,
        'roomId',
        'Identificador de sala inválido.',
      );
    }
    if (roomNameBytes.isEmpty || roomNameBytes.length > 48) {
      throw ArgumentError.value(
        roomName,
        'roomName',
        'Tem de ter 1 a 48 bytes UTF-8.',
      );
    }

    return Uint8List.fromList([
      _setConfig,
      protocolVersion,
      ssidBytes.length,
      passwordBytes.length,
      roomIdBytes.length,
      roomNameBytes.length,
      ...ssidBytes,
      ...passwordBytes,
      ...roomIdBytes,
      ...roomNameBytes,
    ]);
  }

  static void parseConfigResponse(Uint8List response) {
    if (response.length != 2 || response[0] != _configResponse) {
      throw const FormatException('Resposta de configuração BLE inválida.');
    }
    if (response[1] != 0) {
      throw WisSentryProvisioningException(switch (response[1]) {
        1 => 'Os dados recebidos pelo ESP32 são inválidos.',
        2 => 'O ESP32 já está a testar outra configuração.',
        3 => 'O nome da rede, a palavra-passe ou a sala não é válido.',
        4 => 'O ESP32 não conseguiu iniciar o teste de rede.',
        _ => 'O ESP32 recusou a configuração.',
      });
    }
  }

  static WisSentryProvisioningStatus parseStatus(Uint8List response) {
    if (response.length != 3 || response[0] != _statusResponse) {
      throw const FormatException('Resposta de estado BLE inválida.');
    }
    final state = switch (response[1]) {
      0 => WisSentryProvisioningState.idle,
      1 => WisSentryProvisioningState.connecting,
      2 => WisSentryProvisioningState.success,
      3 => WisSentryProvisioningState.failed,
      _ => throw const FormatException('Estado BLE desconhecido.'),
    };
    return WisSentryProvisioningStatus(state, response[2]);
  }

  static String roomIdFor(String roomName, String deviceId) {
    var normalized = roomName.toLowerCase();
    const replacements = {
      'á': 'a',
      'à': 'a',
      'â': 'a',
      'ã': 'a',
      'é': 'e',
      'ê': 'e',
      'í': 'i',
      'ó': 'o',
      'ô': 'o',
      'õ': 'o',
      'ú': 'u',
      'ç': 'c',
    };
    for (final entry in replacements.entries) {
      normalized = normalized.replaceAll(entry.key, entry.value);
    }
    var slug = normalized
        .replaceAll(RegExp(r'[^a-z0-9._-]+'), '-')
        .replaceAll(RegExp(r'^[-.]+|[-.]+$'), '');
    if (slug.isEmpty) {
      slug = 'room-${deviceId.substring(deviceId.length - 6)}';
    }
    return slug.length <= 36
        ? slug
        : slug.substring(0, 36).replaceFirst(RegExp(r'[-.]+$'), '');
  }
}

class WisSentryProvisioningException implements Exception {
  const WisSentryProvisioningException(this.message);

  final String message;

  @override
  String toString() => message;
}
