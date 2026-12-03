import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:wisentry_mobile/models/room_description.dart';
import 'package:wisentry_mobile/screens/room_page.dart';
import 'package:wisentry_mobile/screens/room_plan.dart';
import 'package:wisentry_mobile/services/backend_api.dart';
import 'package:wisentry_mobile/services/room_store.dart';

class FakeStore implements RoomStore {
  FakeStore([this.room]);

  RoomDescription? room;
  Exception? loadError;
  Exception? saveError;
  int saves = 0;

  @override
  Future<RoomDescription?> load() async {
    if (loadError case final error?) throw error;
    return room;
  }

  @override
  Future<void> save(RoomDescription value) async {
    if (saveError case final error?) throw error;
    saves++;
    room = value;
  }
}

RoomDescription complete() => RoomDescription.empty(5, 4).copyWith(
  receiver: const RoomBoard(
    x: 4.5,
    y: 1,
    height: 0.8,
    surface: BoardSurface.table,
  ),
  emitter: const RoomBoard(
    x: 0.5,
    y: 3.5,
    height: 1.2,
    surface: BoardSurface.shelf,
  ),
);

Future<void> open(WidgetTester tester, RoomStore store) async {
  tester.view.physicalSize = const Size(412, 915);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    MaterialApp(
      home: Builder(
        builder: (context) => TextButton(
          onPressed: () => Navigator.of(context).push(
            MaterialPageRoute<void>(builder: (_) => RoomPage(store: store)),
          ),
          child: const Text('abrir'),
        ),
      ),
    ),
  );
  await tester.tap(find.text('abrir'));
  await tester.pumpAndSettle();
}

Finder field(String label) => find.widgetWithText(TextField, label);

/// Faz scroll até ao que ainda não se vê.
Future<void> reveal(WidgetTester tester, Finder finder) async {
  final scrollable = find.descendant(
    of: find.byType(ListView),
    matching: find.byType(Scrollable),
  );
  final position = tester.state<ScrollableState>(scrollable.first).position;
  position.jumpTo(0);
  await tester.pumpAndSettle();
  await tester.scrollUntilVisible(finder, 60, scrollable: scrollable.first);
  await tester.ensureVisible(finder);
  await tester.pumpAndSettle();
}

Future<void> tap(WidgetTester tester, Finder finder) async {
  await reveal(tester, finder);
  await tester.tap(finder);
  await tester.pumpAndSettle();
}

Future<void> write(WidgetTester tester, String label, String text) async {
  await reveal(tester, field(label));
  await tester.enterText(field(label), text);
  await tester.pumpAndSettle();
}

Future<void> choose(WidgetTester tester, String label, String option) async {
  await tap(tester, find.text(label));
  await tester.tap(find.text(option).last);
  await tester.pumpAndSettle();
}

/// Ponto do ecrã de uma posição da sala.
Offset onScreen(WidgetTester tester, RoomDescription room, RoomPoint point) {
  final plan = find.byType(RoomPlan);
  return tester.getTopLeft(plan) +
      RoomScale(room, tester.getSize(plan)).toScreen(point);
}

bool saveEnabled(WidgetTester tester) =>
    tester
        .widget<FilledButton>(
          find.ancestor(
            of: find.text('Guardar'),
            matching: find.bySubtype<FilledButton>(),
          ),
        )
        .onPressed !=
    null;

