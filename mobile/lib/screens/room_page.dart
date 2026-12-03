// Ecrã "Descrever a sala": tamanho, planta, posição e altura das placas.

import 'package:flutter/material.dart';

import '../models/room_description.dart';
import '../services/room_store.dart';
import 'room_plan.dart';

class RoomPage extends StatefulWidget {
  const RoomPage({super.key, required this.store, this.title});

  final RoomStore store;

  /// Nome da sala, para o título.
  final String? title;

  @override
  State<RoomPage> createState() => _RoomPageState();
}

class _RoomPageState extends State<RoomPage> {
  RoomDescription? _room;
  RoomItem? _selected;
  bool _loading = true;
  bool _saving = false;
  bool _changed = false;
  String? _loadError;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _loadError = null;
    });
    try {
      final room = await widget.store.load();
      if (mounted) setState(() => _room = room);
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

  Future<void> _save() async {
    final room = _room!;
    setState(() => _saving = true);
    String message;
    try {
      await widget.store.save(room);
      // O que mudou durante o envio ainda não está guardado.
      if (identical(_room, room)) _changed = false;
      message = 'Sala guardada.';
    } on Exception catch (error) {
      message = '$error';
    }
    if (!mounted) return;
    setState(() => _saving = false);
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(message)));
  }

  Future<void> _confirmLeave() async {
    final leave = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Sair sem guardar?'),
        content: const Text('As alterações a esta sala perdem-se.'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Ficar'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Sair'),
          ),
        ],
      ),
    );
    if (leave == true && mounted) Navigator.of(context).pop();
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

  void _placeBoard(RoomItem item) {
    final center = _room!.center;
    _setBoard(item, _board(item).copyWith(x: center.x, y: center.y));
    _select(item);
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
      builder: (context) => SafeArea(
        child: ListView(
          shrinkWrap: true,
          children: [
            for (final kind in FurnitureKind.values)
              ListTile(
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
    canPop: !_changed,
    onPopInvokedWithResult: (popped, _) {
      if (!popped) _confirmLeave();
    },
    child: Scaffold(
      appBar: AppBar(title: Text(widget.title ?? 'Descrever a sala')),
      // Na barra do Scaffold, a mensagem de guardado não tapa o botão.
      bottomNavigationBar: switch ((_loading, _room)) {
        (false, final room?) => SafeArea(
          child: _SaveBar(
            missing: room.missing,
            saving: _saving,
            onSave: _save,
          ),
        ),
        _ => null,
      },
      body: SafeArea(
        child: switch ((_loading, _loadError, _room)) {
          (true, _, _) => const Center(child: CircularProgressIndicator()),
          (_, final error?, _) => _LoadError(message: error, onRetry: _load),
          (_, _, null) => _SizeForm(onDone: _edit),
          (_, _, final room?) => _buildEditor(room),
        },
      ),
    ),
  );

  Widget _buildEditor(RoomDescription room) {
    final screen = MediaQuery.sizeOf(context);
    // Com o teclado aberto, a planta encolhe para se ver o campo.
    final keyboard = MediaQuery.viewInsetsOf(context).bottom > 0;
    return Column(
      children: [
        SizedBox(
          height: screen.height * (keyboard ? 0.22 : 0.42),
          child: ColoredBox(
            color: Theme.of(context).colorScheme.surfaceContainerLow,
            child: RoomPlan(
              room: room,
              selected: _selected,
              onSelect: _select,
              onMove: _move,
            ),
          ),
        ),
        Expanded(
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: switch (_selected) {
              null => _buildOverview(room),
              final item => _buildItem(room, item),
            },
          ),
        ),
      ],
    );
  }

  List<Widget> _buildOverview(RoomDescription room) => [
    const Text(
      'Arraste no desenho para mudar de sítio. Toque para escrever as medidas.',
    ),
    _section('Placas'),
    for (final item in [receiverItem, emitterItem])
      _ItemTile(
        icon: item == receiverItem ? Icons.sensors : Icons.router,
        title: _boardName(item),
        subtitle: _boardSummary(_board(item)),
        onTap: () =>
            _board(item).position == null ? _placeBoard(item) : _select(item),
      ),
    _section('Na sala'),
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
        icon: Icons.weekend_outlined,
        title: item.kind.label,
        subtitle:
            '${formatMetres(item.area.width)} × '
            '${formatMetres(item.area.depth)} m, '
            '${formatMetres(item.height)} m de altura',
        onTap: () => _select(furnitureItem(index)),
      ),
    const SizedBox(height: 8),
    Wrap(
      spacing: 8,
      runSpacing: 4,
      children: [
        if (room.usualArea == null)
          _AddChip(label: 'Zona habitual', onPressed: _addUsualArea),
        _AddChip(label: 'Móvel', onPressed: _addFurniture),
        _AddChip(
          label: 'Porta',
          onPressed: () => _addOpening(OpeningKind.door),
        ),
        _AddChip(
          label: 'Janela',
          onPressed: () => _addOpening(OpeningKind.window),
        ),
      ],
    ),
    _section('Tamanho e materiais'),
    _NumberField(
      label: 'Parede da entrada',
      value: room.width,
      low: minRoomSize,
      high: maxRoomSize,
      onChanged: (value) => _edit(room.resized(value, room.depth)),
    ),
    _NumberField(
      label: 'Da entrada à parede do fundo',
      value: room.depth,
      low: minRoomSize,
      high: maxRoomSize,
      onChanged: (value) => _edit(room.resized(room.width, value)),
    ),
    _NumberField(
      label: 'Altura do teto (opcional)',
      value: room.ceiling,
      low: minCeiling,
      high: maxHeight,
      onChanged: (value) => _edit(room.copyWith(ceiling: () => value)),
      onCleared: () => _edit(room.copyWith(ceiling: () => null)),
    ),
    _ChoiceField(
      label: 'Tipo de divisão (opcional)',
      value: room.kind,
      values: RoomKind.values,
      text: (item) => item.label,
      onChanged: (value) => _edit(room.copyWith(kind: value)),
    ),
    _ChoiceField(
      label: 'Paredes (opcional)',
      value: room.walls,
      values: WallMaterial.values,
      text: (item) => item.label,
      onChanged: (value) => _edit(room.copyWith(walls: value)),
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
      _NumberField(
        label: 'Altura',
        helper: 'Do chão até à antena. Em cima de uma mesa são cerca de 0,75.',
        value: board.height,
        low: 0,
        high: room.heightLimit,
        onChanged: (value) => _setBoard(item, board.copyWith(height: value)),
      ),
      _ChoiceField(
        label: 'Onde está',
        value: board.surface,
        values: BoardSurface.values,
        text: (value) => value.label,
        onChanged: (value) => _setBoard(item, board.copyWith(surface: value)),
      ),
      _NumberField(
        label: 'Distância à parede da esquerda',
        value: board.x,
        low: 0,
        high: room.width,
        onChanged: (value) => _setBoard(item, board.copyWith(x: value)),
      ),
      _NumberField(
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
          padding: EdgeInsets.only(bottom: 12),
          child: Text('A parede da entrada fica sempre em baixo no desenho.'),
        ),
      _NumberField(
        label: 'Largura',
        value: opening.width,
        low: 0.1,
        high: length,
        onChanged: (value) => _setOpening(item.index, opening.withWidth(value)),
      ),
      _NumberField(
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
      _NumberField(
        label: 'Altura',
        helper: 'Do chão até ao topo.',
        value: furniture.height,
        low: 0,
        high: room.heightLimit,
        onChanged: (value) =>
            _setFurniture(item.index, furniture.copyWith(height: value)),
      ),
      _ChoiceField(
        label: 'Material principal',
        value: furniture.material,
        values: FurnitureMaterial.values,
        text: (value) => value.label,
        onChanged: (value) =>
            _setFurniture(item.index, furniture.copyWith(material: value)),
      ),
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
      padding: EdgeInsets.only(bottom: 12),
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
    _NumberField(
      label: 'Tamanho ao longo da parede da entrada',
      value: area.width,
      low: 0.1,
      high: room.width,
      onChanged: (value) =>
          onChanged(RoomArea(area.left, area.near, value, area.depth)),
    ),
    _NumberField(
      label: 'Tamanho para o fundo da sala',
      value: area.depth,
      low: 0.1,
      high: room.depth,
      onChanged: (value) =>
          onChanged(RoomArea(area.left, area.near, area.width, value)),
    ),
    _NumberField(
      label: 'Distância à parede da esquerda',
      value: area.left,
      low: 0,
      high: room.width,
      onChanged: (value) =>
          onChanged(RoomArea(value, area.near, area.width, area.depth)),
    ),
    _NumberField(
      label: 'Distância à parede da entrada',
      value: area.near,
      low: 0,
      high: room.depth,
      onChanged: (value) =>
          onChanged(RoomArea(area.left, value, area.width, area.depth)),
    ),
  ];

  Widget _removeButton(RoomItem item) => TextButton.icon(
    onPressed: () => _remove(item),
    icon: const Icon(Icons.delete_outline),
    label: const Text('Remover'),
  );

  Widget _section(String text) => Padding(
    padding: const EdgeInsets.only(top: 20, bottom: 8),
    child: Text(text, style: Theme.of(context).textTheme.titleMedium),
  );

  Widget _title(String text) => Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: Text(text, style: Theme.of(context).textTheme.titleLarge),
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

class _LoadError extends StatelessWidget {
  const _LoadError({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) => Center(
    child: Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.cloud_off, size: 48),
          const SizedBox(height: 12),
          Text(message, textAlign: TextAlign.center),
          const SizedBox(height: 12),
          FilledButton(onPressed: onRetry, child: const Text('Tentar de novo')),
        ],
      ),
    ),
  );
}

/// Primeiro passo: sem o tamanho não há planta.
class _SizeForm extends StatefulWidget {
  const _SizeForm({required this.onDone});

  final ValueChanged<RoomDescription> onDone;

  @override
  State<_SizeForm> createState() => _SizeFormState();
}

class _SizeFormState extends State<_SizeForm> {
  double? _width;
  double? _depth;
  RoomKind? _kind;

  @override
  Widget build(BuildContext context) {
    final width = _width;
    final depth = _depth;
    return ListView(
      padding: const EdgeInsets.all(24),
      children: [
        const Icon(Icons.straighten, size: 48),
        const SizedBox(height: 12),
        const Text(
          'Vá até à porta por onde costuma entrar e olhe para dentro da sala. '
          'Meça a parede dessa porta e a distância até à parede do fundo. '
          'Um erro de 10 centímetros não faz mal.',
        ),
        const SizedBox(height: 24),
        _NumberField(
          label: 'Parede da entrada',
          value: width,
          low: minRoomSize,
          high: maxRoomSize,
          onChanged: (value) => setState(() => _width = value),
          onInvalid: () => setState(() => _width = null),
        ),
        _NumberField(
          label: 'Da entrada à parede do fundo',
          value: depth,
          low: minRoomSize,
          high: maxRoomSize,
          onChanged: (value) => setState(() => _depth = value),
          onInvalid: () => setState(() => _depth = null),
        ),
        _ChoiceField(
          label: 'Tipo de divisão (opcional)',
          value: _kind,
          values: RoomKind.values,
          text: (item) => item.label,
          onChanged: (value) => setState(() => _kind = value),
        ),
        const SizedBox(height: 12),
        FilledButton(
          onPressed: width == null || depth == null
              ? null
              : () => widget.onDone(
                  RoomDescription.empty(width, depth, kind: _kind),
                ),
          child: const Text('Continuar'),
        ),
      ],
    );
  }
}

class _SaveBar extends StatelessWidget {
  const _SaveBar({
    required this.missing,
    required this.saving,
    required this.onSave,
  });

  final List<String> missing;
  final bool saving;
  final VoidCallback onSave;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
    child: Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (missing.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              'Falta: ${missing.join(', ')}.',
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
            ),
          ),
        FilledButton.icon(
          onPressed: missing.isNotEmpty || saving ? null : onSave,
          icon: const Icon(Icons.save_outlined),
          label: Text(saving ? 'A guardar…' : 'Guardar'),
        ),
      ],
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
  const _AddChip({required this.label, required this.onPressed});

  final String label;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) => ActionChip(
    avatar: const Icon(Icons.add, size: 18),
    label: Text(label),
    onPressed: onPressed,
  );
}

