// Sala descrita pelo cuidador, no formato de docs/rooms.md. Medidas em metros.
//
// O ponto (0, 0) é o canto da esquerda de quem entra pela porta principal: x vai para a
// direita ao longo da parede da porta e y vai para dentro da sala.

import 'dart:math' as math;

enum RoomKind {
  livingRoom('living_room', 'Sala de estar'),
  bedroom('bedroom', 'Quarto'),
  kitchen('kitchen', 'Cozinha'),
  bathroom('bathroom', 'Casa de banho'),
  hallway('hallway', 'Corredor'),
  office('office', 'Escritório'),
  classroom('classroom', 'Sala de aula'),
  other('other', 'Outra');

  const RoomKind(this.code, this.label);

  final String code;
  final String label;
}

enum WallMaterial {
  brick('brick', 'Tijolo'),
  concrete('concrete', 'Betão'),
  plasterboard('plasterboard', 'Pladur'),
  wood('wood', 'Madeira'),
  other('other', 'Outro');

  const WallMaterial(this.code, this.label);

  final String code;
  final String label;
}

enum BoardSurface {
  floor('floor', 'Chão', 0),
  chair('chair', 'Cadeira', 0.45),
  table('table', 'Mesa', 0.75),
  shelf('shelf', 'Prateleira', 1.2),
  cabinet('cabinet', 'Armário', 1),
  tvStand('tv_stand', 'Móvel da TV', 0.5),
  fridge('fridge', 'Frigorífico', 1.8),
  appliance('appliance', 'Aparelho', 1),
  windowSill('window_sill', 'Parapeito', 0.95),
  wall('wall', 'Parede', 1.5),
  ceiling('ceiling', 'Teto', 2.4),
  other('other', 'Outro sítio', null);

  const BoardSurface(this.code, this.label, this.typicalHeight);

  final String code;
  final String label;

  /// Altura habitual, para começar por um valor próximo do certo.
  final double? typicalHeight;
}

enum FurnitureMaterial {
  wood('wood', 'Madeira'),
  metal('metal', 'Metal'),
  glass('glass', 'Vidro'),
  fabric('fabric', 'Tecido'),
  stone('stone', 'Pedra'),
  plastic('plastic', 'Plástico'),
  other('other', 'Outro');

  const FurnitureMaterial(this.code, this.label);

  final String code;
  final String label;
}

/// Móveis que a app sabe desenhar, com o tamanho habitual de cada um.
enum FurnitureKind {
  sofa('sofa', 'Sofá', 2, 0.9, 0.8, FurnitureMaterial.fabric),
  table('table', 'Mesa', 1.2, 0.8, 0.75, FurnitureMaterial.wood),
  bed('bed', 'Cama', 1.5, 2, 0.5, FurnitureMaterial.fabric),
  wardrobe('wardrobe', 'Roupeiro', 1.2, 0.6, 2, FurnitureMaterial.wood),
  cabinet('cabinet', 'Armário ou estante', 1, 0.4, 1, FurnitureMaterial.wood),
  fridge('fridge', 'Frigorífico', 0.7, 0.7, 1.8, FurnitureMaterial.metal),
  appliance('appliance', 'Aparelho', 0.6, 0.6, 0.9, FurnitureMaterial.metal),
  other('other', 'Outro móvel', 1, 1, 1, FurnitureMaterial.other);

  const FurnitureKind(
    this.code,
    this.label,
    this.width,
    this.depth,
    this.height,
    this.material,
  );

  final String code;
  final String label;
  final double width;
  final double depth;
  final double height;
  final FurnitureMaterial material;
}

enum OpeningKind {
  door('door', 'Porta', 0.8),
  window('window', 'Janela', 1.2);

  const OpeningKind(this.code, this.label, this.width);

  final String code;
  final String label;
  final double width;
}

enum RoomWall { door, right, far, left }

typedef RoomPoint = ({double x, double y});

