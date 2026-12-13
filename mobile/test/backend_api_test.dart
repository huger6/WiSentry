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
                'model_id': 'room_v3',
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
        expect(request.url.path, '/v1/models/room_v3/file');
        return http.Response.bytes(
          damaged ? [...data.sublist(1), 0] : data,
          200,
        );
      }),
    );
    addTearDown(api.close);

    final file = (await api.listModels()).single;
    expect((file.name, file.notes), ('room_v3', 'Novo'));
    expect(await api.downloadModel(file), data);
    damaged = true;
    await expectLater(
      api.downloadModel(file),
      throwsA(isA<BackendApiException>()),
    );
  });

  test('pede a sugestão de modelo para a sala e lê a resposta', () async {
    var status = 200;
    late http.Request sent;
    final api = BackendApi(
      idTokenProvider: () async => 'firebase-id-token',
      baseUri: Uri.parse('https://api.example.test'),
      client: MockClient((request) async {
        sent = request;
        if (status != 200) return http.Response('{}', status);
        return http.Response(
          jsonEncode({
            'width_m': 4.8,
            'depth_m': 4.4,
            'area_m2': 21.12,
            'basis': 'similar_room',
            'room': 'room_hugo',
            'max_size_difference': 0.223,
            'max_false_alarms_per_hour': 10.0,
            'training_rooms': [
              {
                'room': 'room_hugo',
                'kind': 'living_room',
                'width_m': 5,
                'depth_m': 4.5,
                'area_m2': 22.5,
                'size_difference': 0.07,
                'similar': true,
              },
              {'room': 'sem medidas'},
            ],
            'model': {
              'model_id': 'hugo_v2',
              'sha256': 'ab' * 32,
              'size': 26648,
              'rooms': ['room_hugo'],
              'notes': '',
              'created_at': '2026-12-12T18:00:00Z',
              'trained_at': '2026-12-12T02:30:13Z',
              'threshold': 0.8,
              'fall_recall': 0.93,
              'false_alarms_per_hour': 7.8,
              'current': true,
              'training_rooms': [
                {
                  'room': 'room_hugo',
                  'captures': 222,
                  'fall_recall': 0.93,
                  'false_alarms_per_hour': 7.8,
                },
              ],
              'result': {
                'room': 'room_hugo',
                'fall_recall': 0.93,
                'false_alarms_per_hour': 7.8,
              },
            },
            'alternatives': [3],
          }),
          200,
        );
      }),
    );
    addTearDown(api.close);
    final room = RoomDescription.empty(4.8, 4.4);

    final answer = (await api.recommendModel(room))!;
    expect((sent.method, sent.url.path), ('POST', '/v1/models/recommendation'));
    expect(jsonDecode(sent.body)['size'], [4.8, 4.4]);
    expect(answer.basis, RecommendationBasis.similarRoom);
    expect((answer.width, answer.depth), (4.8, 4.4));
    expect(answer.trainingRooms.single.room, 'room_hugo');
    expect(answer.similarRoom?.width, 5);
    final proposal = answer.model!;
    expect((proposal.model.name, proposal.room), ('hugo_v2', 'room_hugo'));
    expect((proposal.fallRecall, proposal.falseAlarmsPerHour), (0.93, 7.8));
    expect(proposal.model.current, isTrue);
    expect(proposal.model.trainingRooms.single.captures, 222);
    expect(proposal.model.trainedAt, DateTime.utc(2026, 12, 12, 2, 30, 13));
    expect(answer.alternatives, isEmpty);

    // Uma API mais antiga ainda não sugere; outro erro é mesmo um erro.
    status = 404;
    expect(await api.recommendModel(room), isNull);
    status = 422;
    await expectLater(
      api.recommendModel(room),
      throwsA(isA<BackendApiException>()),
    );
  });

  test('lista primeiro os modelos com os dados mais recentes', () async {
    final api = BackendApi(
      idTokenProvider: () async => 'firebase-id-token',
      baseUri: Uri.parse('https://api.example.test'),
      client: MockClient(
        (_) async => http.Response(
          jsonEncode([
            for (final (name, current, trained) in [
              ('antigo', false, '2026-12-01T10:00:00Z'),
              ('atual_velho', true, '2026-12-03T10:00:00Z'),
              ('atual_novo', true, '2026-12-12T10:00:00Z'),
              ('sem_detalhes', false, null),
            ])
              {
                'model_id': name,
                'sha256': 'ab' * 32,
                'size': 1,
                'rooms': <String>[],
                'notes': '',
                'created_at': '2026-12-12T18:00:00Z',
                'current': current,
                'trained_at': trained,
              },
          ]),
          200,
        ),
      ),
    );
    addTearDown(api.close);

    expect((await api.listModels()).map((model) => model.name), [
      'atual_novo',
      'atual_velho',
      'antigo',
      'sem_detalhes',
    ]);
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
