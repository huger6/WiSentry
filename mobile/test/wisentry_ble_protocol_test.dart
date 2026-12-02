import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:wisentry_mobile/services/wisentry_ble_protocol.dart';

void main() {
  test(
    'encodes Wi-Fi and room data as one compact custom endpoint payload',
    () {
      final payload = WisSentryBleProtocol.setConfigRequest(
        ssid: 'Casa',
        password: 'segredo123',
        roomId: 'sala-de-estar',
        roomName: 'Sala de estar',
      );

      expect(payload.take(6), [0x02, 1, 4, 10, 13, 13]);
      expect(utf8.decode(payload.sublist(6, 10)), 'Casa');
      expect(utf8.decode(payload.sublist(20)), 'sala-de-estarSala de estar');
      expect(payload.length, lessThan(256));
    },
  );

  test('rejects credentials outside the firmware byte limits', () {
    expect(
      () => WisSentryBleProtocol.setConfigRequest(
        ssid: List.filled(33, 'x').join(),
        password: 'password123',
        roomId: 'room',
        roomName: 'Sala',
      ),
      throwsArgumentError,
    );
    expect(
      () => WisSentryBleProtocol.setConfigRequest(
        ssid: 'Casa',
        password: 'short',
        roomId: 'room',
        roomName: 'Sala',
      ),
      throwsArgumentError,
    );
  });

  test('preserves significant whitespace in an SSID', () {
    final request = WisSentryBleProtocol.setConfigRequest(
      ssid: ' Casa ',
      password: 'segredo123',
      roomId: 'room',
      roomName: 'Sala',
    );

    expect(utf8.decode(request.sublist(6, 12)), ' Casa ');
  });

  test('accepts only a valid authenticated WiSentry identity response', () {
    final id = 'wisentry-a0b1c2d3e4f5';
    final response = Uint8List.fromList([
      0x81,
      1,
      1,
      id.length,
      ...utf8.encode(id),
    ]);

    final info = WisSentryBleProtocol.parseDeviceInfo(response);
    expect(info.deviceId, id);
    expect(info.configured, isTrue);
    expect(
      () => WisSentryBleProtocol.parseDeviceInfo(
        Uint8List.fromList([0x81, 1, 0, 4, ...utf8.encode('fake')]),
      ),
      throwsFormatException,
    );
    expect(
      () => WisSentryBleProtocol.parseDeviceInfo(
        Uint8List.fromList([0x81, 1, 2, id.length, ...utf8.encode(id)]),
      ),
      throwsFormatException,
    );
  });

  test('maps status responses and derives an ASCII room identifier', () {
    final status = WisSentryBleProtocol.parseStatus(
      Uint8List.fromList([0x83, 3, 2]),
    );
    expect(status.state, WisSentryProvisioningState.failed);
    expect(status.reason, 2);
    expect(
      WisSentryBleProtocol.roomIdFor(
        'Sala de estar, coração',
        'wisentry-a0b1c2d3e4f5',
      ),
      'sala-de-estar-coracao',
    );
  });
}
