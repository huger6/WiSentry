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

    await expectLater(
      api.getCaregiverEmail(),
      throwsA(isA<BackendApiException>()),
    );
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

    final file = (await api.listFiles(ServerFileKind.model)).single;
    expect((file.name, file.notes), ('sala_v3', 'Novo'));
    expect(await api.downloadFile(file), data);
    damaged = true;
    await expectLater(
      api.downloadFile(file),
      throwsA(isA<BackendApiException>()),
    );
  });
}
