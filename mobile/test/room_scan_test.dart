import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';
import 'package:wisentry_mobile/models/room_description.dart';
import 'package:wisentry_mobile/services/native_tools.dart';
import 'package:wisentry_mobile/services/room_scan.dart';

/// Uma sala com lugar e direção quaisquer no mundo da câmara, como o ARCore a vê.
class CameraWorld {
  CameraWorld({this.turn = 0.7, this.mirrored = false});

  final double turn;

  /// Os eixos da câmara podem ter o sentido contrário ao da planta.
  final bool mirrored;

  List<double> point(double x, double y, [double height = 0]) {
    final across = mirrored ? -x : x;
    return [
      1.3 + across * math.cos(turn) - y * math.sin(turn),
      height,
      -2.1 + across * math.sin(turn) + y * math.cos(turn),
    ];
  }

  /// Linha de visão de um sítio da sala para outro.
  List<double> ray((double, double, double) from, (double, double, double) to) {
    final start = point(from.$1, from.$2, from.$3);
    final end = point(to.$1, to.$2, to.$3);
    return [...start, for (var i = 0; i < 3; i++) end[i] - start[i]];
  }

  MeasureMarks marks({double width = 4.6, double depth = 3.6}) => {
    'front_left': [point(0, 0)],
    'front_right': [point(width, 0)],
    'back_right': [point(width, depth)],
    'back_left': [point(0, depth)],
    'receiver': [
      ray((1, 1, 1.5), (4.4, 0.6, 0.8)),
      ray((2, 2.5, 1.6), (4.4, 0.6, 0.8)),
    ],
    'emitter': [
      ray((3, 1, 1.5), (0.3, 3.2, 1.1)),
      ray((1.5, 0.5, 1.4), (0.3, 3.2, 1.1)),
    ],
  };
}