void main() {
  testWidgets('descreve uma sala nova do princípio ao fim', (tester) async {
    final store = FakeStore();
    await open(tester, store);

    await write(tester, 'Parede da entrada', '5');
    await write(tester, 'Da entrada à parede do fundo', '4,5');
    await tester.tap(find.text('Continuar'));
    await tester.pumpAndSettle();
    expect(saveEnabled(tester), isFalse);

    for (final (board, height, surface) in [
      ('Recetor WiSentry', '0,75', 'Mesa'),
      ('Router Wi-Fi', '1,1', 'Prateleira ou estante'),
    ]) {
      await tap(tester, find.text(board));
      await write(tester, 'Altura', height);
      await choose(tester, 'Onde está', surface);
      await tap(tester, find.text('Ver tudo'));
    }
    expect(find.textContaining('Falta:'), findsNothing);
    await tester.tap(find.text('Guardar'));
    await tester.pumpAndSettle();

    expect(find.text('Sala guardada.'), findsOneWidget);
    final room = store.room!;
    expect((room.width, room.depth), (5, 4.5));
    expect(
      (room.receiver.x, room.receiver.y, room.receiver.height),
      (2.5, 2.25, 0.75),
    );
    expect(room.emitter.surface, BoardSurface.shelf);
  });

  testWidgets('arrastar move a placa e não a deixa sair da sala', (
    tester,
  ) async {
    final store = FakeStore(complete());
    await open(tester, store);

    final start = onScreen(tester, store.room!, (x: 4.5, y: 1));
    final end = onScreen(tester, store.room!, (x: 3, y: 2));
    await tester.dragFrom(start, end - start);
    await tester.pumpAndSettle();
    // Ficou escolhida: os campos são os dela.
    expect(find.text('Recetor WiSentry'), findsOneWidget);
    await tester.tap(find.text('Guardar'));
    await tester.pumpAndSettle();
    expect(store.room!.receiver.x, closeTo(3, 0.05));
    expect(store.room!.receiver.y, closeTo(2, 0.05));

    await tester.dragFrom(end, const Offset(-600, -600));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Guardar'));
    await tester.pumpAndSettle();
    expect((store.room!.receiver.x, store.room!.receiver.y), (0, 4));
  });

  testWidgets('escrever a posição move a placa no desenho', (tester) async {
    final store = FakeStore(complete());
    await open(tester, store);
    await tester.tap(find.text('Recetor WiSentry'));
    await tester.pumpAndSettle();

    await write(tester, 'Distância à parede da esquerda', '1,25');
    final plan = tester.widget<RoomPlan>(find.byType(RoomPlan));
    expect(plan.room.receiver.x, 1.25);

    // Um valor impossível avisa e não é usado.
    await write(tester, 'Distância à parede da esquerda', '50');
    expect(find.text('Um número entre 0 e 5.'), findsOneWidget);
    expect(
      tester.widget<RoomPlan>(find.byType(RoomPlan)).room.receiver.x,
      1.25,
    );
  });

  testWidgets('acrescenta, roda e remove um móvel', (tester) async {
    final store = FakeStore(complete());
    await open(tester, store);

    await tap(tester, find.text('Móvel'));
    await tester.tap(find.text('Frigorífico').last);
    await tester.pumpAndSettle();
    RoomDescription room() =>
        tester.widget<RoomPlan>(find.byType(RoomPlan)).room;
    expect(room().furniture.single.material, FurnitureMaterial.metal);

    await write(tester, 'Tamanho para o fundo da sala', '2');
    await tap(tester, find.text('Rodar'));
    expect(room().furniture.single.area.width, 2);
    expect(room().furniture.single.area.depth, 0.7);

    await tap(tester, find.text('Remover'));
    expect(room().furniture, isEmpty);
  });

  testWidgets('a entrada não tem botão para remover, a janela tem', (
    tester,
  ) async {
    await open(tester, FakeStore(complete()));
    await tap(tester, find.text('Entrada'));
    expect(find.text('Remover'), findsNothing);

    await tap(tester, find.text('Ver tudo'));
    await tap(tester, find.text('Janela'));
    await reveal(tester, find.text('Remover'));
    expect(find.text('Remover'), findsOneWidget);
  });

  testWidgets('uma falha ao guardar aparece e não perde a sala', (
    tester,
  ) async {
    final store = FakeStore(complete())
      ..saveError = const BackendApiException('Sem ligação.');
    await open(tester, store);
    await tester.tap(find.text('Guardar'));
    await tester.pumpAndSettle();
    expect(find.text('Sem ligação.'), findsOneWidget);
    expect(find.byType(RoomPlan), findsOneWidget);
  });

  testWidgets(
    'uma falha ao abrir não deixa começar por cima da sala guardada',
    (tester) async {
      final store = FakeStore(complete())
        ..loadError = const BackendApiException('Sem ligação.');
      await open(tester, store);
      expect(find.text('Continuar'), findsNothing);

      store.loadError = null;
      await tester.tap(find.text('Tentar de novo'));
      await tester.pumpAndSettle();
      expect(find.byType(RoomPlan), findsOneWidget);
    },
  );

  testWidgets('sair com alterações pede confirmação', (tester) async {
    await open(tester, FakeStore(complete()));
    await tester.tap(find.text('Recetor WiSentry'));
    await tester.pumpAndSettle();
    await write(tester, 'Altura', '1');

    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(find.text('Sair sem guardar?'), findsOneWidget);
    await tester.tap(find.text('Ficar'));
    await tester.pumpAndSettle();
    expect(find.byType(RoomPlan), findsOneWidget);

    await tester.pageBack();
    await tester.pumpAndSettle();
    await tester.tap(find.text('Sair'));
    await tester.pumpAndSettle();
    expect(find.text('abrir'), findsOneWidget);
  });

  testWidgets('sair sem alterações não pergunta nada', (tester) async {
    await open(tester, FakeStore(complete()));
    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(find.text('abrir'), findsOneWidget);
  });
}
