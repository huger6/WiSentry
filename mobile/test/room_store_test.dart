import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:wisentry_mobile/models/room_description.dart';
import 'package:wisentry_mobile/services/backend_api.dart';
import 'package:wisentry_mobile/services/room_store.dart';

const deviceId = 'wisentry-a0b1c2d3e4f5';

void main() {
  late int status;
  Object? stored;
  final room = RoomDescription.empty(5, 4).copyWith(
    receiver: const RoomBoard(
      x: 4,
      y: 1,
      height: 1,
      surface: BoardSurface.table,
    ),
    emitter: const RoomBoard(
      x: 1,
      y: 3,
      height: 1,
      surface: BoardSurface.shelf,
    ),
  );

  ReceiverRoomStore store() => ReceiverRoomStore(
    deviceId,
    api: BackendApi(
      idTokenProvider: () async => 'token',
      baseUri: Uri.parse('https://api.example.test'),
      client: MockClient((request) async {
        if (status != 200) return http.Response('{"detail": "x"}', status);
        if (request.method == 'PUT') stored = jsonDecode(request.body);
        return http.Response(jsonEncode({'description': stored}), 200);
      }),
    ),
  );

  setUp(() {
    SharedPreferences.setMockInitialValues({});
    status = 200;
    stored = null;
  });

  test('guarda na API e não deixa nada no telemóvel', () async {
    expect(await store().save(room), RoomSaved.everywhere);
    expect(stored, room.toJson());
    expect(await const RoomDrafts().load(deviceId), isNull);
    expect((await store().load())?.toJson(), room.toJson());
  });

  for (final code in [404, 500, 503]) {
    test('com o erro $code, fica no telemóvel e segue mais tarde', () async {
      status = code;
      expect(await store().save(room), RoomSaved.phoneOnly);
      // Enquanto não segue, é esta que se vê.
      expect((await store().load())?.toJson(), room.toJson());

      status = 200;
      expect(await store().sendDraft(), isTrue);
      expect(stored, room.toJson());
      expect(await const RoomDrafts().load(deviceId), isNull);
    });
  }

  test('um erro nos dados aparece e não volta a ser tentado', () async {
    status = 422;
    await expectLater(store().save(room), throwsA(isA<BackendApiException>()));
    expect(await const RoomDrafts().load(deviceId), isNull);
  });

  test('um recetor fora da conta ainda não tem sala', () async {
    status = 404;
    expect(await store().load(), isNull);
  });

  test('sem resposta da API, não finge que não há sala', () async {
    status = 503;
    await expectLater(store().load(), throwsA(isA<BackendApiException>()));
  });

  test('na demonstração fica só no telemóvel', () async {
    const demo = ReceiverRoomStore(ReceiverRoomStore.demoId);
    expect(await demo.load(), isNull);
    expect(await demo.save(room), RoomSaved.phoneOnly);
    expect((await demo.load())?.toJson(), room.toJson());
    // As salas não se misturam.
    expect(await const RoomDrafts().load(deviceId), isNull);
  });
}
