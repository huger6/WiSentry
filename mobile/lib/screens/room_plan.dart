// Planta da sala vista de cima. A porta principal fica sempre em baixo.

import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../models/room_description.dart';

enum RoomItemKind { receiver, emitter, opening, furniture, usualArea }

/// Uma coisa da planta. [index] só conta para as listas.
typedef RoomItem = ({RoomItemKind kind, int index});

const RoomItem receiverItem = (kind: RoomItemKind.receiver, index: 0);
const RoomItem emitterItem = (kind: RoomItemKind.emitter, index: 0);
const RoomItem usualAreaItem = (kind: RoomItemKind.usualArea, index: 0);

RoomItem openingItem(int index) => (kind: RoomItemKind.opening, index: index);

RoomItem furnitureItem(int index) =>
    (kind: RoomItemKind.furniture, index: index);

/// Converte entre metros e pontos do ecrã.
class RoomScale {
  RoomScale(this.room, this.size) {
    scale = math.min(
      (size.width - 2 * _border) / room.width,
      (size.height - 2 * _border) / room.depth,
    );
    _left = (size.width - room.width * scale) / 2;
    _bottom = (size.height + room.depth * scale) / 2;
  }

  static const _border = 26.0;

  final RoomDescription room;
  final Size size;
  late final double scale;
  late final double _left;
  late final double _bottom;

  Offset toScreen(RoomPoint point) =>
      Offset(_left + point.x * scale, _bottom - point.y * scale);

  RoomPoint toRoom(Offset offset) =>
      (x: (offset.dx - _left) / scale, y: (_bottom - offset.dy) / scale);

  Rect rect(RoomArea area) => Rect.fromPoints(
    toScreen((x: area.left, y: area.near)),
    toScreen((x: area.left + area.width, y: area.near + area.depth)),
  );
}

/// O que está por baixo do dedo. Primeiro as placas, que são as mais pequenas.
RoomItem? itemAt(RoomScale scale, Offset touch) {
  const reach = 26.0;
  final room = scale.room;
  RoomItem? nearest;
  var best = reach;
  for (final (item, board) in [
    (receiverItem, room.receiver),
    (emitterItem, room.emitter),
  ]) {
    final point = board.position;
    if (point == null) continue;
    final distance = (scale.toScreen(point) - touch).distance;
    if (distance <= best) {
      best = distance;
      nearest = item;
    }
  }
  if (nearest != null) return nearest;
  best = reach;
  for (final (index, opening) in room.openings.indexed) {
    final (start, end) = opening.ends(room.width, room.depth);
    final line = Rect.fromPoints(scale.toScreen(start), scale.toScreen(end));
    final closest = Offset(
      touch.dx.clamp(line.left, line.right),
      touch.dy.clamp(line.top, line.bottom),
    );
    final distance = (closest - touch).distance;
    if (distance < best) {
      best = distance;
      nearest = openingItem(index);
    }
  }
  if (nearest != null) return nearest;
  final point = scale.toRoom(touch);
  for (final (index, item) in room.furniture.indexed.toList().reversed) {
    if (item.area.contains(point)) return furnitureItem(index);
  }
  return room.usualArea?.contains(point) ?? false ? usualAreaItem : null;
}

class RoomPlan extends StatefulWidget {
  const RoomPlan({
    super.key,
    required this.room,
    required this.selected,
    required this.onSelect,
    required this.onMove,
    this.placing,
  });

  final RoomDescription room;
  final RoomItem? selected;
  final ValueChanged<RoomItem?> onSelect;

  /// Só se mexe neste item, e tocar em qualquer sítio põe-no lá.
  final RoomItem? placing;

  /// Arrastou um item até este ponto, em metros. Pode ficar fora da sala.
  final void Function(RoomItem item, RoomPoint point) onMove;

  @override
  State<RoomPlan> createState() => _RoomPlanState();
}

class _RoomPlanState extends State<RoomPlan> {
  RoomItem? _dragged;

  /// Diferença entre o ponto onde se pegou e a posição do item.
  RoomPoint _grip = (x: 0, y: 0);