/// Campo de metros. Só avisa quando o número é válido; até lá mostra o que está mal.
class _NumberField extends StatefulWidget {
  const _NumberField({
    required this.label,
    required this.value,
    required this.low,
    required this.high,
    required this.onChanged,
    this.onInvalid,
    this.onCleared,
    this.helper,
  });

  final String label;
  final String? helper;
  final double? value;
  final double low;
  final double high;
  final ValueChanged<double> onChanged;
  final VoidCallback? onInvalid;

  /// Num campo opcional, apagar o texto apaga o valor.
  final VoidCallback? onCleared;

  @override
  State<_NumberField> createState() => _NumberFieldState();
}

class _NumberFieldState extends State<_NumberField> {
  late final _controller = TextEditingController(text: _text(widget.value));
  final _focus = FocusNode();
  String? _error;

  static String _text(double? value) =>
      value == null ? '' : formatMetres(value);

  @override
  void initState() {
    super.initState();
    _focus.addListener(_focusChanged);
  }

  /// Ao sair do campo, volta a mostrar o valor que ficou guardado.
  void _focusChanged() {
    if (_focus.hasFocus || widget.onInvalid != null) return;
    setState(() {
      _error = null;
      _controller.text = _text(widget.value);
    });
  }

  @override
  void didUpdateWidget(_NumberField old) {
    super.didUpdateWidget(old);
    // Arrastar no desenho também muda o valor.
    if (!_focus.hasFocus && old.value != widget.value) {
      _controller.text = _text(widget.value);
    }
  }

