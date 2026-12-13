// Ecrã "Dimensões da sala": recolhe as medidas com a câmara ou à mão e mostra a planta.

import 'package:flutter/material.dart';

import '../models/room_description.dart';
import '../services/native_tools.dart';
import '../services/room_scan.dart';
import '../services/room_store.dart';
import '../widgets/common.dart';
import '../widgets/metres_field.dart';
import 'room_plan.dart';
import 'room_start.dart';

/// Abre o ecrã e diz como ficou. Devolve se a sala foi guardada.
Future<bool> openRoomPage(
  BuildContext context,
  RoomStore store, {
  String? title,
}) async {
  final saved = await Navigator.of(context).push(
    MaterialPageRoute<RoomSaved>(
      builder: (_) => RoomPage(store: store, title: title),
    ),
  );
  if (saved != null && context.mounted) {
    showMessage(
      context,
      saved == RoomSaved.everywhere
          ? 'Dimensões guardadas. Obrigado!'
          : 'Dimensões guardadas neste telemóvel.',
    );
  }
  return saved != null;
}

/// As páginas por que se passa numa sala nova. Uma sala já descrita abre logo na planta.
enum _Stage { start, size, receiver, emitter, plan }

class RoomPage extends StatefulWidget {
  const RoomPage({
    super.key,
    required this.store,
    this.title,
    this.tools = const NativeTools(),
  });

  final RoomStore store;

  /// Nome da sala, para o título.
  final String? title;
  final NativeTools tools;

  @override
  State<RoomPage> createState() => _RoomPageState();
}

class _RoomPageState extends State<RoomPage> {
  RoomDescription? _room;
  RoomItem? _selected;
  _Stage _stage = _Stage.start;
  bool _loading = true;
  bool _saving = false;
  bool _changed = false;
  bool? _cameraSupported;
  String? _loadError;
  String? _scanError;
  List<String> _warnings = const [];

  // Medidas escritas antes de haver planta.
  double? _width;
  double? _depth;
  RoomKind? _kind;
  bool _inSteps = false;

  @override
  void initState() {
    super.initState();
    _load();
    _checkCamera();
  }

