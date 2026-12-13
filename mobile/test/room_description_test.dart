import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:wisentry_mobile/models/room_description.dart';

// O mesmo ficheiro que a API e o código de treino verificam.
Map<String, dynamic> example() =>
    jsonDecode(File('../docs/room_description_example.json').readAsStringSync())
        as Map<String, dynamic>;

void main() {
  test('lê e volta a escrever o exemplo da documentação', () {
    final room = RoomDescription.fromJson(example());

    expect(room.kind, RoomKind.livingRoom);
    expect((room.width, room.depth, room.ceiling), (5.0, 4.5, 2.6));
    expect(room.openings.first.isMainDoor, isTrue);
    expect(room.openings.last.wall, RoomWall.far);
    expect(room.furniture.single.kind, FurnitureKind.sofa);
    expect(room.receiver.surface, BoardSurface.chair);
    expect(room.missing, isEmpty);
    expect(room.toJson(), example());
  });

  test('uma sala nova diz o que falta', () {
    final room = RoomDescription.empty(4, 3);

    expect(room.openings.single.isMainDoor, isTrue);
    expect(room.missing, [
      'posição do recetor',
      'altura do recetor',
      'onde está o recetor',
      'posição do router',
      'altura do router',
      'onde está o router',
    ]);
  });

  test('uma altura acima do teto não pode ser guardada', () {
    final room = RoomDescription.fromJson(example());

    expect(room.copyWith(ceiling: () => 1.5).missing, isEmpty);
    expect(room.copyWith(receiver: room.receiver.copyWith(height: 3)).missing, [
      'altura do recetor (é maior do que o teto)',
    ]);
  });

  test('mudar o tamanho mantém tudo dentro da sala', () {
    final room = RoomDescription.fromJson(example()).resized(2, 1.5);

    expect((room.receiver.x, room.receiver.y), (2.0, 0.9));
    expect((room.emitter.x, room.emitter.y), (0.3, 1.5));
    final sofa = room.furniture.single.area;
    expect((sofa.left, sofa.near, sofa.width, sofa.depth), (0, 0, 0.9, 1.5));
    for (final opening in room.openings) {
      final (start, end) = opening.ends(room.width, room.depth);
      for (final point in [start, end]) {
        expect(point.x, inInclusiveRange(0, 2));
        expect(point.y, inInclusiveRange(0, 1.5));
      }
    }
  });

  test('uma janela encosta à parede mais perto', () {
    const window = RoomOpening(OpeningKind.window, RoomWall.far, 1, 1.2);

    RoomOpening moved(double x, double y) => window.movedTo((x: x, y: y), 5, 4);

    expect(moved(0.2, 2).wall, RoomWall.left);
    expect(moved(4.9, 2).wall, RoomWall.right);
    expect(moved(2, -1).wall, RoomWall.door);
    expect(moved(4.9, 2).offset, 1.4);
    // Não passa do canto.
    expect(moved(4.9, 3.5).offset, 2.8);
  });

  test('a entrada nunca sai da parede da porta', () {
    final door = RoomDescription.empty(5, 4).openings.single;

    final moved = door.movedTo((x: 4.9, y: 3.9), 5, 4, keepWall: true);

    expect((moved.wall, moved.offset), (RoomWall.door, 4.2));
  });

  test('apaga os campos opcionais', () {
    final room = RoomDescription.fromJson(
      example(),
    ).copyWith(ceiling: () => null, usualArea: () => null);

    expect(room.toJson()['ceiling'], isNull);
    expect(room.toJson()['fall_area'], isNull);
    expect(room.width, 5);
  });

  for (final (name, change) in <(String, Map<String, dynamic>)>[
    ('outra versão', {'schema': 1}),
    ('sem tamanho', {'size': null}),
    (
      'tamanho zero',
      {
        'size': [0, 4],
      },
    ),
    ('tipo desconhecido', {'kind': 'garagem'}),
    ('placa que não é um objeto', {'receiver': 3}),
    (
      'móvel sem posição',
      {
        'furniture': [
          {'kind': 'sofa', 'height': 1, 'material': 'wood'},
        ],
      },
    ),
  ]) {
    test('recusa $name', () {
      expect(
        () => RoomDescription.fromJson({...example(), ...change}),
        throwsFormatException,
      );
    });
  }

  test('lê números inteiros e móveis que não conhece', () {
    final json = example()
      ..['size'] = [5, 4]
      ..['furniture'] = [
        {
          'kind': 'piano',
          'x': [0, 1],
          'y': [0, 1],
          'height': 1,
          'material': 'wood',
        },
      ];

    final room = RoomDescription.fromJson(json);

    expect(room.depth, 4.0);
    expect(room.furniture.single.kind, FurnitureKind.other);
  });

  test('lê e escreve metros com vírgula', () {
    expect(parseMetres(' 4,5 '), 4.5);
    expect(parseMetres('4.5'), 4.5);
    expect(parseMetres(''), isNull);
    expect(parseMetres('4,5m'), isNull);
    expect(parseMetres('NaN'), isNull);
    expect(formatMetres(4.5), '4,5');
    expect(formatMetres(10), '10');
    expect(formatMetres(0.305), '0,31');
    expect(formatMetres(0), '0');
  });
}
