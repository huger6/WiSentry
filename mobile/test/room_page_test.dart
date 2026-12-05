import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:wisentry_mobile/models/room_description.dart';
import 'package:wisentry_mobile/screens/room_page.dart';
import 'package:wisentry_mobile/screens/room_plan.dart';
import 'package:wisentry_mobile/services/backend_api.dart';
import 'package:wisentry_mobile/services/native_tools.dart';
import 'package:wisentry_mobile/services/room_store.dart';

import 'room_scan_test.dart' show CameraWorld;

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
  Future<RoomSaved> save(RoomDescription value) async {
    if (saveError case final error?) throw error;
    saves++;
    room = value;
    return RoomSaved.everywhere;
  }
}

class FakeTools extends NativeTools {
  FakeTools({this.supported = false, this.marks, this.error});

  final bool supported;
  MeasureMarks? marks;
  final MeasureException? error;

  @override
  Future<bool> get measureSupported async => supported;

  @override
  Future<MeasureMarks?> measure(List<MeasureStep> steps) async {
    if (error case final error?) throw error;
    return marks;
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

Future<void> open(
  WidgetTester tester,
  RoomStore store, {
  NativeTools? tools,
}) async {
  tester.view.physicalSize = const Size(412, 915);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    MaterialApp(
      home: Builder(
        builder: (context) => Scaffold(
          body: TextButton(
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute<RoomSaved>(
                builder: (_) =>
                    RoomPage(store: store, tools: tools ?? FakeTools()),
              ),
            ),
            child: const Text('abrir'),
          ),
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

/// Ponto do ecrã de uma posição da sala.
Offset onScreen(WidgetTester tester, RoomDescription room, RoomPoint point) {
  final plan = find.byType(RoomPlan);
  return tester.getTopLeft(plan) +
      RoomScale(room, tester.getSize(plan)).toScreen(point);
}

RoomDescription shownRoom(WidgetTester tester) =>
    tester.widget<RoomPlan>(find.byType(RoomPlan)).room;

bool enabled(WidgetTester tester, String button) =>
    tester
        .widget<FilledButton>(
          find.ancestor(
            of: find.text(button),
            matching: find.bySubtype<FilledButton>(),
          ),
        )
        .onPressed !=
    null;

Future<void> press(WidgetTester tester, String button) async {
  await tester.tap(find.text(button));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('descreve uma sala nova, página a página', (tester) async {
    final store = FakeStore();
    await open(tester, store);
    expect(find.text('Ajuda a detetar melhor'), findsOneWidget);

    await tap(tester, find.text('Escrever as medidas'));
    expect(enabled(tester, 'Continuar'), isFalse);
    await write(tester, 'Parede da entrada', '5');
    await write(tester, 'Da entrada à parede do fundo', '4,5');
    await press(tester, 'Continuar');

    for (final (name, point, surface, height) in [
      ('Recetor WiSentry', (x: 4.0, y: 1.0), 'Mesa', 0.75),
      ('Router Wi-Fi', (x: 1.0, y: 4.0), 'Prateleira', 1.2),
    ]) {
      expect(find.text(name), findsOneWidget);
      expect(find.text('Toque no desenho, no sítio certo.'), findsOneWidget);
      await tester.tapAt(onScreen(tester, shownRoom(tester), point));
      await tester.pumpAndSettle();
      expect(find.text('Escolha onde está.'), findsOneWidget);
      // Escolher o sítio propõe logo a altura.
      await tap(tester, find.text(surface));
      expect(find.text(formatMetres(height)), findsOneWidget);
      await press(tester, 'Continuar');
    }

    expect(find.text('1 de 5'), findsOneWidget);
    expect(find.textContaining('Falta:'), findsNothing);
    await press(tester, 'Guardar');

    expect(find.text('abrir'), findsOneWidget);
    final room = store.room!;
    expect((room.width, room.depth), (5, 4.5));
    expect(room.receiver.x, closeTo(4, 0.02));
    expect(room.receiver.y, closeTo(1, 0.02));
    expect(room.receiver.height, 0.75);
    expect(room.emitter.surface, BoardSurface.shelf);
  });

  testWidgets('medir em passos', (tester) async {
    final store = FakeStore();
    await open(tester, store);
    await tap(tester, find.text('Escrever as medidas'));
    await tap(tester, find.text('Em passos'));
    await write(tester, 'Parede da entrada', '6');
    expect(find.text('Cerca de 4,2 m.'), findsOneWidget);
    await write(tester, 'Da entrada à parede do fundo', '5');
    // Mudar de unidade não muda a medida.
    await tap(tester, find.text('Em metros'));
    expect(find.text('4,2'), findsOneWidget);
    await press(tester, 'Continuar');
    expect((shownRoom(tester).width, shownRoom(tester).depth), (4.2, 3.5));
  });

  testWidgets('os botões + e - mudam o valor', (tester) async {
    await open(tester, FakeStore(complete()));
    await press(tester, 'Recetor WiSentry');
    await reveal(tester, find.byTooltip('Altura: mais'));
    for (final button in ['mais', 'mais', 'menos']) {
      await tester.tap(find.byTooltip('Altura: $button'));
      await tester.pumpAndSettle();
    }
    expect(shownRoom(tester).receiver.height, closeTo(0.9, 1e-9));
  });

  testWidgets('medir com a câmara só pede em que está cada placa', (
    tester,
  ) async {
    final store = FakeStore();
    await open(
      tester,
      store,
      tools: FakeTools(supported: true, marks: CameraWorld().marks()),
    );
    await tap(tester, find.text('Com a câmara (mais fácil)'));
    for (final surface in ['Mesa', 'Prateleira']) {
      expect(find.text('Escolha onde está.'), findsOneWidget);
      await tap(tester, find.text(surface));
      await press(tester, 'Continuar');
    }
    await press(tester, 'Guardar');
    expect((store.room!.width, store.room!.depth), (4.6, 3.6));
    // A altura medida não é trocada pela habitual.
    expect(store.room!.receiver.height, 0.8);
  });

  testWidgets('medir outra vez mantém os móveis e o sítio das placas', (
    tester,
  ) async {
    final store = FakeStore(
      complete().copyWith(
        walls: WallMaterial.brick,
        furniture: const [
          RoomFurniture(
            FurnitureKind.bed,
            RoomArea(3, 1, 2, 2),
            0.5,
            FurnitureMaterial.fabric,
          ),
        ],
      ),
    );
    await open(
      tester,
      store,
      tools: FakeTools(supported: true, marks: CameraWorld().marks()),
    );
    await tester.tap(find.byTooltip('Medir outra vez com a câmara'));
    await tester.pumpAndSettle();
    await press(tester, 'Medir');
    await press(tester, 'Continuar');
    await press(tester, 'Continuar');
    await press(tester, 'Guardar');
    final room = store.room!;
    expect((room.width, room.receiver.surface), (4.6, BoardSurface.table));
    expect(room.walls, WallMaterial.brick);
    // Coube na sala nova, que é mais pequena.
    expect(room.furniture.single.area.left, 2.6);
  });

  testWidgets('medir outra vez sem as placas mantém onde estavam, e as janelas', (
    tester,
  ) async {
    final old = complete();
    final store = FakeStore(
      old.copyWith(
        openings: [
          ...old.openings,
          const RoomOpening(OpeningKind.window, RoomWall.far, 1, 1.2),
        ],
      ),
    );
    final marks = CameraWorld().marks()
      ..remove('receiver')
      ..remove('emitter');
    await open(
      tester,
      store,
      tools: FakeTools(supported: true, marks: marks),
    );
    await tester.tap(find.byTooltip('Medir outra vez com a câmara'));
    await tester.pumpAndSettle();
    await press(tester, 'Medir');
    await press(tester, 'Continuar');
    await press(tester, 'Continuar');
    await press(tester, 'Guardar');
    final room = store.room!;
    expect((room.width, room.depth), (4.6, 3.6));
    expect(room.receiver.position, (x: 4.5, y: 1.0));
    expect(room.receiver.surface, BoardSurface.table);
    expect(room.emitter.position, (x: 0.5, y: 3.5));
    expect(room.openings.where((item) => item.isMainDoor), hasLength(1));
    expect(
      room.openings.where((item) => item.kind == OpeningKind.window),
      hasLength(1),
    );
  });

  testWidgets('uma falha da câmara aparece e deixa escrever', (tester) async {
    await open(
      tester,
      FakeStore(),
      tools: FakeTools(
        supported: true,
        error: const MeasureException('Sem permissão para a câmara.'),
      ),
    );
    await tap(tester, find.text('Com a câmara (mais fácil)'));
    expect(find.text('Sem permissão para a câmara.'), findsOneWidget);
    await tap(tester, find.text('Escrever as medidas'));
    expect(field('Parede da entrada'), findsOneWidget);
  });

  testWidgets('sem ARCore, a câmara aparece como indisponível', (tester) async {
    await open(tester, FakeStore());
    await tap(tester, find.text('Com a câmara (mais fácil)'));
    expect(find.textContaining('não consegue medir'), findsOneWidget);
    expect(find.text('Como quer medir?'), findsOneWidget);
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
    expect(shownRoom(tester).receiver.x, closeTo(3, 0.05));
    expect(shownRoom(tester).receiver.y, closeTo(2, 0.05));

    await tester.dragFrom(end, const Offset(-600, -600));
    await tester.pumpAndSettle();
    final receiver = shownRoom(tester).receiver;
    expect((receiver.x, receiver.y), (0, 4));
  });

  testWidgets('escrever a posição move a placa no desenho', (tester) async {
    await open(tester, FakeStore(complete()));
    await tap(tester, find.text('Recetor WiSentry'));

    await write(tester, 'Distância à parede da esquerda', '1,25');
    expect(shownRoom(tester).receiver.x, 1.25);

    // Um valor impossível avisa e não é usado.
    await write(tester, 'Distância à parede da esquerda', '50');
    expect(find.text('Um número entre 0 e 5.'), findsOneWidget);
    expect(shownRoom(tester).receiver.x, 1.25);
  });

  testWidgets('acrescenta, roda e remove um móvel', (tester) async {
    await open(tester, FakeStore(complete()));

    await tap(tester, find.text('Móvel'));
    await tester.tap(find.text('Frigorífico').last);
    await tester.pumpAndSettle();
    expect(
      shownRoom(tester).furniture.single.material,
      FurnitureMaterial.metal,
    );

    await write(tester, 'Tamanho para o fundo da sala', '2');
    await tap(tester, find.text('Rodar'));
    expect(shownRoom(tester).furniture.single.area.width, 2);
    expect(shownRoom(tester).furniture.single.area.depth, 0.7);

    await tap(tester, find.text('Remover'));
    expect(shownRoom(tester).furniture, isEmpty);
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

  testWidgets('mostra o que ainda ajuda a completar', (tester) async {
    await open(tester, FakeStore(complete()));
    expect(find.textContaining('junte: zona habitual'), findsOneWidget);
    await tap(tester, find.text('Zona habitual'));
    await tap(tester, find.text('Ver tudo'));
    expect(find.text('2 de 5'), findsOneWidget);
    expect(find.textContaining('junte: zona habitual'), findsNothing);
  });

  testWidgets('uma falha ao guardar aparece e não perde a sala', (
    tester,
  ) async {
    final store = FakeStore(complete())
      ..saveError = const BackendApiException('Sem ligação.');
    await open(tester, store);
    await press(tester, 'Guardar');
    expect(find.text('Sem ligação.'), findsOneWidget);
    expect(find.byType(RoomPlan), findsOneWidget);
    expect(enabled(tester, 'Guardar'), isTrue);
  });

  testWidgets(
    'uma falha ao abrir não deixa começar por cima da sala guardada',
    (tester) async {
      final store = FakeStore(complete())
        ..loadError = const BackendApiException('Sem ligação.');
      await open(tester, store);
      expect(find.text('Como quer medir?'), findsNothing);

      store.loadError = null;
      await press(tester, 'Tentar de novo');
      expect(find.byType(RoomPlan), findsOneWidget);
    },
  );

  testWidgets('sair com alterações pede confirmação', (tester) async {
    await open(tester, FakeStore(complete()));
    await tap(tester, find.text('Recetor WiSentry'));
    await write(tester, 'Altura', '1');

    // Primeiro volta à lista, depois pergunta.
    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(find.text('Detalhe da sala'), findsOneWidget);
    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(find.text('Sair sem guardar?'), findsOneWidget);
    await press(tester, 'Ficar');
    expect(find.byType(RoomPlan), findsOneWidget);

    await tester.pageBack();
    await tester.pumpAndSettle();
    await press(tester, 'Sair');
    expect(find.text('abrir'), findsOneWidget);
  });

  testWidgets('sair sem alterações não pergunta nada', (tester) async {
    await open(tester, FakeStore(complete()));
    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(find.text('abrir'), findsOneWidget);
  });

  testWidgets('cabe num ecrã pequeno com letras grandes', (tester) async {
    Future<void> shrink() async {
      tester.view.physicalSize = const Size(320, 600);
      tester.platformDispatcher.textScaleFactorTestValue = 1.6;
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await tester.pumpAndSettle();
    }

    await open(tester, FakeStore(complete()));
    await shrink();
    await tap(tester, find.text('Router Wi-Fi'));
    await tester.pageBack();
    await tester.pumpAndSettle();
    await tester.pageBack();
    await tester.pumpAndSettle();

    await open(tester, FakeStore());
    await shrink();
    await tap(tester, find.text('Escrever as medidas'));
    await write(tester, 'Parede da entrada', '5');
    await write(tester, 'Da entrada à parede do fundo', '4');
    await press(tester, 'Continuar');
    expect(find.text('Toque no desenho, no sítio certo.'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('o botão de voltar anda uma página para trás', (tester) async {
    await open(tester, FakeStore());
    await tap(tester, find.text('Escrever as medidas'));
    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(find.text('Como quer medir?'), findsOneWidget);
  });
}