  Future<void> _checkCamera() async {
    final supported = await widget.tools.measureSupported;
    if (mounted) setState(() => _cameraSupported = supported);
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _loadError = null;
    });
    try {
      final room = await widget.store.load();
      if (!mounted) return;
      setState(() {
        _room = room;
        _stage = room == null ? _Stage.start : _Stage.plan;
      });
    } on Exception catch (error) {
      // Sem saber o que está guardado, começar de novo podia apagá-lo.
      if (mounted) setState(() => _loadError = '$error');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _edit(RoomDescription room) => setState(() {
    _room = room;
    _changed = true;
  });

  void _select(RoomItem? item) {
    FocusManager.instance.primaryFocus?.unfocus();
    if (item != _selected) setState(() => _selected = item);
  }

  void _go(_Stage stage) {
    FocusManager.instance.primaryFocus?.unfocus();
    setState(() {
      _stage = stage;
      _selected = null;
    });
  }

  Future<void> _scan() async {
    setState(() => _scanError = null);
    try {
      final marks = await widget.tools.measure(roomScanSteps);
      if (marks == null || !mounted) return;
      final scan = roomFromMarks(marks);
      final old = _room;
      var room = scan.room;
      if (old != null) {
        // O que a câmara não mediu desta vez continua como estava, dentro da sala nova.
        final before = old.resized(room.width, room.depth);
        RoomBoard keep(RoomBoard measured, RoomBoard previous) =>
            measured.position == null
            ? previous
            : measured.copyWith(surface: previous.surface);
        room = room.copyWith(
          kind: old.kind,
          walls: old.walls,
          ceiling: room.ceiling == null ? () => old.ceiling : null,
          usualArea: room.usualArea == null ? () => before.usualArea : null,
          furniture: before.furniture,
          openings: [
            if (marks.containsKey('door'))
              ...room.openings
            else
              ...before.openings.where((item) => item.isMainDoor),
            ...before.openings.where((item) => !item.isMainDoor),
          ],
          receiver: keep(room.receiver, before.receiver),
          emitter: keep(room.emitter, before.emitter),
        );
        // Uma sala antiga sem a entrada fica com a que a câmara propôs.
        if (!room.openings.any((item) => item.isMainDoor)) {
          room = room.copyWith(
            openings: [...scan.room.openings, ...room.openings],
          );
        }
      }
      _edit(room);
      _warnings = scan.warnings;
      _go(_Stage.receiver);
    } on MeasureException catch (error) {
      if (!mounted) return;
      setState(() => _scanError = error.message);
      if (_stage == _Stage.plan) showMessage(context, error.message);
    }
  }

  Future<void> _scanAgain() async {
    final again = await confirm(
      context,
      title: 'Medir outra vez?',
      text:
          'O tamanho da sala, o recetor e o router são medidos de novo. Os '
          'móveis ficam.',
      yes: 'Medir',
    );
    if (again && mounted) await _scan();
  }

  Future<void> _save() async {
    final room = _room!;
    setState(() => _saving = true);
    try {
      final saved = await widget.store.save(room);
      if (!mounted) return;
      Navigator.of(context).pop(saved);
    } on Exception catch (error) {
      if (!mounted) return;
      setState(() => _saving = false);
      showMessage(context, '$error');
    }
  }

  /// O botão de voltar do telemóvel anda uma página para trás, ou sai.
  Future<void> _back() async {
    final previous = switch (_stage) {
      _Stage.size || _Stage.receiver => _Stage.start,
      _Stage.emitter => _Stage.receiver,
      _ => null,
    };
    if (previous != null) {
      _go(previous);
      return;
    }
    if (_selected != null) {
      _select(null);
      return;
    }
    final leave = await confirm(
      context,
      title: 'Sair sem guardar?',
      text: 'As alterações a esta sala perdem-se.',
      yes: 'Sair',
      no: 'Ficar',
    );
    if (leave && mounted) Navigator.of(context).pop();
  }

  // ---------------------------------------------------------------------------
  // Alterações à planta
  // ---------------------------------------------------------------------------

  void _move(RoomItem item, RoomPoint point) {
    final room = _room!;
    switch (item.kind) {
      case RoomItemKind.receiver || RoomItemKind.emitter:
        final inside = room.limit(point);
        _setBoard(item, _board(item).copyWith(x: inside.x, y: inside.y));
      case RoomItemKind.opening:
        final opening = room.openings[item.index];
        _setOpening(
          item.index,
          opening.movedTo(
            point,
            room.width,
            room.depth,
            // A entrada define onde é a parede da porta: não muda de parede.
            keepWall: opening.isMainDoor,
          ),
        );
      case RoomItemKind.furniture:
        final furniture = room.furniture[item.index];
        final area = furniture.area;
        _setFurniture(
          item.index,
          furniture.copyWith(
            area: RoomArea(point.x, point.y, area.width, area.depth),
          ),
        );
      case RoomItemKind.usualArea:
        final area = room.usualArea!;
        _setUsualArea(RoomArea(point.x, point.y, area.width, area.depth));
    }
  }

  RoomBoard _board(RoomItem item) =>
      item == receiverItem ? _room!.receiver : _room!.emitter;

  void _setBoard(RoomItem item, RoomBoard board) => _edit(
    item == receiverItem
        ? _room!.copyWith(receiver: board)
        : _room!.copyWith(emitter: board),
  );

  void _setOpening(int index, RoomOpening opening) => _edit(
    _room!.copyWith(
      openings: [
        for (final (i, item) in _room!.openings.indexed)
          i == index ? opening.inside(_room!.width, _room!.depth) : item,
      ],
    ),
  );

  void _setFurniture(int index, RoomFurniture furniture) => _edit(
    _room!.copyWith(
      furniture: [
        for (final (i, item) in _room!.furniture.indexed)
          i == index
              ? furniture.copyWith(
                  area: furniture.area.inside(_room!.width, _room!.depth),
                )
              : item,
      ],
    ),
  );

  void _setUsualArea(RoomArea area) => _edit(
    _room!.copyWith(usualArea: () => area.inside(_room!.width, _room!.depth)),
  );

  /// Retângulo no meio da sala, para o utilizador arrastar.
  RoomArea _centered(double width, double depth) {
    final center = _room!.center;
    return RoomArea(
      center.x - width / 2,
      center.y - depth / 2,
      width,
      depth,
    ).inside(_room!.width, _room!.depth);
  }

  void _addOpening(OpeningKind kind) {
    final room = _room!;
    // Numa parede que não a da entrada; depois arrasta-se.
    final opening = RoomOpening(
      kind,
      RoomWall.far,
      (room.width - kind.width) / 2,
      kind.width,
    ).inside(room.width, room.depth);
    _edit(room.copyWith(openings: [...room.openings, opening]));
    _select(openingItem(room.openings.length));
  }

  Future<void> _addFurniture() async {
    final kind = await showModalBottomSheet<FurnitureKind>(
      context: context,
      showDragHandle: true,
      builder: (context) => SafeArea(
        child: ListView(
          shrinkWrap: true,
          children: [
            for (final kind in FurnitureKind.values)
              ListTile(
                leading: Icon(_furnitureIcon(kind)),
                title: Text(kind.label),
                onTap: () => Navigator.of(context).pop(kind),
              ),
          ],
        ),
      ),
    );
    if (kind == null || !mounted) return;
    final room = _room!;
    _edit(
      room.copyWith(
        furniture: [
          ...room.furniture,
          RoomFurniture(
            kind,
            _centered(kind.width, kind.depth),
            kind.height,
            kind.material,
          ),
        ],
      ),
    );
    _select(furnitureItem(room.furniture.length));
  }

  void _addUsualArea() {
    _setUsualArea(_centered(_room!.width / 2, _room!.depth / 2));
    _select(usualAreaItem);
  }

  void _remove(RoomItem item) {
    final room = _room!;
    List<T> without<T>(List<T> items) => [
      for (final (index, value) in items.indexed)
        if (index != item.index) value,
    ];
    _edit(switch (item.kind) {
      RoomItemKind.opening => room.copyWith(openings: without(room.openings)),
      RoomItemKind.furniture => room.copyWith(
        furniture: without(room.furniture),
      ),
      _ => room.copyWith(usualArea: () => null),
    });
    _select(null);
  }

  // ---------------------------------------------------------------------------
  // Ecrã
  // ---------------------------------------------------------------------------

  @override
  Widget build(BuildContext context) => PopScope(
    canPop:
        !_changed &&
        _selected == null &&
        (_stage == _Stage.start || _stage == _Stage.plan),
    onPopInvokedWithResult: (popped, _) {
      if (!popped) _back();
    },
    child: Scaffold(
      appBar: AppBar(
        title: Text(widget.title ?? 'Dimensões da sala'),
        actions: [
          if (_stage == _Stage.plan && _cameraSupported == true)
            IconButton(
              tooltip: 'Medir outra vez com a câmara',
              onPressed: _scanAgain,
              icon: const Icon(Icons.view_in_ar),
            ),
        ],
      ),
      // Na barra do Scaffold, as mensagens não tapam o botão.
      bottomNavigationBar: _loading || _loadError != null ? null : _buildBar(),
      body: SafeArea(
        child: switch ((_loading, _loadError, _stage)) {
          (true, _, _) => const Center(child: CircularProgressIndicator()),
          (_, final error?, _) => _LoadError(message: error, onRetry: _load),
          (_, _, _Stage.start) => RoomStart(
            cameraSupported: _cameraSupported,
            error: _scanError,
            onCamera: _scan,
            onManual: () {
              _width ??= _room?.width;
              _depth ??= _room?.depth;
              _go(_Stage.size);
            },
          ),
          (_, _, _Stage.size) => _buildSize(),
          (_, _, _Stage.receiver) => _buildPlacement(receiverItem),
          (_, _, _Stage.emitter) => _buildPlacement(emitterItem),
          (_, _, _Stage.plan) => _buildPlan(_room!),
        },
      ),
    ),
  );

  Widget? _buildBar() {
    final String label;
    final String? hint;
    final VoidCallback? action;
    switch (_stage) {
      case _Stage.start:
        return null;
      case _Stage.size:
        final ready = _width != null && _depth != null;
        label = 'Continuar';
        hint = ready ? null : 'Escreva as duas medidas.';
        action = ready ? _createRoom : null;
      case _Stage.receiver || _Stage.emitter:
        final item = _stage == _Stage.receiver ? receiverItem : emitterItem;
        final next = _stage == _Stage.receiver ? _Stage.emitter : _Stage.plan;
        label = 'Continuar';
        hint = _boardHint(_board(item));
        action = _board(item).complete ? () => _go(next) : null;
      case _Stage.plan:
        final missing = _room!.missing;
        label = _saving ? 'A guardar…' : 'Guardar';
        hint = missing.isEmpty ? null : 'Falta: ${missing.join(', ')}.';
        action = missing.isEmpty && !_saving ? _save : null;
    }
    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(20, 8, 20, 12),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (hint != null)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Text(
                  hint,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  textAlign: TextAlign.center,
                ),
              ),
            FilledButton(onPressed: action, child: Text(label)),
          ],
        ),
      ),
    );
  }

  void _createRoom() {
    _warnings = const [];
    final room = _room;
    final width = _width!;
    final depth = _depth!;
    _edit(
      room == null
          ? RoomDescription.empty(width, depth, kind: _kind)
          : room.resized(width, depth).copyWith(kind: _kind),
    );
    _go(_Stage.receiver);
  }

  String? _boardHint(RoomBoard board) {
    if (board.position == null) return 'Toque no desenho, no sítio certo.';
    if (board.surface == null) return 'Escolha onde está.';
    if (board.height == null) return 'Indique a altura.';
    return null;
  }

  // --- Tamanho -------------------------------------------------------------

  Widget _buildSize() => ListView(
    padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
    children: [
      const Text(
        'Fique à porta de entrada, virado para dentro. Meça a parede da porta '
        'e a distância até à parede do fundo.',
      ),
      SizedBox(
        height: 180,
        child: IgnorePointer(
          child: RoomPlan(
            room: RoomDescription.empty(_width ?? 4, _depth ?? 4),
            selected: null,
            onSelect: (_) {},
            onMove: (_, _) {},
          ),
        ),
      ),
      const SizedBox(height: 8),
      SegmentedButton<bool>(
        segments: const [
          ButtonSegment(
            value: false,
            icon: Icon(Icons.straighten),
            label: Text('Em metros'),
          ),
          ButtonSegment(
            value: true,
            icon: Icon(Icons.directions_walk),
            label: Text('Em passos'),
          ),
        ],
        selected: {_inSteps},
        onSelectionChanged: (value) => setState(() => _inSteps = value.first),
      ),
      const SizedBox(height: 20),
      MetresField(
        label: 'Parede da entrada',
        value: _width,
        low: minRoomSize,
        high: maxRoomSize,
        start: 4,
        inSteps: _inSteps,
        helper: _inSteps && _width != null
            ? 'Cerca de ${formatMetres(_width!)} m.'
            : null,
        onChanged: (value) => setState(() => _width = value),
        onInvalid: () => setState(() => _width = null),
      ),
      MetresField(
        label: 'Da entrada à parede do fundo',
        value: _depth,
        low: minRoomSize,
        high: maxRoomSize,
        start: 4,
        inSteps: _inSteps,
        helper: _inSteps && _depth != null
            ? 'Cerca de ${formatMetres(_depth!)} m.'
            : null,
        onChanged: (value) => setState(() => _depth = value),
        onInvalid: () => setState(() => _depth = null),
      ),
      const SectionTitle('Que divisão é? (opcional)'),
      _choices(
        RoomKind.values,
        _kind,
        (item) => item.label,
        (item) => setState(() => _kind = item),
      ),
    ],
  );

  // --- Recetor e router ----------------------------------------------------

  Widget _buildPlacement(RoomItem item) => Column(
    children: [
      _planBox(
        RoomPlan(
          room: _room!,
          selected: item,
          placing: item,
          onSelect: (_) {},
          onMove: _move,
        ),
      ),
      Expanded(
        child: ListView(
          // Cada placa começa no topo da sua página.
          key: ValueKey(item),
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 24),
          children: [
            _title(_boardName(item)),
            Text(
              _board(item).position == null
                  ? 'Toque no desenho onde ele está. A porta de entrada fica '
                        'em baixo.'
                  : 'Arraste no desenho para acertar o sítio.',
            ),
            for (final warning in _warnings) ...[
              const SizedBox(height: 10),
              NoticeBox(warning, tone: Tone.warning),
            ],
            const SectionTitle('Onde está?'),
            _surfaces(item),
            const SizedBox(height: 24),
            _boardHeight(item),
          ],
        ),
      ),
    ],
  );

  Widget _surfaces(RoomItem item) => _choices(
    BoardSurface.values,
    _board(item).surface,
    (value) => value.label,
    (value) =>
        _setBoard(item, _board(item).placedOn(value, _room!.heightLimit)),
    icon: _surfaceIcon,
  );

  Widget _boardHeight(RoomItem item) => MetresField(
    label: 'Altura',
    helper: 'Do chão até à antena.',
    value: _board(item).height,
    low: 0,
    high: _room!.heightLimit,
    start: 1,
    onChanged: (value) => _setBoard(item, _board(item).copyWith(height: value)),
  );

  // --- Planta --------------------------------------------------------------

  Widget _planBox(Widget plan) {
    final screen = MediaQuery.sizeOf(context);
    // Com o teclado aberto, a planta encolhe para se ver o campo.
    final keyboard = MediaQuery.viewInsetsOf(context).bottom > 0;
    return SizedBox(
      height: screen.height * (keyboard ? 0.22 : 0.38),
      width: double.infinity,
      child: ColoredBox(
        color: Theme.of(context).colorScheme.surfaceContainerLow,
        child: plan,
      ),
    );
  }

  Widget _buildPlan(RoomDescription room) => Column(
    children: [
      _planBox(
        RoomPlan(
          room: room,
          selected: _selected,
          onSelect: _select,
          onMove: _move,
        ),
      ),
      Expanded(
        child: ListView(
          // Cada item começa no topo da sua página.
          key: ValueKey(_selected),
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 24),
          children: switch (_selected) {
            null => _buildOverview(room),
            final item => _buildItem(room, item),
          },
        ),
      ),
    ],
  );

  List<Widget> _buildOverview(RoomDescription room) => [
    _DetailBar(room.details),
    const SizedBox(height: 12),
    const Text('Arraste no desenho, ou toque numa coisa para a mudar.'),
    const SectionTitle('Acrescentar'),
    Wrap(
      spacing: 8,
      runSpacing: 4,
      children: [
        if (room.usualArea == null)
          _AddChip(
            icon: Icons.directions_walk,
            label: 'Zona habitual',
            onPressed: _addUsualArea,
          ),
        _AddChip(
          icon: Icons.weekend_outlined,
          label: 'Móvel',
          onPressed: _addFurniture,
        ),
        _AddChip(
          icon: Icons.door_front_door_outlined,
          label: 'Porta',
          onPressed: () => _addOpening(OpeningKind.door),
        ),
        _AddChip(
          icon: Icons.window_outlined,
          label: 'Janela',
          onPressed: () => _addOpening(OpeningKind.window),
        ),
      ],
    ),
    const SectionTitle('Na sala'),
    for (final item in [receiverItem, emitterItem])
      _ItemTile(
        icon: item == receiverItem ? Icons.sensors : Icons.router,
        title: _boardName(item),
        subtitle: _boardSummary(_board(item)),
        onTap: () => _board(item).position == null
            ? _go(item == receiverItem ? _Stage.receiver : _Stage.emitter)
            : _select(item),
      ),
    if (room.usualArea != null)
      _ItemTile(
        icon: Icons.directions_walk,
        title: 'Zona habitual',
        subtitle: 'Onde a pessoa passa mais tempo.',
        onTap: () => _select(usualAreaItem),
      ),
    for (final (index, opening) in room.openings.indexed)
      _ItemTile(
        icon: opening.kind == OpeningKind.door
            ? Icons.door_front_door_outlined
            : Icons.window_outlined,
        title: opening.isMainDoor ? 'Entrada' : opening.kind.label,
        subtitle: '${formatMetres(opening.width)} m de largura',
        onTap: () => _select(openingItem(index)),
      ),
    for (final (index, item) in room.furniture.indexed)
      _ItemTile(
        icon: _furnitureIcon(item.kind),
        title: item.kind.label,
        subtitle:
            '${formatMetres(item.area.width)} × '
            '${formatMetres(item.area.depth)} m, '
            '${formatMetres(item.height)} m de altura',
        onTap: () => _select(furnitureItem(index)),
      ),
    const SectionTitle('Tamanho e materiais'),
    MetresField(
      label: 'Parede da entrada',
      value: room.width,
      low: minRoomSize,
      high: maxRoomSize,
      onChanged: (value) => _edit(room.resized(value, room.depth)),
    ),
    MetresField(
      label: 'Da entrada à parede do fundo',
      value: room.depth,
      low: minRoomSize,
      high: maxRoomSize,
      onChanged: (value) => _edit(room.resized(room.width, value)),
    ),
    MetresField(
      label: 'Altura do teto (opcional)',
      value: room.ceiling,
      low: minCeiling,
      high: maxHeight,
      start: 2.5,
      onChanged: (value) => _edit(room.copyWith(ceiling: () => value)),
      onCleared: () => _edit(room.copyWith(ceiling: () => null)),
    ),
    _smallTitle('Divisão (opcional)'),
    _choices(
      RoomKind.values,
      room.kind,
      (item) => item.label,
      (value) => _edit(room.copyWith(kind: value)),
    ),
    _smallTitle('Paredes (opcional)'),
    _choices(
      WallMaterial.values,
      room.walls,
      (item) => item.label,
      (value) => _edit(room.copyWith(walls: value)),
    ),
  ];

  List<Widget> _buildItem(RoomDescription room, RoomItem item) => [
    Align(
      alignment: Alignment.centerLeft,
      child: TextButton.icon(
        onPressed: () => _select(null),
        icon: const Icon(Icons.arrow_back),
        label: const Text('Ver tudo'),
      ),
    ),
    // A chave faz com que os campos comecem de novo quando muda o item.
    KeyedSubtree(
      key: ValueKey(item),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: switch (item.kind) {
          RoomItemKind.receiver ||
          RoomItemKind.emitter => _buildBoard(room, item),
          RoomItemKind.opening => _buildOpening(room, item),
          RoomItemKind.furniture => _buildFurniture(room, item),
          RoomItemKind.usualArea => _buildUsualArea(room),
        },
      ),
    ),
  ];

  List<Widget> _buildBoard(RoomDescription room, RoomItem item) {
    final board = _board(item);
    return [
      _title(_boardName(item)),
      _surfaces(item),
      const SizedBox(height: 24),
      _boardHeight(item),
      MetresField(
        label: 'Distância à parede da esquerda',
        value: board.x,
        low: 0,
        high: room.width,
        onChanged: (value) => _setBoard(item, board.copyWith(x: value)),
      ),
      MetresField(
        label: 'Distância à parede da entrada',
        value: board.y,
        low: 0,
        high: room.depth,
        onChanged: (value) => _setBoard(item, board.copyWith(y: value)),
      ),
    ];
  }

  List<Widget> _buildOpening(RoomDescription room, RoomItem item) {
    final opening = room.openings[item.index];
    final alongDoor =
        opening.wall == RoomWall.door || opening.wall == RoomWall.far;
    final length = alongDoor ? room.width : room.depth;
    return [
      _title(opening.isMainDoor ? 'Entrada' : opening.kind.label),
      if (opening.isMainDoor)
        const Padding(
          padding: EdgeInsets.only(bottom: 16),
          child: Text('A parede da entrada fica sempre em baixo no desenho.'),
        ),
      MetresField(
        label: 'Largura',
        value: opening.width,
        low: 0.1,
        high: length,
        onChanged: (value) => _setOpening(item.index, opening.withWidth(value)),
      ),
      MetresField(
        label: alongDoor
            ? 'Distância à parede da esquerda'
            : 'Distância à parede da entrada',
        value: opening.offset,
        low: 0,
        high: length,
        onChanged: (value) =>
            _setOpening(item.index, opening.withOffset(value)),
      ),
      if (!opening.isMainDoor) _removeButton(item),
    ];
  }

  List<Widget> _buildFurniture(RoomDescription room, RoomItem item) {
    final furniture = room.furniture[item.index];
    void setArea(RoomArea area) =>
        _setFurniture(item.index, furniture.copyWith(area: area));
    return [
      _title(furniture.kind.label),
      MetresField(
        label: 'Altura',
        helper: 'Do chão até ao topo.',
        value: furniture.height,
        low: 0,
        high: room.heightLimit,
        onChanged: (value) =>
            _setFurniture(item.index, furniture.copyWith(height: value)),
      ),
      _smallTitle('Material principal'),
      _choices(
        FurnitureMaterial.values,
        furniture.material,
        (value) => value.label,
        (value) =>
            _setFurniture(item.index, furniture.copyWith(material: value)),
      ),
      const SizedBox(height: 24),
      ..._areaFields(room, furniture.area, setArea),
      OutlinedButton.icon(
        onPressed: () {
          final area = furniture.area;
          setArea(RoomArea(area.left, area.near, area.depth, area.width));
        },
        icon: const Icon(Icons.rotate_90_degrees_ccw),
        label: const Text('Rodar'),
      ),
      _removeButton(item),
    ];
  }

  List<Widget> _buildUsualArea(RoomDescription room) => [
    _title('Zona habitual'),
    const Padding(
      padding: EdgeInsets.only(bottom: 16),
      child: Text('A parte do chão onde a pessoa passa mais tempo.'),
    ),
    ..._areaFields(room, room.usualArea!, _setUsualArea),
    _removeButton(usualAreaItem),
  ];

  List<Widget> _areaFields(
    RoomDescription room,
    RoomArea area,
    ValueChanged<RoomArea> onChanged,
  ) => [
    MetresField(
      label: 'Tamanho ao longo da parede da entrada',
      value: area.width,
      low: 0.1,
      high: room.width,
      onChanged: (value) =>
          onChanged(RoomArea(area.left, area.near, value, area.depth)),
    ),
    MetresField(
      label: 'Tamanho para o fundo da sala',
      value: area.depth,
      low: 0.1,
      high: room.depth,
      onChanged: (value) =>
          onChanged(RoomArea(area.left, area.near, area.width, value)),
    ),
    MetresField(
      label: 'Distância à parede da esquerda',
      value: area.left,
      low: 0,
      high: room.width,
      onChanged: (value) =>
          onChanged(RoomArea(value, area.near, area.width, area.depth)),
    ),
    MetresField(
      label: 'Distância à parede da entrada',
      value: area.near,
      low: 0,
      high: room.depth,
      onChanged: (value) =>
          onChanged(RoomArea(area.left, value, area.width, area.depth)),
    ),
  ];

  Widget _choices<T>(
    List<T> values,
    T? selected,
    String Function(T) text,
    ValueChanged<T> onSelected, {
    IconData Function(T)? icon,
  }) => Wrap(
    spacing: 8,
    runSpacing: 4,
    children: [
      for (final item in values)
        ChoiceChip(
          avatar: icon == null ? null : Icon(icon(item), size: 18),
          showCheckmark: icon == null,
          label: Text(text(item)),
          selected: item == selected,
          onSelected: (_) => onSelected(item),
        ),
    ],
  );

  Widget _removeButton(RoomItem item) => TextButton.icon(
    onPressed: () => _remove(item),
    icon: const Icon(Icons.delete_outline),
    label: const Text('Remover'),
  );

  Widget _title(String text) => Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: Text(text, style: Theme.of(context).textTheme.titleLarge),
  );

  Widget _smallTitle(String text) => Padding(
    padding: const EdgeInsets.only(top: 12, bottom: 6),
    child: Text(text, style: Theme.of(context).textTheme.labelLarge),
  );
}