const minRoomSize = 0.5;
const maxRoomSize = 50.0;
const minCeiling = 1.5;
const maxHeight = 10.0;

/// Margem das medidas tiradas à mão, igual à do servidor.
const _margin = 0.01;

double _round(double value) => (value * 100).round() / 100;

double _limit(double value, double low, double high) =>
    math.max(low, math.min(value, high));

/// Onde está uma das placas. Os valores são nulos enquanto não forem indicados.
class RoomBoard {
  const RoomBoard({this.x, this.y, this.height, this.surface});

  final double? x;
  final double? y;
  final double? height;
  final BoardSurface? surface;

  /// Posição no desenho, se já foi colocada.
  RoomPoint? get position => switch ((x, y)) {
    (final x?, final y?) => (x: x, y: y),
    _ => null,
  };

  RoomBoard copyWith({
    double? x,
    double? y,
    double? height,
    BoardSurface? surface,
  }) => RoomBoard(
    x: x ?? this.x,
    y: y ?? this.y,
    height: height ?? this.height,
    surface: surface ?? this.surface,
  );

  bool get complete => position != null && height != null && surface != null;

  /// Muda o sítio e propõe a altura habitual dele, se ainda ninguém mediu outra.
  RoomBoard placedOn(BoardSurface value, double heightLimit) {
    final typical = value.typicalHeight;
    final measured = height != null && height != surface?.typicalHeight;
    return copyWith(
      surface: value,
      height: measured || typical == null
          ? null
          : math.min(typical, heightLimit),
    );
  }

  Map<String, dynamic> toJson() => {
    'x': x,
    'y': y,
    'height': height,
    'on': surface?.code,
  };

  factory RoomBoard.fromJson(Object? json) {
    final data = _map(json);
    return RoomBoard(
      x: _optionalNumber(data['x']),
      y: _optionalNumber(data['y']),
      height: _optionalNumber(data['height']),
      surface: _optionalCode(
        data['on'],
        BoardSurface.values,
        (item) => item.code,
      ),
    );
  }
}

/// Um retângulo no chão.
class RoomArea {
  const RoomArea(this.left, this.near, this.width, this.depth);

  /// Distância à parede da esquerda.
  final double left;

  /// Distância à parede da porta.
  final double near;
  final double width;
  final double depth;

  bool contains(RoomPoint point) =>
      point.x >= left &&
      point.x <= left + width &&
      point.y >= near &&
      point.y <= near + depth;

  /// O mesmo retângulo, encolhido e empurrado até caber na sala.
  RoomArea inside(double roomWidth, double roomDepth) {
    final newWidth = _round(_limit(width, 0.1, roomWidth));
    final newDepth = _round(_limit(depth, 0.1, roomDepth));
    return RoomArea(
      _round(_limit(left, 0, roomWidth - newWidth)),
      _round(_limit(near, 0, roomDepth - newDepth)),
      newWidth,
      newDepth,
    );
  }

  Map<String, dynamic> toJson() => {
    'x': [_round(left), _round(left + width)],
    'y': [_round(near), _round(near + depth)],
  };

  factory RoomArea.fromJson(Map<String, dynamic> data) {
    final (left, right) = _pair(data['x']);
    final (near, far) = _pair(data['y']);
    return RoomArea(left, near, _round(right - left), _round(far - near));
  }
}

class RoomFurniture {
  const RoomFurniture(this.kind, this.area, this.height, this.material);

  final FurnitureKind kind;
  final RoomArea area;
  final double height;
  final FurnitureMaterial material;

  RoomFurniture copyWith({
    RoomArea? area,
    double? height,
    FurnitureMaterial? material,
  }) => RoomFurniture(
    kind,
    area ?? this.area,
    height ?? this.height,
    material ?? this.material,
  );

  Map<String, dynamic> toJson() => {
    'kind': kind.code,
    ...area.toJson(),
    'height': height,
    'material': material.code,
  };

