import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:wisentry_mobile/screens/known_receivers_card.dart';
import 'package:wisentry_mobile/services/receiver_repository.dart';

const sala = KnownReceiver(
  deviceId: 'wisentry-a0b1c2d3e4f5',
  roomName: 'Sala de estar',
);
const quarto = KnownReceiver(
  deviceId: 'wisentry-0123456789ab',
  roomName: 'Quarto',
);

Future<List<(String, String)>> stored() async => [
  // Um repositório novo, como depois de fechar e abrir a app.
  for (final item in await const ReceiverRepository().load())
    (item.deviceId, item.roomName),
];

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  test('um recetor continua na lista depois de fechar a app', () async {
    expect(await stored(), isEmpty);

    await const ReceiverRepository().remember(sala);
    await const ReceiverRepository().remember(quarto);

    expect(await stored(), [
      (sala.deviceId, 'Sala de estar'),
      (quarto.deviceId, 'Quarto'),
    ]);
  });

  test('configurar outra vez muda o nome e não repete o recetor', () async {
    const repository = ReceiverRepository();
    await repository.remember(sala);
    await repository.remember(
      KnownReceiver(deviceId: sala.deviceId, roomName: 'Cozinha'),
    );

    expect(await stored(), [(sala.deviceId, 'Cozinha')]);
  });

  test('esquecer tira só esse recetor', () async {
    const repository = ReceiverRepository();
    await repository.remember(sala);
    await repository.remember(quarto);
    await repository.forget(sala.deviceId);
    await repository.forget('wisentry-desconhecido');

    expect(await stored(), [(quarto.deviceId, 'Quarto')]);
  });

  test('um item estragado não esconde os outros', () async {
    SharedPreferences.setMockInitialValues({
      'wisentry_receivers': [
        '{',
        '3',
        '{"device_id": 1, "room_name": "x"}',
        '{"device_id": "wisentry-a0b1c2d3e4f5", "room_name": "Sala"}',
      ],
    });

    expect(await stored(), [('wisentry-a0b1c2d3e4f5', 'Sala')]);
  });

  testWidgets('mostra os recetores e permite esquecê-los', (tester) async {
    final forgotten = <String>[];
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: KnownReceiversCard(
            receivers: [
              sala,
              KnownReceiver(deviceId: quarto.deviceId, roomName: ''),
            ],
            onForget: (item) => forgotten.add(item.deviceId),
          ),
        ),
      ),
    );

    expect(find.text('Sala de estar'), findsOneWidget);
    expect(find.text('Sala sem nome'), findsOneWidget);
    await tester.tap(find.byTooltip('Esquecer neste telemóvel').first);
    expect(forgotten, [sala.deviceId]);
  });
}