String _boardName(RoomItem item) =>
    item == receiverItem ? 'Recetor WiSentry' : 'Router Wi-Fi';

String _boardSummary(RoomBoard board) {
  if (board.position == null) return 'Toque para o pôr no desenho.';
  final height = board.height;
  final surface = board.surface;
  return [
    height == null ? 'Falta a altura' : '${formatMetres(height)} m de altura',
    surface == null ? 'falta dizer onde está' : surface.label,
  ].join(', ');
}

IconData _surfaceIcon(BoardSurface surface) => switch (surface) {
  BoardSurface.floor => Icons.vertical_align_bottom,
  BoardSurface.chair => Icons.chair_alt_outlined,
  BoardSurface.table => Icons.table_restaurant_outlined,
  BoardSurface.shelf => Icons.shelves,
  BoardSurface.cabinet => Icons.door_sliding_outlined,
  BoardSurface.tvStand => Icons.tv,
  BoardSurface.fridge => Icons.kitchen_outlined,
  BoardSurface.appliance => Icons.speaker_outlined,
  BoardSurface.windowSill => Icons.window_outlined,
  BoardSurface.wall => Icons.push_pin_outlined,
  BoardSurface.ceiling => Icons.vertical_align_top,
  BoardSurface.other => Icons.more_horiz,
};