  factory RoomFurniture.fromJson(Object? json) {
    final data = _map(json);
    return RoomFurniture(
      FurnitureKind.values.firstWhere(
        (item) => item.code == data['kind'],
        orElse: () => FurnitureKind.other,
      ),
      RoomArea.fromJson(data),
      _number(data['height']),
      _code(data['material'], FurnitureMaterial.values, (item) => item.code),
    );
  }
}

/// Porta ou janela, sempre numa das quatro paredes.
class RoomOpening {
  const RoomOpening(this.kind, this.wall, this.offset, this.width);

  final OpeningKind kind;
  final RoomWall wall;

  /// Distância ao início da parede (à esquerda, ou do lado da porta).
  final double offset;
  final double width;

  /// A porta por onde se entra: é ela que define a parede da porta.
  bool get isMainDoor => kind == OpeningKind.door && wall == RoomWall.door;

  double _length(double roomWidth, double roomDepth) =>
      wall == RoomWall.door || wall == RoomWall.far ? roomWidth : roomDepth;

  RoomOpening inside(double roomWidth, double roomDepth) {
    final length = _length(roomWidth, roomDepth);
    final newWidth = _round(_limit(width, 0.1, length));
    return RoomOpening(
      kind,
      wall,
      _round(_limit(offset, 0, length - newWidth)),
      newWidth,
    );
  }

  RoomOpening withWidth(double value) => RoomOpening(kind, wall, offset, value);

  RoomOpening withOffset(double value) => RoomOpening(kind, wall, value, width);

  /// Encosta a abertura à parede mais perto do ponto, centrada nele.
  RoomOpening movedTo(
    RoomPoint point,
    double roomWidth,
    double roomDepth, {
    bool keepWall = false,
  }) {
    final distances = {
      RoomWall.door: point.y,
      RoomWall.far: roomDepth - point.y,
      RoomWall.left: point.x,
      RoomWall.right: roomWidth - point.x,
    };
    var nearest = wall;
    if (!keepWall) {
      for (final entry in distances.entries) {
        if (entry.value < distances[nearest]!) nearest = entry.key;
      }
    }
    final along = nearest == RoomWall.door || nearest == RoomWall.far
        ? point.x
        : point.y;
    return RoomOpening(
      kind,
      nearest,
      along - width / 2,
      width,
    ).inside(roomWidth, roomDepth);
  }

  (RoomPoint, RoomPoint) ends(double roomWidth, double roomDepth) {
    final end = _round(offset + width);
    return switch (wall) {
      RoomWall.door => ((x: offset, y: 0), (x: end, y: 0)),
      RoomWall.far => ((x: offset, y: roomDepth), (x: end, y: roomDepth)),
      RoomWall.left => ((x: 0, y: offset), (x: 0, y: end)),
      RoomWall.right => ((x: roomWidth, y: offset), (x: roomWidth, y: end)),
    };
  }

  Map<String, dynamic> toJson(double roomWidth, double roomDepth) {
    final (start, end) = ends(roomWidth, roomDepth);
    return {
      'kind': kind.code,
      'from': [start.x, start.y],
      'to': [end.x, end.y],
    };
  }

  factory RoomOpening.fromJson(
    Object? json,
    double roomWidth,
    double roomDepth,
  ) {
    final data = _map(json);
    final (startX, startY) = _pair(data['from']);
    final (endX, endY) = _pair(data['to']);
    final horizontal = (endX - startX).abs() >= (endY - startY).abs();
    final center = (x: (startX + endX) / 2, y: (startY + endY) / 2);
    final wall = horizontal
        ? (center.y < roomDepth / 2 ? RoomWall.door : RoomWall.far)
        : (center.x < roomWidth / 2 ? RoomWall.left : RoomWall.right);
    return RoomOpening(
      _code(data['kind'], OpeningKind.values, (item) => item.code),
      wall,
      _round(horizontal ? math.min(startX, endX) : math.min(startY, endY)),
      _round(horizontal ? (endX - startX).abs() : (endY - startY).abs()),
    ).inside(roomWidth, roomDepth);
  }
}

