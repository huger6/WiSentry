// Transforma o que foi marcado com a câmara na descrição da sala.
//
// A câmara dá pontos do chão junto às paredes, o sítio do telemóvel encostado a cada placa e uma
// linha de visão para o teto (MeasureActivity.kt). As paredes medem-se junto ao chão em qualquer
// sítio livre, de perto: os cantos ficam muitas vezes tapados por móveis, e apontar de longe,
// rasante ao chão, dá erros de dezenas de centímetros. Aqui calcula-se o retângulo da sala e a
// posição de cada coisa nele.

import 'dart:math' as math;

import '../models/room_description.dart';
import 'native_tools.dart';

/// O que a pessoa faz, por ordem, com a câmara.
const roomScanSteps = [
  MeasureStep.start(
    'floor',
    'Encontrar o chão',
    'Aponte para o chão, a uns 2 metros, e mova o telemóvel devagar. Quando o '
        'chão aparecer a verde e o círculo ficar verde, toque em Marcar.',
  ),
  MeasureStep.floor(
    'door_wall',
    'Parede da porta',
    'Aponte para onde a parede da porta de entrada toca no chão, perto de uma '
        'das pontas.',
    again:
        'Agora perto da outra ponta da mesma parede, longe do primeiro ponto.',
    count: 2,
    line: true,
    apart: 0.8,
  ),
  MeasureStep.floor(
    'door',
    'Porta de entrada',
    'Aponte para o chão, num dos lados da porta.',
    again: 'Agora o outro lado da porta.',
    count: 2,
    optional: true,
    line: true,
    apart: 0.4,
  ),
  MeasureStep.floor(
    'left_wall',
    'Parede da esquerda',
    'Com a porta nas costas, é a parede à sua esquerda. Aproxime-se e aponte '
        'para onde ela toca no chão, num sítio sem móveis.',
  ),
  MeasureStep.floor(
    'far_wall',
    'Parede do fundo',
    'A parede em frente à porta. Aproxime-se e aponte para onde ela toca no '
        'chão.',
  ),
  MeasureStep.floor(
    'right_wall',
    'Parede da direita',
    'Com a porta nas costas, é a parede à sua direita. Aproxime-se e aponte '
        'para onde ela toca no chão.',
  ),
  MeasureStep.here(
    'receiver',
    'Recetor WiSentry',
    'Leve o telemóvel até ao recetor, encoste a parte de cima à antena e toque '
        'em Marcar.',
    optional: true,
  ),
  MeasureStep.here(
    'emitter',
    'Router Wi-Fi',
    'Agora leve o telemóvel até ao router (ou ao emissor WiSentry), encoste-o à '
        'antena e toque em Marcar.',
    optional: true,
  ),
  MeasureStep.floor(
    'usual_area',
    'Onde a pessoa passa mais tempo',
    'Aponte para um canto dessa zona do chão, por exemplo em frente ao sofá.',
    again: 'Agora o canto oposto da mesma zona.',
    count: 2,
    optional: true,
    line: true,
    apart: 0.3,
  ),
  MeasureStep.ray(
    'ceiling',
    'Altura do teto',
    'Aponte para onde uma parede toca no teto. A mais afastada de si é a mais '
        'fácil.',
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

/// Um ponto ou uma direção no chão, sem a altura (o y do ARCore).
typedef _Flat = ({double x, double z});

_Flat _flat(List<double> values, [int start = 0]) =>
    (x: values[start], z: values[start + 2]);

_Flat _minus(_Flat a, _Flat b) => (x: a.x - b.x, z: a.z - b.z);

_Flat _times(_Flat a, double factor) => (x: a.x * factor, z: a.z * factor);

double _dot(_Flat a, _Flat b) => a.x * b.x + a.z * b.z;

double _length(_Flat a) => math.sqrt(_dot(a, a));

const _minSide = 1.0;
const _maxSide = 25.0;

/// Quanto uma marca pode ficar fora do retângulo antes de se avisar.
const _maxOutside = 0.5;

/// Um teto mais baixo do que isto foi mal apontado.
const _minCeiling = 1.8;

/// Calcula a sala. Lança [MeasureException] quando as paredes não fazem uma sala.
RoomScan roomFromMarks(MeasureMarks marks) {
  List<double>? first(String id) => switch (marks[id]) {
    [final mark, ...] => mark,
    _ => null,
  };
  List<double> wall(String id, String name) =>
      first(id) ?? (throw MeasureException('Falta marcar a parede $name.'));

  // A parede da porta dá a direção da sala; o y da planta começa nela.
  final doorWall = marks['door_wall'];
  if (doorWall == null || doorWall.length < 2) {
    throw const MeasureException('Falta marcar a parede da porta.');
  }
  final origin = _flat(doorWall[0]);
  final along = _minus(_flat(doorWall[1]), origin);
  if (_length(along) < 0.5) {
    throw const MeasureException(
      'Os dois pontos da parede da porta ficaram muito perto. Meça outra vez, '
      'com eles mais afastados.',
    );
  }
  final alongUnit = _times(along, 1 / _length(along));

  // Para dentro da sala, a direito: da parede da porta até à do fundo.
  final farWall = wall('far_wall', 'do fundo');
  final toFar = _minus(_flat(farWall), origin);
  final inward = _minus(toFar, _times(alongUnit, _dot(toFar, alongUnit)));
  final depth = _length(inward);
  if (depth < _minSide) {
    throw const MeasureException(
      'A parede do fundo ficou demasiado perto da parede da porta. Meça outra '
      'vez.',
    );
  }
  final yAxis = _times(inward, 1 / depth);
  // A direita de quem entra. O ARCore segue a regra da mão direita, com y para cima: quem olha
  // para (x, z) tem a direita em (-z, x). Por isso não importa se as paredes da esquerda e da
  // direita foram trocadas.
  final xAxis = (x: -yAxis.z, z: yAxis.x);

  final left = _dot(
    _minus(_flat(wall('left_wall', 'da esquerda')), origin),
    xAxis,
  );
  final right = _dot(
    _minus(_flat(wall('right_wall', 'da direita')), origin),
    xAxis,
  );
  final start = math.min(left, right);
  final width = (right - left).abs();
  if (width < _minSide) {
    throw const MeasureException(
      'As paredes da esquerda e da direita ficaram demasiado perto. Meça outra '
      'vez.',
    );
  }
  if (width > _maxSide || depth > _maxSide) {
    throw const MeasureException(
      'A sala ficou demasiado grande. Meça outra vez.',
    );
  }

  /// Onde fica, na planta, uma marca da câmara (a altura não conta).
  RoomPoint place(List<double> values) {
    final offset = _minus(_flat(values), origin);
    return (x: _dot(offset, xAxis) - start, y: _dot(offset, yAxis));
  }

  bool outside(RoomPoint point) =>
      point.x < -_maxOutside ||
      point.x > width + _maxOutside ||
      point.y < -_maxOutside ||
      point.y > depth + _maxOutside;

  final warnings = <String>[];
  // Numa sala retangular, a parede da porta e a do fundo ficam entre as outras duas.
  if ([doorWall[0], doorWall[1], farWall].map(place).any(outside)) {
    warnings.add(
      'A sala não parece um retângulo. Foi usado o retângulo mais parecido: '
      'confirme-o no desenho.',
    );
  }

  var room = RoomDescription.empty(width, depth);

  if (first('ceiling') case final mark?) {
    final height = _ceilingHeight(mark, place(mark), xAxis, yAxis, room);
    if (height != null && height >= _minCeiling && height <= maxHeight) {
      room = room.copyWith(ceiling: () => _round(height));
    } else {
      warnings.add('Não foi possível medir a altura do teto.');
    }
  }

  RoomBoard board(String id, String name) {
    final mark = first(id);
    if (mark == null) return const RoomBoard();
    final point = place(mark);
    final inside = room.limit(point);
    if ((inside.x - point.x).abs() > _maxOutside ||
        (inside.y - point.y).abs() > _maxOutside) {
      warnings.add('O $name ficou fora da sala. Confirme-o no desenho.');
    }
    return RoomBoard(
      x: inside.x,
      y: inside.y,
      height: _round(math.max(0, math.min(mark[1], room.heightLimit))),
    );
  }

  room = room.copyWith(
    receiver: board('receiver', 'recetor'),
    emitter: board('emitter', 'router'),
  );

  if (marks['door'] case [final firstSide, final secondSide, ...]) {
    final a = place(firstSide);
    final b = place(secondSide);
    if (a.y.abs() > 2 * _maxOutside || b.y.abs() > 2 * _maxOutside) {
      warnings.add(
        'A porta não ficou junto da parede da porta. Confirme-a no desenho.',
      );
    }
    final door = RoomOpening(
      OpeningKind.door,
      RoomWall.door,
      math.min(a.x, b.x),
      math.max((b.x - a.x).abs(), 0.5),
    );
    room = room.copyWith(openings: [door.inside(width, depth)]);
  }
  if (marks['usual_area'] case [final firstCorner, final secondCorner, ...]) {
    final a = place(firstCorner);
    final b = place(secondCorner);
    final area = RoomArea(
      math.min(a.x, b.x),
      math.min(a.y, b.y),
      math.max((b.x - a.x).abs(), 0.3),
      math.max((b.y - a.y).abs(), 0.3),
    );
    room = room.copyWith(usualArea: () => area.inside(width, depth));
  }
  return RoomScan(room, warnings);
}

/// A altura onde a linha de visão [ray] encontra a primeira parede. Nulo se não encontrar
/// nenhuma à frente.
double? _ceilingHeight(
  List<double> ray,
  RoomPoint from,
  _Flat xAxis,
  _Flat yAxis,
  RoomDescription room,
) {
  final direction = _flat(ray, 3);
  final dx = _dot(direction, xAxis);
  final dy = _dot(direction, yAxis);
  double? nearest;
  void meet(double t, double other, double length) {
    // Um pouco de folga: a linha pode bater mesmo num canto.
    if (t > 0 && other >= -0.3 && other <= length + 0.3) {
      if (nearest == null || t < nearest!) nearest = t;
    }
  }

  if (dx.abs() > 1e-6) {
    for (final wallX in [0.0, room.width]) {
      final t = (wallX - from.x) / dx;
      meet(t, from.y + t * dy, room.depth);
    }
  }
  if (dy.abs() > 1e-6) {
    for (final wallY in [0.0, room.depth]) {
      final t = (wallY - from.y) / dy;
      meet(t, from.x + t * dx, room.width);
    }
  }
  return switch (nearest) {
    final t? => ray[1] + t * ray[4],
    null => null,
  };
}

double _round(double value) => (value * 100).round() / 100;