  RoomPoint _positionOf(RoomItem item) {
    final room = widget.room;
    switch (item.kind) {
      case RoomItemKind.receiver:
        return room.receiver.position!;
      case RoomItemKind.emitter:
        return room.emitter.position!;
      case RoomItemKind.opening:
        final (start, end) = room.openings[item.index].ends(
          room.width,
          room.depth,
        );
        return (x: (start.x + end.x) / 2, y: (start.y + end.y) / 2);
      case RoomItemKind.furniture:
        final area = room.furniture[item.index].area;
        return (x: area.left, y: area.near);
      case RoomItemKind.usualArea:
        return (x: room.usualArea!.left, y: room.usualArea!.near);
    }
  }

  void _start(RoomScale scale, Offset touch) {
    if (widget.placing case final item?) {
      _dragged = item;
      _grip = (x: 0, y: 0);
      widget.onMove(item, scale.toRoom(touch));
      return;
    }
    final item = itemAt(scale, touch);
    widget.onSelect(item);
    _dragged = item;
    if (item == null) return;
    final point = scale.toRoom(touch);
    final position = _positionOf(item);
    _grip = (x: point.x - position.x, y: point.y - position.y);
  }

  void _update(RoomScale scale, Offset touch) {
    final item = _dragged;
    if (item == null) return;
    final point = scale.toRoom(touch);
    widget.onMove(item, (x: point.x - _grip.x, y: point.y - _grip.y));
  }

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final scale = RoomScale(widget.room, constraints.biggest);
      return GestureDetector(
        behavior: HitTestBehavior.opaque,
        onPanDown: (details) => _start(scale, details.localPosition),
        onPanUpdate: (details) => _update(scale, details.localPosition),
        onPanEnd: (_) => _dragged = null,
        onPanCancel: () => _dragged = null,
        child: CustomPaint(
          size: constraints.biggest,
          painter: _RoomPainter(
            scale,
            widget.selected,
            Theme.of(context).colorScheme,
            Theme.of(context).textTheme.labelSmall ?? const TextStyle(),
          ),
        ),
      );
    },
  );
}

class _RoomPainter extends CustomPainter {
  _RoomPainter(this.scale, this.selected, this.colors, this.textStyle);

  final RoomScale scale;
  final RoomItem? selected;
  final ColorScheme colors;
  final TextStyle textStyle;

  @override
  void paint(Canvas canvas, Size size) {
    final room = scale.room;
    final outline = scale.rect(RoomArea(0, 0, room.width, room.depth));
    canvas.drawRect(outline, Paint()..color = colors.surface);

    _text(
      canvas,
      '${formatMetres(room.width)} m',
      outline.topCenter - const Offset(0, 12),
      colors.onSurfaceVariant,
      100,
    );
    _side(canvas, '${formatMetres(room.depth)} m', outline.centerLeft);

    // Um quadrado por metro, para dar a noção do tamanho.
    final grid = Paint()..color = colors.outlineVariant.withValues(alpha: 0.5);
    for (var x = 1.0; x < room.width; x++) {
      canvas.drawLine(
        scale.toScreen((x: x, y: 0)),
        scale.toScreen((x: x, y: room.depth)),
        grid,
      );
    }
    for (var y = 1.0; y < room.depth; y++) {
      canvas.drawLine(
        scale.toScreen((x: 0, y: y)),
        scale.toScreen((x: room.width, y: y)),
        grid,
      );
    }

    if (room.usualArea case final area?) {
      final rect = scale.rect(area);
      canvas.drawRect(
        rect,
        Paint()..color = colors.tertiary.withValues(alpha: 0.15),
      );
      _border(canvas, rect, usualAreaItem, colors.tertiary);
      _text(canvas, 'Zona habitual', rect.center, colors.tertiary, rect.width);
    }
    for (final (index, item) in room.furniture.indexed) {
      final rect = scale.rect(item.area);
      canvas.drawRect(rect, Paint()..color = colors.surfaceContainerHighest);
      _border(canvas, rect, furnitureItem(index), colors.outline);
      _text(
        canvas,
        item.kind.label,
        rect.center,
        colors.onSurfaceVariant,
        rect.width,
      );
    }
    canvas.drawRect(
      outline,
      Paint()
        ..color = colors.onSurface
        ..style = PaintingStyle.stroke
        ..strokeWidth = 3,
    );
    for (final (index, opening) in room.openings.indexed) {
      final (start, end) = opening.ends(room.width, room.depth);
      final chosen = selected == openingItem(index);
      canvas.drawLine(
        scale.toScreen(start),
        scale.toScreen(end),
        Paint()
          ..color = opening.kind == OpeningKind.door
              ? Colors.brown
              : Colors.lightBlue
          ..strokeWidth = chosen ? 12 : 8,
      );
      if (opening.isMainDoor) {
        _text(
          canvas,
          'Entrada',
          (scale.toScreen(start) + scale.toScreen(end)) / 2 +
              const Offset(0, 13),
          colors.onSurfaceVariant,
          80,
        );
      }
    }
    final receiver = room.receiver.position;
    final emitter = room.emitter.position;
    if (receiver != null && emitter != null) {
      _dashed(canvas, scale.toScreen(receiver), scale.toScreen(emitter));
    }
    if (emitter != null) {
      _board(canvas, emitter, emitterItem, Icons.router, colors.secondary);
    }
    if (receiver != null) {
      _board(canvas, receiver, receiverItem, Icons.sensors, colors.primary);
    }
  }