  @override
  void dispose() {
    _focus.dispose();
    _controller.dispose();
    super.dispose();
  }

  void _changed(String text) {
    if (widget.onCleared case final clear? when text.trim().isEmpty) {
      setState(() => _error = null);
      clear();
      return;
    }
    final value = parseMetres(text);
    final valid = value != null && value >= widget.low && value <= widget.high;
    setState(
      () => _error = valid
          ? null
          : 'Um número entre ${formatMetres(widget.low)} e '
                '${formatMetres(widget.high)}.',
    );
    valid ? widget.onChanged(value) : widget.onInvalid?.call();
  }

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: TextField(
      controller: _controller,
      focusNode: _focus,
      keyboardType: const TextInputType.numberWithOptions(decimal: true),
      onChanged: _changed,
      decoration: InputDecoration(
        labelText: widget.label,
        helperText: widget.helper,
        helperMaxLines: 2,
        errorText: _error,
        suffixText: 'm',
        border: const OutlineInputBorder(),
      ),
    ),
  );
}

class _ChoiceField<T> extends StatelessWidget {
  const _ChoiceField({
    required this.label,
    required this.value,
    required this.values,
    required this.text,
    required this.onChanged,
  });

  final String label;
  final T? value;
  final List<T> values;
  final String Function(T) text;
  final ValueChanged<T> onChanged;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: DropdownButtonFormField<T>(
      initialValue: value,
      isExpanded: true,
      items: [
        for (final item in values)
          DropdownMenuItem(value: item, child: Text(text(item))),
      ],
      onChanged: (item) {
        if (item != null) onChanged(item);
      },
      decoration: InputDecoration(
        labelText: label,
        border: const OutlineInputBorder(),
      ),
    ),
  );
}