class RoomDescription {
  const RoomDescription({
    required this.width,
    required this.depth,
    this.kind,
    this.ceiling,
    this.walls,
    this.openings = const [],
    this.furniture = const [],
    this.usualArea,
    this.receiver = const RoomBoard(),
    this.emitter = const RoomBoard(),
  });

  /// Sala nova: só se sabe o tamanho, e que se entra por baixo.
  factory RoomDescription.empty(double width, double depth, {RoomKind? kind}) =>
      RoomDescription(
        width: _round(width),
        depth: _round(depth),
        kind: kind,
        openings: [
          RoomOpening(
            OpeningKind.door,
            RoomWall.door,
            (width - OpeningKind.door.width) / 2,
            OpeningKind.door.width,
          ).inside(width, depth),
        ],
      );

  static const schema = 2;

  /// Tamanho ao longo da parede da porta.
  final double width;

  /// Tamanho da porta até à parede do fundo.
  final double depth;
  final RoomKind? kind;
  final double? ceiling;
  final WallMaterial? walls;
  final List<RoomOpening> openings;
  final List<RoomFurniture> furniture;

  /// Onde a pessoa passa mais tempo.
  final RoomArea? usualArea;
  final RoomBoard receiver;

  /// O router Wi-Fi: é o sinal dele que o recetor mede.
  final RoomBoard emitter;

  double get heightLimit => ceiling ?? maxHeight;

  RoomPoint get center => (x: _round(width / 2), y: _round(depth / 2));

  RoomPoint limit(RoomPoint point) => (
    x: _round(_limit(point.x, 0, width)),
    y: _round(_limit(point.y, 0, depth)),
  );

  /// Os campos que também se podem apagar recebem uma função.
  RoomDescription copyWith({
    RoomKind? kind,
    double? Function()? ceiling,
    WallMaterial? walls,
    List<RoomOpening>? openings,
    List<RoomFurniture>? furniture,
    RoomArea? Function()? usualArea,
    RoomBoard? receiver,
    RoomBoard? emitter,
  }) => RoomDescription(
    width: width,
    depth: depth,
    kind: kind ?? this.kind,
    ceiling: ceiling == null ? this.ceiling : ceiling(),
    walls: walls ?? this.walls,
    openings: openings ?? this.openings,
    furniture: furniture ?? this.furniture,
    usualArea: usualArea == null ? this.usualArea : usualArea(),
    receiver: receiver ?? this.receiver,
    emitter: emitter ?? this.emitter,
  );

  /// Muda o tamanho e mantém tudo dentro da sala.
  RoomDescription resized(double newWidth, double newDepth) {
    final width = _round(newWidth);
    final depth = _round(newDepth);
    RoomBoard fit(RoomBoard board) => switch (board.position) {
      final point? => board.copyWith(
        x: _round(_limit(point.x, 0, width)),
        y: _round(_limit(point.y, 0, depth)),
      ),
      null => board,
    };
    return RoomDescription(
      width: width,
      depth: depth,
      kind: kind,
      ceiling: ceiling,
      walls: walls,
      openings: [for (final item in openings) item.inside(width, depth)],
      furniture: [
        for (final item in furniture)
          item.copyWith(area: item.area.inside(width, depth)),
      ],
      usualArea: usualArea?.inside(width, depth),
      receiver: fit(receiver),
      emitter: fit(emitter),
    );
  }

  /// O que ainda falta para poder guardar, em palavras. Vazio quando está tudo.
  List<String> get missing => [
    for (final (name, board) in [
      ('recetor', receiver),
      ('router', emitter),
    ]) ...[
      if (board.position == null) 'posição do $name',
      if (board.height == null)
        'altura do $name'
      else if (board.height! > heightLimit + _margin)
        'altura do $name (é maior do que o teto)',
      if (board.surface == null) 'onde está o $name',
    ],
    for (final item in furniture)
      if (item.height > heightLimit + _margin)
        'altura de "${item.kind.label}" (é maior do que o teto)',
  ];

