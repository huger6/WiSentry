// Transforma o que foi marcado com a câmara na descrição da sala. A câmara dá pontos do chão
// e linhas de visão; aqui calculam-se o tamanho da sala e a posição de cada coisa.

import 'dart:math' as math;

import '../models/room_description.dart';
import 'native_tools.dart';

/// O que a pessoa faz, por ordem, com a câmara.
const roomScanSteps = [
  MeasureStep.start(
    'floor',
    'Encontrar o chão',
    'Aponte para o chão, a uns 2 metros, até o círculo ficar verde. '
        'Depois toque em Marcar.',
  ),
  MeasureStep.floor(
    'front_left',
    'Canto à esquerda da porta',
    'Fique à porta de entrada, virado para dentro. Aponte para o canto do chão '
        'à sua esquerda, na parede da porta.',
    outline: true,
  ),
  MeasureStep.floor(
    'front_right',
    'Canto à direita da porta',
    'Agora o canto do chão à sua direita, na mesma parede.',
    outline: true,
  ),
  MeasureStep.floor(
    'back_right',
    'Canto do fundo, à direita',
    'Se um móvel tapar o canto, aponte para o sítio onde ele estaria no chão.',
    outline: true,
  ),
  MeasureStep.floor(
    'back_left',
    'Canto do fundo, à esquerda',
    'O último canto do chão.',
    outline: true,
  ),
  MeasureStep.ray(
    'receiver',
    'Recetor WiSentry',
    'Aponte para a antena do recetor e toque em Marcar.',
    again:
        'Dê dois passos para o lado e aponte outra vez para o mesmo sítio do '
        'recetor.',
  ),
  MeasureStep.ray(
    'emitter',
    'Router Wi-Fi',
    'Aponte para o router (ou para o emissor WiSentry) e toque em Marcar.',
    again:
        'Dê dois passos para o lado e aponte outra vez para o mesmo sítio do '
        'router.',
  ),
  MeasureStep.floor(
    'door',
    'Porta de entrada',
    'Aponte para o chão, num dos lados da porta.',
    again: 'Agora o outro lado da porta.',
    count: 2,
    optional: true,
  ),
  MeasureStep.floor(
    'usual_area',
    'Onde a pessoa passa mais tempo',
    'Aponte para um canto dessa zona do chão, por exemplo em frente ao sofá.',
    again: 'Agora o canto oposto da mesma zona.',
    count: 2,
    optional: true,
  ),
  MeasureStep.ray(
    'ceiling',
    'Altura do teto',
    'Aponte para o canto do teto por cima do canto do fundo, à direita.',
    count: 1,
    optional: true,
  ),
];

class RoomScan {
  const RoomScan(this.room, this.warnings);

  /// Falta só dizer em que está cada placa: isso não se vê na câmara.
  final RoomDescription room;

  /// O que convém confirmar, em palavras.
  final List<String> warnings;
}

typedef _Vector = ({double x, double y, double z});

_Vector _vector(List<double> values, [int start = 0]) =>
    (x: values[start], y: values[start + 1], z: values[start + 2]);

_Vector _minus(_Vector a, _Vector b) =>
    (x: a.x - b.x, y: a.y - b.y, z: a.z - b.z);

_Vector _plus(_Vector a, _Vector b) =>
    (x: a.x + b.x, y: a.y + b.y, z: a.z + b.z);

_Vector _times(_Vector a, double factor) =>
    (x: a.x * factor, y: a.y * factor, z: a.z * factor);

double _dot(_Vector a, _Vector b) => a.x * b.x + a.y * b.y + a.z * b.z;

double _length(_Vector a) => math.sqrt(_dot(a, a));

/// Uma linha de visão: de onde se apontou e para que lado.
class _Ray {
  _Ray(List<double> values)
    : from = _vector(values),
      along = _unit(_vector(values, 3));

  _Ray.vertical(this.from) : along = (x: 0, y: 1, z: 0);

  final _Vector from;
  final _Vector along;

  static _Vector _unit(_Vector a) => _times(a, 1 / _length(a));

  _Vector at(double distance) => _plus(from, _times(along, distance));
}

/// O ponto onde duas linhas mais se aproximam, e a que distância passam uma da outra.
/// Nulo quando são paralelas ou se cruzam atrás da câmara.
({_Vector point, double gap})? _crossing(_Ray a, _Ray b) {
  final between = _minus(a.from, b.from);
  final cosine = _dot(a.along, b.along);
  final divisor = 1 - cosine * cosine;
  if (divisor < 1e-4) return null;
  final alongA = _dot(a.along, between);
  final alongB = _dot(b.along, between);
  final distanceA = (cosine * alongB - alongA) / divisor;
  final distanceB = (alongB - cosine * alongA) / divisor;
  if (distanceA <= 0 || distanceB <= 0) return null;
  final pointA = a.at(distanceA);
  final pointB = b.at(distanceB);
  return (
    point: _times(_plus(pointA, pointB), 0.5),
    gap: _length(_minus(pointA, pointB)),
  );
}

/// Acima disto, as duas marcas não apontavam para a mesma coisa.
const _maxGap = 0.4;