  void _border(Canvas canvas, Rect rect, RoomItem item, Color color) =>
      canvas.drawRect(
        rect,
        Paint()
          ..color = selected == item ? colors.primary : color
          ..style = PaintingStyle.stroke
          ..strokeWidth = selected == item ? 3 : 1,
      );

  void _dashed(Canvas canvas, Offset start, Offset end) {
    final length = (end - start).distance;
    if (length == 0) return;
    final step = (end - start) / length;
    final paint = Paint()
      ..color = colors.outline
      ..strokeWidth = 1.5;
    for (var at = 0.0; at < length; at += 10) {
      canvas.drawLine(
        start + step * at,
        start + step * math.min(at + 5, length),
        paint,
      );
    }
  }

  void _board(
    Canvas canvas,
    RoomPoint point,
    RoomItem item,
    IconData icon,
    Color color,
  ) {
    final center = scale.toScreen(point);
    canvas.drawCircle(center, 14, Paint()..color = color);
    if (selected == item) {
      canvas.drawCircle(
        center,
        18,
        Paint()
          ..color = color
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2,
      );
    }
    final painter = TextPainter(
      text: TextSpan(
        text: String.fromCharCode(icon.codePoint),
        style: TextStyle(
          fontFamily: icon.fontFamily,
          package: icon.fontPackage,
          fontSize: 18,
          color: colors.onPrimary,
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();
    painter.paint(canvas, center - painter.size.center(Offset.zero));
    painter.dispose();
  }

  /// Texto na vertical, encostado à parede da esquerda.
  void _side(Canvas canvas, String text, Offset wall) {
    canvas
      ..save()
      ..translate(wall.dx - 12, wall.dy)
      ..rotate(-math.pi / 2);
    _text(canvas, text, Offset.zero, colors.onSurfaceVariant, 100);
    canvas.restore();
  }

  void _text(
    Canvas canvas,
    String text,
    Offset center,
    Color color,
    double width,
  ) {
    final painter = TextPainter(
      text: TextSpan(
        text: text,
        style: textStyle.copyWith(color: color),
      ),
      textAlign: TextAlign.center,
      textDirection: TextDirection.ltr,
      maxLines: 2,
      ellipsis: '…',
    )..layout(maxWidth: math.max(width, 24));
    painter.paint(canvas, center - painter.size.center(Offset.zero));
    painter.dispose();
  }

  @override
  bool shouldRepaint(_RoomPainter old) =>
      old.scale.room != scale.room ||
      old.scale.size != scale.size ||
      old.selected != selected ||
      old.colors != colors;
}