  /// O que torna a descrição mais útil: o nome e se já está feito.
  List<(String, bool)> get details => [
    ('recetor e router', receiver.complete && emitter.complete),
    ('zona habitual', usualArea != null),
    ('móveis grandes', furniture.isNotEmpty),
    ('altura do teto', ceiling != null),
    ('tipo de parede', walls != null),
  ];

  Map<String, dynamic> toJson() => {
    'schema': schema,
    'kind': kind?.code,
    'size': [width, depth],
    'ceiling': ceiling,
    'walls': walls?.code,
    'openings': [for (final item in openings) item.toJson(width, depth)],
    'furniture': [for (final item in furniture) item.toJson()],
    'fall_area': usualArea?.toJson(),
    'receiver': receiver.toJson(),
    'emitter': emitter.toJson(),
  };

  /// Lança [FormatException] se o formato não for o esperado.
  factory RoomDescription.fromJson(Map<String, dynamic> json) {
    if (json['schema'] != schema) {
      throw const FormatException('Versão da descrição desconhecida.');
    }
    final (width, depth) = _pair(json['size']);
    if (width < minRoomSize || depth < minRoomSize) {
      throw const FormatException('Tamanho da sala inválido.');
    }
    return RoomDescription(
      width: width,
      depth: depth,
      kind: _optionalCode(json['kind'], RoomKind.values, (item) => item.code),
      ceiling: _optionalNumber(json['ceiling']),
      walls: _optionalCode(
        json['walls'],
        WallMaterial.values,
        (item) => item.code,
      ),
      openings: [
        for (final item in _list(json['openings']))
          RoomOpening.fromJson(item, width, depth),
      ],
      furniture: [
        for (final item in _list(json['furniture']))
          RoomFurniture.fromJson(item),
      ],
      usualArea: json['fall_area'] == null
          ? null
          : RoomArea.fromJson(_map(json['fall_area'])),
      receiver: RoomBoard.fromJson(json['receiver']),
      emitter: RoomBoard.fromJson(json['emitter']),
    );
  }
}

Map<String, dynamic> _map(Object? value) => value is Map<String, dynamic>
    ? value
    : throw const FormatException('Descrição da sala com formato inválido.');

List<dynamic> _list(Object? value) => switch (value) {
  null => const [],
  final List<dynamic> list => list,
  _ => throw const FormatException('Descrição da sala com formato inválido.'),
};

double _number(Object? value) => value is num && value.isFinite
    ? value.toDouble()
    : throw const FormatException('Descrição da sala com um número inválido.');

double? _optionalNumber(Object? value) => value == null ? null : _number(value);

(double, double) _pair(Object? value) {
  final list = _list(value);
  if (list.length != 2) {
    throw const FormatException('Descrição da sala com um ponto inválido.');
  }
  return (_number(list[0]), _number(list[1]));
}

T _code<T>(Object? value, List<T> values, String Function(T) code) =>
    values.firstWhere(
      (item) => code(item) == value,
      orElse: () => throw FormatException('Opção desconhecida: $value'),
    );

T? _optionalCode<T>(Object? value, List<T> values, String Function(T) code) =>
    value == null ? null : _code<T>(value, values, code);

/// Lê um número escrito com vírgula ou ponto. Nulo se não for um número.
double? parseMetres(String text) {
  final value = double.tryParse(text.trim().replaceAll(',', '.'));
  return value != null && value.isFinite ? value : null;
}

/// Escreve metros como em português: 4,5.
String formatMetres(double value) {
  final text = _round(value).toStringAsFixed(2);
  return text.replaceFirst(RegExp(r'\.?0+$'), '').replaceAll('.', ',');
}
