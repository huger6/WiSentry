import 'dart:convert';
import 'dart:io';

import 'package:crypto/crypto.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:wisentry_mobile/models/room_description.dart';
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

    await expectLater(api.getCaregiver(), throwsA(isA<BackendApiException>()));
  });

  test('regista um recetor e devolve o token', () async {
    late http.Request captured;
    final api = BackendApi(
      idTokenProvider: () async => 'firebase-id-token',
      baseUri: Uri.parse('https://api.example.test/base/'),
      client: MockClient((request) async {
        captured = request;
        return http.Response(jsonEncode({'device_token': 'token-novo'}), 201);
      }),
    );
    addTearDown(api.close);

    final token = await api.claimDevice(
      deviceId: 'wisentry-a0b1c2d3e4f5',
      roomId: 'sala',
      roomName: 'Sala',
      labelProof: 'prova',
    );

    expect(token, 'token-novo');
    expect(captured.method, 'POST');
    expect(captured.url.path, '/base/v1/caregivers/me/devices');
    expect(jsonDecode(captured.body), {
      'device_id': 'wisentry-a0b1c2d3e4f5',
      'room_id': 'sala',
      'room_name': 'Sala',
      'label_proof': 'prova',
    });
    expect(api.deviceUrl, 'https://api.example.test/base');
  });

  test('lê e guarda a descrição da sala', () async {
    final example =
        jsonDecode(
              File('../docs/room_description_example.json').readAsStringSync(),
            )
            as Map<String, dynamic>;
    final requests = <http.Request>[];
    Object? stored;
    final api = BackendApi(
      idTokenProvider: () async => 'firebase-id-token',
      baseUri: Uri.parse('https://api.example.test'),
      client: MockClient((request) async {
        requests.add(request);
        return http.Response(
          jsonEncode({'description': stored, 'updated_at': null}),
          200,
        );
      }),
    );
    addTearDown(api.close);

    expect(await api.getRoom('wisentry-a0b1c2d3e4f5'), isNull);
    stored = example;
    final room = await api.getRoom('wisentry-a0b1c2d3e4f5');
    await api.saveRoom('wisentry-a0b1c2d3e4f5', room!);

    expect(requests.last.method, 'PUT');
    expect(
      requests.last.url.path,
      '/v1/caregivers/me/devices/wisentry-a0b1c2d3e4f5/room',
    );
    expect(jsonDecode(requests.last.body), example);

    for (final wrong in <Object>[
      'texto',
      <String, dynamic>{},
      RoomDescription.empty(4, 3).toJson()..['schema'] = 9,
    ]) {
      stored = wrong;
      await expectLater(
        api.getRoom('wisentry-a0b1c2d3e4f5'),
        throwsA(isA<BackendApiException>()),
      );
    }
  });

  test('muda o nome da sala', () async {
    late http.Request captured;
    final api = BackendApi(
      idTokenProvider: () async => 'firebase-id-token',
      baseUri: Uri.parse('https://api.example.test'),
      client: MockClient((request) async {
        captured = request;
        return http.Response('', 204);
      }),
    );
    addTearDown(api.close);

    await api.renameRoom('wisentry-a0b1c2d3e4f5', 'Cozinha');

    expect(captured.method, 'PATCH');
    expect(
      captured.url.path,
      '/v1/caregivers/me/devices/wisentry-a0b1c2d3e4f5',
    );
    expect(jsonDecode(captured.body), {'room_name': 'Cozinha'});
  });

  test('um recetor não pode usar uma API sem HTTPS', () {
    final api = BackendApi(
      idTokenProvider: () async => 'firebase-id-token',
      baseUri: Uri.parse('http://10.0.2.2:8000'),
      client: MockClient((_) async => http.Response('{}', 200)),
    );
    addTearDown(api.close);

    expect(api.deviceUrl, isNull);
  });

  test('transfere um modelo e confirma o SHA-256', () async {
    final data = utf8.encode('conteúdo do modelo');
    var damaged = false;
    final api = BackendApi(
      idTokenProvider: () async => 'firebase-id-token',
      baseUri: Uri.parse('https://api.example.test'),
      client: MockClient((request) async {
        if (request.url.path == '/v1/models') {
          return http.Response(
            jsonEncode([
              {
                'model_id': 'sala_v3',
                'sha256': sha256.convert(data).toString(),
                'size': data.length,
                'rooms': <String>[],
                'notes': 'Novo',
                'created_at': '2026-12-02T18:00:00Z',
              },
            ]),
            200,
          );
        }
        expect(request.url.path, '/v1/models/sala_v3/file');
        return http.Response.bytes(
          damaged ? [...data.sublist(1), 0] : data,
          200,
        );
      }),
    );
    addTearDown(api.close);

    final file = (await api.listModels()).single;
    expect((file.name, file.notes), ('sala_v3', 'Novo'));
    expect(await api.downloadModel(file), data);
    damaged = true;
    await expectLater(
      api.downloadModel(file),
      throwsA(isA<BackendApiException>()),
    );
  });

  test('lê o histórico e ignora o que não percebe', () async {
    var status = 200;
    final api = BackendApi(
      idTokenProvider: () async => 'firebase-id-token',
      baseUri: Uri.parse('https://api.example.test'),
      client: MockClient((request) async {
        expect(request.url.path, '/v1/caregivers/me/alerts');
        return http.Response(
          jsonEncode([
            {
              'event_id': 'wisentry-a0b1c2d3e4f5-12-3',
              'device_id': 'wisentry-a0b1c2d3e4f5',
              'room_id': 'sala-01',
              'room_name': 'Sala',
              'occurred_at': '2026-12-03T15:00:00Z',
              'severity': 'no_recovery',
            },
            {'event_id': 'sem mais nada'},
            3,
          ]),
          status,
        );
      }),
    );
    addTearDown(api.close);

    final alert = (await api.listAlerts()).single;
    expect(alert.occurredAt, DateTime.utc(2026, 12, 3, 15));
    expect((alert.severity, alert.pending), ('no_recovery', true));

    // Uma API mais antiga não tem histórico; outro erro é mesmo um erro.
    status = 404;
    expect(await api.listAlerts(), isEmpty);
    status = 500;
    await expectLater(api.listAlerts(), throwsA(isA<BackendApiException>()));
  });

  test('um recetor diz se está a trabalhar', () {
    final now = DateTime.utc(2026, 12, 3, 15);
    CaregiverDevice device(
      Map<String, dynamic>? heartbeat, {
      int minutes = 1,
    }) => CaregiverDevice.fromJson({
      'device_id': 'wisentry-a0b1c2d3e4f5',
      'room_id': 'sala-01',
      'room_name': 'Sala',
      'last_seen': now.subtract(Duration(minutes: minutes)).toIso8601String(),
      'last_heartbeat': heartbeat,
    });
    expect(device(null).isOnline(now), isTrue);
    expect(device(null, minutes: 2).isOnline(now), isTrue);
    expect(device(null, minutes: 4).isOnline(now), isFalse);
    expect(device(null).problem, isNull);
    expect(device({'state': 'detecting', 'warnings': []}).problem, isNull);
    expect(device({'state': 'no_model'}).problem, contains('modelo'));
    expect(
      device({
        'state': 'detecting',
        'warnings': ['channel_mismatch'],
      }).problem,
      contains('canal'),
    );
  });
}