/// Diferença aceitável entre paredes opostas.
const _maxSkew = 0.4;

const _minSide = 1.0;
const _maxSide = 25.0;

/// Calcula a sala. Lança [MeasureException] quando os cantos não fazem uma sala.
RoomScan roomFromMarks(MeasureMarks marks) {
  _Vector corner(String id) => switch (marks[id]) {
    [final mark, ...] => _vector(mark),
    _ => throw const MeasureException('Falta marcar um canto da sala.'),
  };
  final frontLeft = corner('front_left');
  final frontRight = corner('front_right');
  final backRight = corner('back_right');
  final backLeft = corner('back_left');
  final warnings = <String>[];

  // O retângulo mais parecido com os quatro cantos.
  final across = _plus(
    _minus(frontRight, frontLeft),
    _minus(backRight, backLeft),
  );
  final into = _plus(
    _minus(backLeft, frontLeft),
    _minus(backRight, frontRight),
  );
  if (_length(across) < 2 * _minSide || _length(into) < 2 * _minSide) {
    throw const MeasureException(
      'Os cantos ficaram demasiado perto uns dos outros. Meça outra vez.',
    );
  }
  final xAxis = _times(across, 1 / _length(across));
  final straight = _minus(into, _times(xAxis, _dot(into, xAxis)));
  if (_length(straight) < 2 * _minSide) {
    throw const MeasureException(
      'Os cantos ficaram em linha. Marque-os por ordem, à volta da sala.',
    );
  }
  final yAxis = _times(straight, 1 / _length(straight));
  final width = _dot(across, xAxis) / 2;
  final depth = _dot(into, yAxis) / 2;
  if (width > _maxSide || depth > _maxSide) {
    throw const MeasureException(
      'A sala ficou demasiado grande. Meça outra vez.',
    );
  }
  final center = _times(
    _plus(_plus(frontLeft, frontRight), _plus(backLeft, backRight)),
    0.25,
  );
  RoomPoint place(_Vector point) {
    final offset = _minus(point, center);
    return (
      x: _dot(offset, xAxis) + width / 2,
      y: _dot(offset, yAxis) + depth / 2,
    );
  }

  final corners = [
    (frontLeft, (x: 0.0, y: 0.0)),
    (frontRight, (x: width, y: 0.0)),
    (backRight, (x: width, y: depth)),
    (backLeft, (x: 0.0, y: depth)),
  ];
  for (final (marked, expected) in corners) {
    final found = place(marked);
    final error = math.sqrt(
      math.pow(found.x - expected.x, 2) + math.pow(found.y - expected.y, 2),
    );
    if (error > _maxSkew) {
      warnings.add(
        'A sala não parece um retângulo. Foi usado o retângulo mais parecido.',
      );
      break;
    }
  }

  var room = RoomDescription.empty(width, depth);

  if (marks['ceiling'] case [final mark, ...]) {
    final found = _crossing(_Ray(mark), _Ray.vertical(backRight));
    if (found != null &&
        found.gap <= _maxGap &&
        found.point.y >= 1.8 &&
        found.point.y <= maxHeight) {
      room = room.copyWith(ceiling: () => _round(found.point.y));
    } else {
      warnings.add('Não foi possível medir a altura do teto.');
    }
  }

  RoomBoard board(String id, String name) {
    final lines = marks[id];
    final found = lines == null || lines.length < 2
        ? null
        : _crossing(_Ray(lines[0]), _Ray(lines[1]));
    if (found == null || found.gap > _maxGap) {
      warnings.add('Confirme no desenho onde está o $name.');
      if (found == null) return const RoomBoard();
    }
    final point = place(found.point);
    final inside = room.limit(point);
    if ((inside.x - point.x).abs() > 0.5 || (inside.y - point.y).abs() > 0.5) {
      warnings.add('O $name ficou fora da sala. Confirme-o no desenho.');
    }
    return RoomBoard(
      x: inside.x,
      y: inside.y,
      height: _round(math.max(0, math.min(found.point.y, room.heightLimit))),
    );
  }

  room = room.copyWith(
    receiver: board('receiver', 'recetor'),
    emitter: board('emitter', 'router'),
  );

  if (marks['door'] case [final first, final second, ...]) {
    final start = place(_vector(first)).x;
    final end = place(_vector(second)).x;
    final door = RoomOpening(
      OpeningKind.door,
      RoomWall.door,
      math.min(start, end),
      math.max((end - start).abs(), 0.5),
    );
    room = room.copyWith(openings: [door.inside(width, depth)]);
  }
  if (marks['usual_area'] case [final first, final second, ...]) {
    final start = place(_vector(first));
    final end = place(_vector(second));
    final area = RoomArea(
      math.min(start.x, end.x),
      math.min(start.y, end.y),
      math.max((end.x - start.x).abs(), 0.3),
      math.max((end.y - start.y).abs(), 0.3),
    );
    room = room.copyWith(usualArea: () => area.inside(width, depth));
  }
  return RoomScan(room, warnings);
}

double _round(double value) => (value * 100).round() / 100;
