import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:wisentry_mobile/services/backend_api.dart';

void main() {
  test('envia o ID token Firebase ao registar o token FCM', () async {
    late http.Request capturedRequest;
    final api = BackendApi(
      idTokenProvider: () async => 'firebase-id-token',
      baseUri: Uri.parse('https://api.example.test'),
      client: MockClient((request) async {
        capturedRequest = request;
        return http.Response(jsonEncode({'token_id': 'fcm-token-id'}), 201);
      }),
    );
    addTearDown(api.close);

    final tokenId = await api.registerFcmToken('fcm-device-token');

    expect(tokenId, 'fcm-token-id');
    expect(capturedRequest.method, 'POST');
    expect(capturedRequest.url.path, '/v1/caregivers/me/fcm-tokens');
    expect(
      capturedRequest.headers['authorization'],
      'Bearer firebase-id-token',
    );
    expect(jsonDecode(capturedRequest.body), {'token': 'fcm-device-token'});
  });

  test('converte a lista de dispositivos devolvida pela API', () async {
    final api = BackendApi(
      idTokenProvider: () async => 'firebase-id-token',
      baseUri: Uri.parse('https://api.example.test'),
      client: MockClient(
        (_) async => http.Response(
          jsonEncode([
            {
              'device_id': 'wisentry-a0b1c2d3e4f5',
              'room_id': 'sala-01',
              'room_name': 'Sala',
              'last_seen': '2026-11-27T10:00:00Z',
              'last_heartbeat': null,
            },
          ]),
          200,
        ),
      ),
    );
    addTearDown(api.close);

    final devices = await api.listDevices();

    expect(devices, hasLength(1));
    expect(devices.single.deviceId, 'wisentry-a0b1c2d3e4f5');
    expect(devices.single.roomName, 'Sala');
    expect(devices.single.lastSeen, DateTime.utc(2026, 11, 27, 10));
  });

  test('rejeita pedidos sem ID token', () async {
    final api = BackendApi(
      idTokenProvider: () async => null,
      baseUri: Uri.parse('https://api.example.test'),
      client: MockClient((_) async => http.Response('{}', 200)),
    );
    addTearDown(api.close);

    await expectLater(
      api.getCaregiverEmail(),
      throwsA(isA<BackendApiException>()),
    );
  });
}