IconData _furnitureIcon(FurnitureKind kind) => switch (kind) {
  FurnitureKind.sofa => Icons.weekend_outlined,
  FurnitureKind.table => Icons.table_restaurant_outlined,
  FurnitureKind.bed => Icons.bed_outlined,
  FurnitureKind.wardrobe => Icons.door_sliding_outlined,
  FurnitureKind.cabinet => Icons.shelves,
  FurnitureKind.fridge => Icons.kitchen_outlined,
  FurnitureKind.appliance => Icons.local_laundry_service_outlined,
  FurnitureKind.other => Icons.category_outlined,
};

/// Mostra quanto já se sabe da sala, para dar vontade de completar.
class _DetailBar extends StatelessWidget {
  const _DetailBar(this.details);

  final List<(String, bool)> details;

  @override
  Widget build(BuildContext context) {
    final todo = [
      for (final (name, done) in details)
        if (!done) name,
    ];
    final done = details.length - todo.length;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            const Expanded(
              child: Text(
                'Detalhe da sala',
                style: TextStyle(fontWeight: FontWeight.w600),
              ),
            ),
            Text('$done de ${details.length}'),
          ],
        ),
        const SizedBox(height: 6),
        ClipRRect(
          borderRadius: BorderRadius.circular(6),
          child: LinearProgressIndicator(
            value: done / details.length,
            minHeight: 10,
          ),
        ),
        if (todo.isNotEmpty) ...[
          const SizedBox(height: 6),
          Text(
            'Para ajudar ainda mais, junte: ${todo.join(', ')}.',
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ],
    );
  }
}

class _LoadError extends StatelessWidget {
  const _LoadError({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) => Center(
    child: SingleChildScrollView(
      child: EmptyState(
        icon: Icons.cloud_off,
        title: 'Não foi possível abrir a sala',
        text: message,
        action: FilledButton(
          onPressed: onRetry,
          child: const Text('Tentar de novo'),
        ),
      ),
    ),
  );
}

class _ItemTile extends StatelessWidget {
  const _ItemTile({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => ListTile(
    contentPadding: EdgeInsets.zero,
    leading: Icon(icon),
    title: Text(title),
    subtitle: Text(subtitle),
    trailing: const Icon(Icons.chevron_right),
    onTap: onTap,
  );
}

class _AddChip extends StatelessWidget {
  const _AddChip({
    required this.icon,
    required this.label,
    required this.onPressed,
  });

  final IconData icon;
  final String label;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) => ActionChip(
    avatar: Icon(icon, size: 18),
    label: Text(label),
    onPressed: onPressed,
  );
}