void main() {
  for (final world in [
    CameraWorld(),
    CameraWorld(turn: -2.4),
    CameraWorld(turn: 1.9, mirrored: true),
  ]) {
    test('mede a sala (rotação ${world.turn}, ${world.mirrored})', () {
      final scan = roomFromMarks({
        ...world.marks(),
        'door': [world.point(3.4, 0), world.point(2.6, 0)],
        'usual_area': [world.point(3.1, 2.4), world.point(1.6, 1.2)],
        'ceiling': [world.ray((1, 1, 1.5), (4.6, 3.6, 2.6))],
      });
      final room = scan.room;
      expect(scan.warnings, isEmpty);
      expect((room.width, room.depth), (4.6, 3.6));
      expect(room.receiver.x, closeTo(4.4, 0.011));
      expect(room.receiver.y, closeTo(0.6, 0.011));
      expect(room.receiver.height, closeTo(0.8, 0.011));
      expect(room.emitter.x, closeTo(0.3, 0.011));
      expect(room.emitter.y, closeTo(3.2, 0.011));
      expect(room.emitter.height, closeTo(1.1, 0.011));
      expect(room.ceiling, closeTo(2.6, 0.011));

      final door = room.openings.single;
      expect(door.isMainDoor, isTrue);
      expect((door.offset, door.width), (2.6, 0.8));
      final area = room.usualArea!;
      expect(area.left, closeTo(1.6, 0.011));
      expect(area.near, closeTo(1.2, 0.011));
      expect(area.width, closeTo(1.5, 0.011));
      expect(area.depth, closeTo(1.2, 0.011));
      // Só falta dizer em que está cada placa.
      expect(room.missing, ['onde está o recetor', 'onde está o router']);
    });
  }

  test('sem os passos opcionais, a sala fica com uma porta e mais nada', () {
    final room = roomFromMarks(CameraWorld().marks()).room;
    expect(room.ceiling, isNull);
    expect(room.usualArea, isNull);
    expect(room.openings.single.isMainDoor, isTrue);
  });

  test('cantos com erros pequenos dão o retângulo médio', () {
    final world = CameraWorld();
    final scan = roomFromMarks({
      ...world.marks(),
      'front_left': [world.point(0.1, -0.1)],
      'back_right': [world.point(4.7, 3.5)],
    });
    expect(scan.warnings, isEmpty);
    expect(scan.room.width, closeTo(4.6, 0.1));
    expect(scan.room.depth, closeTo(3.6, 0.1));
  });

  test('uma sala que não é retangular avisa', () {
    final world = CameraWorld();
    final scan = roomFromMarks({
      ...world.marks(),
      'back_right': [world.point(6.6, 3.6)],
    });
    expect(scan.warnings.single, contains('não parece um retângulo'));
  });

  test('duas linhas que não se cruzam avisam', () {
    final world = CameraWorld();
    final scan = roomFromMarks({
      ...world.marks(),
      'receiver': [
        world.ray((1, 1, 1.5), (4.4, 0.6, 0.8)),
        world.ray((2, 2.5, 1.6), (4.4, 0.6, 2.2)),
      ],
    });
    expect(scan.warnings.single, contains('recetor'));
    expect(scan.room.receiver.position, isNotNull);
  });

  test('duas linhas iguais não dizem a distância', () {
    final world = CameraWorld();
    final ray = world.ray((1, 1, 1.5), (4.4, 0.6, 0.8));
    final scan = roomFromMarks({
      ...world.marks(),
      'receiver': [ray, ray],
    });
    expect(scan.room.receiver.position, isNull);
    expect(scan.warnings.single, contains('recetor'));
  });

  test('uma placa marcada fora da sala fica encostada à parede', () {
    final world = CameraWorld();
    final scan = roomFromMarks({
      ...world.marks(),
      'emitter': [
        world.ray((3, 1, 1.5), (-1.5, 3.2, 1.1)),
        world.ray((1.5, 0.5, 1.4), (-1.5, 3.2, 1.1)),
      ],
    });
    expect(scan.room.emitter.x, 0);
    expect(scan.warnings.single, contains('fora da sala'));
  });

  test('um teto impossível é ignorado', () {
    final world = CameraWorld();
    final scan = roomFromMarks({
      ...world.marks(),
      'ceiling': [world.ray((1, 1, 1.5), (4.6, 3.6, 1))],
    });
    expect(scan.room.ceiling, isNull);
    expect(scan.warnings.single, contains('teto'));
  });

  test('marcas que não fazem uma sala são recusadas', () {
    final world = CameraWorld();
    final marks = world.marks();
    for (final wrong in [
      {...marks}..remove('back_left'),
      world.marks(width: 0.4),
      world.marks(depth: 40),
      {
        ...marks,
        // Cantos trocados: andou em ziguezague.
        'back_right': marks['back_left']!,
        'back_left': marks['back_right']!,
      },
      {
        ...marks,
        'back_right': [world.point(9, 0)],
        'back_left': [world.point(6, 0)],
      },
    ]) {
      expect(() => roomFromMarks(wrong), throwsA(isA<MeasureException>()));
    }
  });

  test('lê as marcas enviadas pelo Android', () {
    expect(
      NativeTools.parseMarks(
        '{"front_left": [[1, 0, -2.5]], "receiver": [[1,2,3,0,0,1],[0,0,0,1,0,0]]}',
      ),
      {
        'front_left': [
          [1.0, 0.0, -2.5],
        ],
        'receiver': [
          [1.0, 2.0, 3.0, 0.0, 0.0, 1.0],
          [0.0, 0.0, 0.0, 1.0, 0.0, 0.0],
        ],
      },
    );
  });

  test('os passos vão para o Android com tudo o que ele lê', () {
    final ids = <String>{};
    for (final step in roomScanSteps) {
      final json = step.toJson();
      expect(json['kind'], isIn(['start', 'floor', 'ray']));
      expect(json['title'], isNotEmpty);
      expect(json['text'], isNotEmpty);
      // A segunda marca precisa de outro texto.
      expect(step.again != null, step.count > 1);
      expect(ids.add(step.id), isTrue);
    }
    expect(roomScanSteps.first.kind, 'start');
    expect(roomScanSteps.where((step) => step.outline), hasLength(4));
  });

  test('o sítio propõe a altura habitual, sem apagar a que foi medida', () {
    const empty = RoomBoard();
    final table = empty.placedOn(BoardSurface.table, 10);
    expect(table.height, 0.75);
    // Mudar de ideias muda também a proposta.
    expect(table.placedOn(BoardSurface.fridge, 10).height, 1.8);
    expect(table.placedOn(BoardSurface.ceiling, 2.2).height, 2.2);
    final measured = empty.copyWith(height: 0.9);
    expect(measured.placedOn(BoardSurface.fridge, 10).height, 0.9);
    expect(empty.placedOn(BoardSurface.other, 10).height, isNull);
  });
}
