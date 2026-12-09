import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';
import 'package:wisentry_mobile/models/room_description.dart';
import 'package:wisentry_mobile/services/native_tools.dart';
import 'package:wisentry_mobile/services/room_scan.dart';

/// Uma sala com lugar e direção quaisquer no mundo da câmara, como o ARCore a vê: y para cima e
/// regra da mão direita, por isso quem olha para -z tem a direita em +x. Na planta, x vai para a
/// direita de quem entra e y para dentro da sala.
class CameraWorld {
  CameraWorld({this.turn = 0.7});

  /// Rotação da sala em torno da vertical.
  final double turn;

  List<double> point(double x, double y, [double height = 0]) => [
    1.3 + x * math.cos(turn) + y * math.sin(turn),
    height,
    -2.1 + x * math.sin(turn) - y * math.cos(turn),
  ];

  /// Linha de visão de um sítio da sala para outro.
  List<double> ray((double, double, double) from, (double, double, double) to) {
    final start = point(from.$1, from.$2, from.$3);
    final end = point(to.$1, to.$2, to.$3);
    return [...start, for (var i = 0; i < 3; i++) end[i] - start[i]];
  }

  MeasureMarks marks({double width = 4.6, double depth = 3.6}) => {
    'door_wall': [point(0.8, 0), point(3.9, 0)],
    'left_wall': [point(0, 2.2)],
    'far_wall': [point(1.7, depth)],
    'right_wall': [point(width, 1.1)],
    'receiver': [point(4.4, 0.6, 0.8)],
    'emitter': [point(0.3, 3.2, 1.1)],
  };
}

void main() {
  for (final world in [
    CameraWorld(),
    CameraWorld(turn: -2.4),
    CameraWorld(turn: 3.1),
  ]) {
    test('mede a sala (rotação ${world.turn})', () {
      final scan = roomFromMarks({
        ...world.marks(),
        'door': [world.point(3.4, 0.05), world.point(2.6, -0.05)],
        'usual_area': [world.point(3.1, 2.4), world.point(1.6, 1.2)],
        'ceiling': [world.ray((1, 1, 1.5), (2.5, 3.6, 2.6))],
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
    final marks = CameraWorld().marks()
      ..remove('receiver')
      ..remove('emitter');
    final room = roomFromMarks(marks).room;
    expect(room.ceiling, isNull);
    expect(room.usualArea, isNull);
    expect(room.openings.single.isMainDoor, isTrue);
    // As placas põem-se depois no desenho.
    expect(room.receiver.position, isNull);
    expect(room.emitter.position, isNull);
  });

  test('marcas com erros pequenos dão quase a mesma sala', () {
    final world = CameraWorld();
    final scan = roomFromMarks({
      ...world.marks(),
      'door_wall': [world.point(0.8, 0.05), world.point(3.9, -0.04)],
      'far_wall': [world.point(1.7, 3.65)],
      'right_wall': [world.point(4.56, 1.1)],
    });
    expect(scan.warnings, isEmpty);
    expect(scan.room.width, closeTo(4.6, 0.1));
    expect(scan.room.depth, closeTo(3.6, 0.1));
  });

  test('trocar as paredes da esquerda e da direita não muda a sala', () {
    final world = CameraWorld();
    final marks = world.marks();
    final swapped = roomFromMarks({
      ...marks,
      'left_wall': marks['right_wall']!,
      'right_wall': marks['left_wall']!,
    }).room;
    expect((swapped.width, swapped.depth), (4.6, 3.6));
    expect(swapped.receiver.x, closeTo(4.4, 0.011));
  });

  test('o teto mede-se em qualquer parede', () {
    final world = CameraWorld();
    for (final top in [(0.0, 2.0, 2.45), (4.6, 1.5, 2.45), (2.0, 0.0, 2.45)]) {
      final scan = roomFromMarks({
        ...world.marks(),
        'ceiling': [world.ray((2.3, 1.8, 1.4), top)],
      });
      expect(scan.room.ceiling, closeTo(2.45, 0.011), reason: '$top');
    }
  });

  test('uma sala que não é retangular avisa', () {
    final world = CameraWorld();
    final scan = roomFromMarks({
      ...world.marks(),
      'door_wall': [world.point(0.8, 0), world.point(6.6, 0)],
    });
    expect(scan.warnings.single, contains('não parece um retângulo'));
  });

  test('uma placa marcada fora da sala fica encostada à parede', () {
    final world = CameraWorld();
    final scan = roomFromMarks({
      ...world.marks(),
      'emitter': [world.point(-1.5, 3.2, 1.1)],
    });
    expect(scan.room.emitter.x, 0);
    expect(scan.warnings.single, contains('fora da sala'));
  });

  test('uma porta longe da parede da porta avisa', () {
    final world = CameraWorld();
    final scan = roomFromMarks({
      ...world.marks(),
      'door': [world.point(3.4, 2), world.point(2.6, 2)],
    });
    expect(scan.warnings.single, contains('porta'));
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

  test('uma linha para o teto que não bate em parede nenhuma é ignorada', () {
    final world = CameraWorld();
    final scan = roomFromMarks({
      ...world.marks(),
      'ceiling': [
        [...world.point(2, 2, 1.5), 0, 1, 0],
      ],
    });
    expect(scan.room.ceiling, isNull);
    expect(scan.warnings.single, contains('teto'));
  });

  test('marcas que não fazem uma sala são recusadas', () {
    final world = CameraWorld();
    final marks = world.marks();
    for (final wrong in [
      {...marks}..remove('far_wall'),
      {...marks}..remove('left_wall'),
      {
        ...marks,
        'door_wall': [world.point(1, 0)],
      },
      // Os dois pontos da parede da porta quase no mesmo sítio.
      {
        ...marks,
        'door_wall': [world.point(1, 0), world.point(1.2, 0)],
      },
      // A parede do fundo marcada na parede da porta.
      {
        ...marks,
        'far_wall': [world.point(2, 0.3)],
      },
      world.marks(width: 0.4),
      world.marks(depth: 40),
    ]) {
      expect(() => roomFromMarks(wrong), throwsA(isA<MeasureException>()));
    }
  });

  test('lê as marcas enviadas pelo Android', () {
    expect(
      NativeTools.parseMarks(
        '{"door_wall": [[1, 0, -2.5]], "ceiling": [[1,2,3,0,0,1],[0,0,0,1,0,0]]}',
      ),
      {
        'door_wall': [
          [1.0, 0.0, -2.5],
        ],
        'ceiling': [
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
      expect(json['kind'], isIn(['start', 'floor', 'here', 'ray']));
      expect(json['title'], isNotEmpty);
      expect(json['text'], isNotEmpty);
      expect(json['line'], isA<bool>());
      expect(json['apart'], isA<double>());
      // A segunda marca precisa de outro texto.
      expect(step.again != null, step.count > 1);
      expect(ids.add(step.id), isTrue);
    }
    expect(roomScanSteps.first.kind, 'start');
    // O que roomFromMarks lê tem de ser marcado, e o que é obrigatório não se pode saltar.
    final required = {'door_wall', 'left_wall', 'far_wall', 'right_wall'};
    for (final step in roomScanSteps) {
      if (required.contains(step.id)) expect(step.optional, isFalse);
    }
    expect(ids.containsAll({...required, 'receiver', 'emitter'}), isTrue);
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
