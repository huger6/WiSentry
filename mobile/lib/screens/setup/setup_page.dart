// Configuração de um recetor, passo a passo. Cada passo é uma página; a lista de todos está
// sempre à mão, e os opcionais podem saltar-se.

import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_blue_plus/flutter_blue_plus.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../models/room_description.dart';
import '../../services/app_controller.dart';
import '../../services/backend_api.dart';
import '../../services/provisioning_protocol.dart';
import '../../services/provisioning_service.dart';
import '../../services/receiver_repository.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../room_page.dart';
import '../room_start.dart';
import 'label_code_field.dart';

/// Endereço da API que o recetor usa. Vazio quando a app não o conhece.
const _defaultDeviceApiUrl = String.fromEnvironment('WISENTRY_DEVICE_API_URL');
const _lastNetworkKey = 'wisentry_last_network';

enum SetupStep {
  find('Encontrar o recetor', Icons.bluetooth_searching),
  code('Código da etiqueta', Icons.pin_outlined),
  wifi('Rede Wi-Fi', Icons.wifi),
  name('Nome da sala', Icons.meeting_room_outlined),
  test('Testar a ligação', Icons.fact_check_outlined),
  room('Dimensões da sala', Icons.straighten, optional: true),
  model('Modelo', Icons.memory, optional: true),
  finish('Começar a detetar', Icons.flag_outlined);

  const SetupStep(this.title, this.icon, {this.optional = false});

  final String title;
  final IconData icon;
  final bool optional;
}

/// Um botão do fundo da página.
typedef _Action = (String label, VoidCallback? onPressed);

class SetupPage extends StatefulWidget {
  const SetupPage({super.key, required this.controller, this.service});

  final AppController controller;
  final ProvisioningService? service;

  @override
  State<SetupPage> createState() => _SetupPageState();
}

class _SetupPageState extends State<SetupPage> {
  late final _service = widget.service ?? ProvisioningService();
  final _scroll = ScrollController();
  final _labelCode = TextEditingController();
  final _ssid = TextEditingController();
  final _password = TextEditingController();
  final _room = TextEditingController();
  late final _apiUrl = TextEditingController(text: _defaultApiUrl);
  final _token = TextEditingController();

  SetupStep _step = SetupStep.find;
  final Set<SetupStep> _done = {};
  final Set<SetupStep> _skipped = {};
  BluetoothDevice? _selected;
  bool _hidePassword = true;
  String? _checkedDeviceId;

  /// Último recetor guardado no telemóvel, para não o gravar a cada atualização.
  (String, String)? _remembered;

  /// O recetor já tem uma configuração guardada nele.
  bool _saved = false;

  /// Associar o recetor à conta ao guardar. Só existe com sessão iniciada.
  bool _linkAccount = false;

  /// O recetor já está na conta. Nulo enquanto não se sabe.
  bool? _linked;
  String? _accountError;
  bool _roomDescribed = false;

  /// A sala do recetor, para a API sugerir um modelo. Nula enquanto não foi medida.
  RoomDescription? _roomDescription;

  /// Modelos publicados na API. Carregados ao abrir o passo do modelo.
  Future<List<ServerModel>>? _models;

  /// O modelo que a API sugere para a sala. Pedido ao abrir o passo do modelo.
  Future<ModelRecommendation?>? _recommendation;

  BackendApi? get _api => widget.controller.api;

  String get _defaultApiUrl => _defaultDeviceApiUrl.isNotEmpty
      ? _defaultDeviceApiUrl
      : _api?.deviceUrl ?? '';

  @override
  void initState() {
    super.initState();
    _service.addListener(_refresh);
    for (final field in [_ssid, _room]) {
      field.addListener(_fieldChanged);
    }
  }

  @override
  void dispose() {
    _service.removeListener(_refresh);
    _service.dispose();
    _scroll.dispose();
    for (final field in [
      _labelCode,
      _ssid,
      _password,
      _room,
      _apiUrl,
      _token,
    ]) {
      field.dispose();
    }
    super.dispose();
  }

  // ---------------------------------------------------------------------------
  // Estado
  // ---------------------------------------------------------------------------

  void _fieldChanged() => setState(() {});

  void _refresh() {
    if (!mounted) return;
    final info = _service.info;
    if (info != null && info.deviceId != _checkedDeviceId) {
      _checkedDeviceId = info.deviceId;
      _saved = info.configured;
      _linkAccount = false;
      _linked = null;
      _roomDescribed = false;
      _roomDescription = null;
      _recommendation = null;
      _done.removeAll(SetupStep.values);
      _skipped.clear();
      _ssid.text = info.wifiSsid;
      _room.text = info.roomName;
      if (info.backendUrl.isNotEmpty) _apiUrl.text = info.backendUrl;
      unawaited(_loadAccount(info.deviceId));
      unawaited(_loadRoom(info.deviceId));
      if (info.wifiSsid.isEmpty) unawaited(_suggestNetwork());
    }
    // Só depois de o recetor ter a configuração guardada nele.
    if (info != null && info.configured) {
      final receiver = (info.deviceId, info.roomName);
      if (receiver != _remembered) {
        _remembered = receiver;
        unawaited(
          widget.controller.receiverRepository.remember(
            KnownReceiver(deviceId: info.deviceId, roomName: info.roomName),
          ),
        );
      }
    }
    setState(() {});
  }

  /// Numa casa com vários recetores, a rede costuma ser a mesma.
  Future<void> _suggestNetwork() async {
    final preferences = await SharedPreferences.getInstance();
    final network = preferences.getString(_lastNetworkKey);
    if (mounted && network != null && _ssid.text.isEmpty) _ssid.text = network;
  }

  Future<void> _loadAccount(String deviceId) async {
    final api = _api;
    if (api == null) return;
    bool? linked;
    String? error;
    try {
      final devices = await api.listDevices();
      linked = devices.any((device) => device.deviceId == deviceId);
    } on Exception catch (failure) {
      error = '$failure';
    }
    if (!mounted || deviceId != _checkedDeviceId) return;
    setState(() {
      _linked = linked;
      _accountError = error;
      _linkAccount = linked == false;
    });
  }

  Future<void> _loadRoom(String deviceId) async {
    try {
      final room = await widget.controller.roomStore(deviceId).load();
      if (mounted && deviceId == _checkedDeviceId) {
        setState(() {
          _roomDescribed = room != null;
          _roomDescription = room;
          _recommendation = null; // A sugestão depende das medidas.
        });
      }
    } on Exception {
      // Sem resposta, a página das dimensões pergunta outra vez.
    }
  }

  bool _reachable(SetupStep step) => switch (step) {
    SetupStep.find => _service.info == null,
    SetupStep.code => _service.info == null && _selected != null,
    SetupStep.wifi || SetupStep.name => _service.info != null,
    _ => _service.info != null && _saved,
  };

  void _go(SetupStep step) {
    FocusManager.instance.primaryFocus?.unfocus();
    _service.clearMessage();
    setState(() => _step = step);
    if (_scroll.hasClients) _scroll.jumpTo(0);
  }

  /// Dá o passo por feito e passa ao seguinte.
  void _next({bool skipped = false}) {
    _skipped.remove(_step);
    if (skipped) {
      _skipped.add(_step);
    } else {
      _done.add(_step);
    }
    if (_step.index + 1 < SetupStep.values.length) {
      _go(SetupStep.values[_step.index + 1]);
    }
  }

  // ---------------------------------------------------------------------------
  // Ações
  // ---------------------------------------------------------------------------

  void _connected() {
    if (!mounted || !_service.connected) return;
    setState(() => _done.addAll([SetupStep.find, SetupStep.code]));
    _go(SetupStep.wifi);
  }

  Future<void> _connectUsb() async {
    await _service.connectUsb();
    _connected();
  }

  Future<void> _connectBle() async {
    await _service.connectBle(
      _selected!,
      LabelCodeFormatter.clean(_labelCode.text),
    );
    _connected();
  }

  Future<void> _configure() async {
    _done.addAll([SetupStep.wifi, SetupStep.name]);
    _go(SetupStep.test);
    final api = _linkAccount ? _api : null;
    final saved = await _service.configure(
      ssid: _ssid.text,
      password: _password.text,
      roomName: _room.text,
      // O endereço só segue com um token: o recetor precisa dos dois.
      backendUrl: api == null && _token.text.trim().isEmpty ? '' : _apiUrl.text,
      deviceToken: api == null ? _token.text : '',
      claim: api?.claimDevice,
    );
    if (!saved || !mounted) return;
    final network = _ssid.text;
    setState(() {
      _saved = true;
      _password.clear();
      _token.clear();
    });
    if (_checkedDeviceId case final deviceId?) {
      unawaited(_loadAccount(deviceId));
    }
    final preferences = await SharedPreferences.getInstance();
    await preferences.setString(_lastNetworkKey, network);
  }

  Future<void> _measureRoom() async {
    final deviceId = _checkedDeviceId;
    if (deviceId == null) return;
    final saved = await openRoomPage(
      context,
      widget.controller.roomStore(deviceId),
      title: _room.text.trim().isEmpty ? null : _room.text.trim(),
    );
    if (!saved || !mounted) return;
    widget.controller.roomSaved(deviceId);
    _roomDescribed = true;
    unawaited(_loadRoom(deviceId));
    _next();
  }

  Future<void> _install(ServerModel model) async {
    final api = _api;
    if (api == null) return;
    final install = await confirm(
      context,
      title: 'Instalar ${model.name}?',
      text:
          'Demora menos de um minuto. Não afaste o telemóvel. O modelo começa a '
          'funcionar quando concluir a configuração.',
      yes: 'Instalar',
    );
    if (!install || !mounted) return;
    try {
      await _service.installModel(await api.downloadModel(model));
    } on Exception catch (error) {
      if (mounted) showMessage(context, '$error');
    }
  }

  Future<void> _finish() async {
    await _service.finish();
    if (mounted && _service.finished) _done.add(SetupStep.finish);
  }

  Future<void> _changeReceiver() async {
    await _service.disconnect();
    if (!mounted) return;
    _selected = null;
    _checkedDeviceId = null;
    _remembered = null;
    _saved = false;
    _roomDescription = null;
    _recommendation = null;
    _done.clear();
    _skipped.clear();
    for (final field in [_labelCode, _ssid, _password, _room, _token]) {
      field.clear();
    }
    _go(SetupStep.find);
  }

  Future<void> _close() async {
    if (_service.progress != null) return; // Sair a meio interrompia o envio.
    if (_service.info != null && !_service.finished) {
      final leave = await confirm(
        context,
        title: 'Sair da configuração?',
        text: _saved
            ? 'O recetor só começa a detetar quedas quando concluir, ou passados '
                  '10 minutos.'
            : 'O recetor ainda não está configurado, por isso não deteta quedas.',
        yes: 'Sair',
        no: 'Ficar',
      );
      if (!leave) return;
    }
    if (mounted) Navigator.of(context).pop();
  }

  Future<void> _showSteps() async {
    final chosen = await showModalBottomSheet<SetupStep>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (context) => SafeArea(
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              for (final step in SetupStep.values)
                _StepTile(
                  step: step,
                  current: step == _step,
                  done: _done.contains(step),
                  skipped: _skipped.contains(step),
                  onTap: _reachable(step) && !_service.busy
                      ? () => Navigator.of(context).pop(step)
                      : null,
                ),
              if (_service.info != null)
                ListTile(
                  leading: const Icon(Icons.link_off),
                  title: const Text('Configurar outro recetor'),
                  onTap: () {
                    Navigator.of(context).pop();
                    unawaited(_changeReceiver());
                  },
                ),
            ],
          ),
        ),
      ),
    );
    if (chosen != null && mounted) _go(chosen);
  }

  // ---------------------------------------------------------------------------
  // Ecrã
  // ---------------------------------------------------------------------------

  @override
  Widget build(BuildContext context) => PopScope(
    canPop: false,
    onPopInvokedWithResult: (popped, _) {
      if (!popped) _close();
    },
    child: Scaffold(
      appBar: AppBar(
        leading: IconButton(
          tooltip: 'Sair da configuração',
          onPressed: _close,
          icon: const Icon(Icons.close),
        ),
        title: const Text('Configurar recetor'),
        actions: [
          if (!_service.finished)
            IconButton(
              tooltip: 'Ver todos os passos',
              onPressed: _showSteps,
              icon: const Icon(Icons.format_list_numbered),
            ),
        ],
      ),
      bottomNavigationBar: _buildBar(),
      body: SafeArea(
        child: Column(
          children: [
            _Progress(step: _step, done: _done, skipped: _skipped),
            Expanded(
              child: ListView(
                controller: _scroll,
                padding: const EdgeInsets.fromLTRB(20, 16, 20, 24),
                children: [
                  if (_service.lost) ...[
                    NoticeBox(
                      _saved
                          ? 'Se não ligar de novo, o recetor começa a detetar '
                                'sozinho passados 10 minutos.'
                          : 'Aproxime o telemóvel do recetor.',
                      tone: Tone.warning,
                      icon: Icons.link_off,
                      title: 'A ligação ao recetor caiu',
                      action: _service.busy ? null : 'Ligar de novo',
                      onAction: _service.reconnect,
                    ),
                    const SizedBox(height: 16),
                  ],
                  ..._buildStep(),
                  if (_step != SetupStep.test) ..._buildStatus(),
                ],
              ),
            ),
          ],
        ),
      ),
    ),
  );

  /// O que está a acontecer agora, ou o que correu mal.
  List<Widget> _buildStatus() => [
    if (_service.busy) ...[
      const SizedBox(height: 20),
      ClipRRect(
        borderRadius: BorderRadius.circular(6),
        child: LinearProgressIndicator(value: _service.progress, minHeight: 8),
      ),
      const SizedBox(height: 10),
      Text(_service.message, textAlign: TextAlign.center),
    ] else if (_service.failed) ...[
      const SizedBox(height: 20),
      NoticeBox(_service.message, tone: Tone.danger),
    ] else if (_step == SetupStep.model && _service.message.isNotEmpty) ...[
      const SizedBox(height: 20),
      NoticeBox(_service.message),
    ],
  ];

  Widget _buildBar() {
    final (primary, secondary) = _actions();
    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(20, 8, 20, 8),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (primary case (final label, final onPressed))
              FilledButton(onPressed: onPressed, child: Text(label)),
            if (secondary case (final label, final onPressed))
              TextButton(onPressed: onPressed, child: Text(label)),
          ],
        ),
      ),
    );
  }

  /// O botão principal e o outro, conforme o passo.
  (_Action?, _Action?) _actions() {
    final free = !_service.busy;
    final ready = free && _service.connected;
    switch (_step) {
      case SetupStep.find:
        return (
          (
            _service.scanned ? 'Procurar de novo' : 'Procurar por Bluetooth',
            free ? _service.scanBle : null,
          ),
          ('Usar o cabo USB', free ? _connectUsb : null),
        );
      case SetupStep.code:
        return (
          ('Ligar', free ? _connectBle : null),
          ('Escolher outro recetor', free ? () => _go(SetupStep.find) : null),
        );
      case SetupStep.wifi:
        final written = _ssid.text.trim().isNotEmpty;
        return (
          ('Continuar', free && written ? _next : null),
          _saved ? ('Manter como está', () => _next(skipped: true)) : null,
        );
      case SetupStep.name:
        final written = _room.text.trim().isNotEmpty;
        return (
          ('Guardar e testar', ready && written ? _configure : null),
          _saved && !_linkAccount
              ? ('Manter como está', () => _skipTo(SetupStep.room))
              : null,
        );
      case SetupStep.test:
        if (_service.busy) return (('A testar…', null), null);
        if (_service.failed) {
          return _saved && _service.failedCheck == SetupCheck.server
              ? (
                  ('Tentar de novo', ready ? _configure : null),
                  ('Continuar assim', () => _next(skipped: true)),
                )
              : (
                  ('Tentar de novo', ready ? _configure : null),
                  ('Corrigir a rede Wi-Fi', () => _go(SetupStep.wifi)),
                );
        }
        if (_service.passedChecks.isEmpty) {
          return (
            ('Testar agora', ready ? _configure : null),
            ('Saltar', () => _next(skipped: true)),
          );
        }
        return (('Continuar', _next), null);
      case SetupStep.room:
        return _roomDescribed
            ? (('Continuar', _next), ('Mudar as medidas', _measureRoom))
            : (
                ('Medir a sala', _measureRoom),
                ('Fazer mais tarde', () => _next(skipped: true)),
              );
      case SetupStep.model:
        return (('Continuar', free ? _next : null), null);
      case SetupStep.finish:
        if (_service.finished) {
          return (
            ('Ir para o início', () => Navigator.of(context).pop()),
            null,
          );
        }
        return (('Começar a detetar', ready ? _finish : null), null);
    }
  }

  void _skipTo(SetupStep step) {
    for (var index = _step.index; index < step.index; index++) {
      _skipped.add(SetupStep.values[index]);
    }
    _go(step);
  }

  List<Widget> _buildStep() => switch (_step) {
    SetupStep.find => _buildFind(),
    SetupStep.code => _buildCode(),
    SetupStep.wifi => _buildWifi(),
    SetupStep.name => _buildName(),
    SetupStep.test => _buildTest(),
    SetupStep.room => _buildRoom(),
    SetupStep.model => _buildModel(),
    SetupStep.finish => _buildFinish(),
  };

  Widget _header(String text, {String? title}) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Row(
        children: [
          IconBadge(_step.icon),
          const SizedBox(width: 14),
          Expanded(
            child: Text(
              title ?? _step.title,
              style: Theme.of(context).textTheme.headlineSmall,
            ),
          ),
        ],
      ),
      const SizedBox(height: 12),
      Text(text, style: Theme.of(context).textTheme.bodyLarge),
      const SizedBox(height: 16),
    ],
  );

  List<Widget> _buildFind() => [
    _header(
      'Ligue o recetor à corrente e espere até a luz piscar devagar, uma vez por '
      'segundo. Fique perto dele.',
    ),
    const Card(
      child: ExpansionTile(
        shape: Border(),
        leading: Icon(Icons.help_outline),
        title: Text('A luz não pisca devagar?'),
        childrenPadding: EdgeInsets.fromLTRB(16, 0, 16, 16),
        children: [
          Text(
            'Um recetor que já funciona tem a luz apagada. Mantenha o botão BOOT '
            'premido 3 segundos, até a luz ficar acesa, e largue.\n\n'
            'Não carregue no botão ao ligar o recetor à corrente.',
          ),
        ],
      ),
    ),
    if (_service.permissionsPermanentlyDenied) ...[
      const SizedBox(height: 16),
      const NoticeBox(
        'A app não tem permissão para usar o Bluetooth.',
        tone: Tone.warning,
        action: 'Abrir as permissões',
        onAction: openAppSettings,
      ),
    ],
    if (_service.devices.isNotEmpty) const SectionTitle('Recetores por perto'),
    for (final result in _service.devices)
      Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: ActionTile(
          icon: Icons.sensors,
          tone: Tone.ok,
          title: ProvisioningService.nameOf(result),
          subtitle: _signalText(result.rssi),
          onTap: _service.busy
              ? null
              : () {
                  _selected = result.device;
                  _done.add(SetupStep.find);
                  _go(SetupStep.code);
                },
        ),
      ),
    if (_service.scanned && _service.devices.isEmpty && !_service.busy)
      const Padding(
        padding: EdgeInsets.only(top: 16),
        child: NoticeBox(
          'Confirme que a luz pisca devagar e que está perto do recetor.',
          tone: Tone.warning,
          title: 'Nenhum recetor encontrado',
        ),
      ),
  ];

  static String _signalText(int rssi) {
    if (rssi >= -60) return 'Muito perto ($rssi dBm)';
    if (rssi >= -75) return 'Perto ($rssi dBm)';
    return 'Longe ($rssi dBm)';
  }

  List<Widget> _buildCode() => [
    _header(
      'Está na etiqueta do recetor. Serve para ninguém o poder configurar sem o '
      'ter na mão.',
    ),
    LabelCodeField(
      controller: _labelCode,
      onSubmitted: () {
        if (!_service.busy) _connectBle();
      },
    ),
  ];

  List<Widget> _buildWifi() => [
    _header('A rede a que o recetor se vai ligar. Tem de ser de 5 GHz.'),
    _field(_ssid, 'Nome da rede', icon: Icons.wifi),
    _field(
      _password,
      'Palavra-passe',
      icon: Icons.lock_outline,
      obscure: _hidePassword,
      helper: _saved ? 'Vazio mantém a atual.' : null,
      suffix: IconButton(
        onPressed: () => setState(() => _hidePassword = !_hidePassword),
        icon: Icon(_hidePassword ? Icons.visibility : Icons.visibility_off),
        tooltip: _hidePassword ? 'Mostrar' : 'Ocultar',
      ),
    ),
  ];

  static const _roomNames = [
    'Sala de estar',
    'Quarto',
    'Cozinha',
    'Casa de banho',
    'Corredor',
  ];

  List<Widget> _buildName() => [
    _header('Aparece nos alertas, para saber logo onde foi.'),
    _field(_room, 'Nome da sala', icon: Icons.meeting_room_outlined),
    Wrap(
      spacing: 8,
      runSpacing: 4,
      children: [
        for (final name in _roomNames)
          ChoiceChip(
            label: Text(name),
            selected: _room.text == name,
            onSelected: (_) => _room.text = name,
          ),
      ],
    ),
    const SectionTitle('Alertas no telemóvel'),
    if (_api == null)
      const NoticeBox(
        'Na demonstração, o recetor não fica ligado a nenhuma conta.',
      )
    else if (_linked == true && !_linkAccount)
      const NoticeBox('Este recetor já está na sua conta.', tone: Tone.ok)
    else
      Card(
        child: SwitchListTile(
          title: const Text('Associar à minha conta'),
          subtitle: const Text('Para receber os alertas deste recetor.'),
          value: _linkAccount,
          onChanged: (value) => setState(() => _linkAccount = value),
        ),
      ),
    if (_accountError case final error?) ...[
      const SizedBox(height: 10),
      NoticeBox(error, tone: Tone.warning),
    ],
    const SizedBox(height: 12),
    Card(
      child: ExpansionTile(
        shape: const Border(),
        leading: const Icon(Icons.tune),
        title: const Text('Opções avançadas'),
        childrenPadding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
        children: [
          if (_api != null && _linked == true)
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('Associar outra vez'),
              subtitle: const Text('Dá um token novo ao recetor.'),
              value: _linkAccount,
              onChanged: (value) => setState(() => _linkAccount = value),
            ),
          _field(_apiUrl, 'Endereço da API', helper: 'https://…'),
          if (!_linkAccount)
            _field(
              _token,
              'Token do recetor',
              obscure: true,
              helper: 'Vazio mantém o atual.',
            ),
        ],
      ),
    ),
  ];

  List<Widget> _buildTest() {
    final checks = {
      if (_linkAccount || _service.passedChecks.contains(SetupCheck.account))
        SetupCheck.account: 'Registar na sua conta',
      SetupCheck.send: 'Enviar para o recetor',
      SetupCheck.wifi: 'Ligar ao Wi-Fi',
      SetupCheck.server: 'Contactar o servidor',
    };
    final finished =
        !_service.busy && !_service.failed && _service.passedChecks.isNotEmpty;
    return [
      _header(
        finished
            ? 'O recetor está configurado.'
            : 'O recetor experimenta a rede. Nada é guardado se não funcionar.',
      ),
      Card(
        child: Column(
          children: [
            for (final entry in checks.entries)
              ListTile(
                leading: _checkIcon(entry.key, finished),
                title: Text(entry.value),
              ),
          ],
        ),
      ),
      if (_service.busy)
        Padding(
          padding: const EdgeInsets.only(top: 16),
          child: Text(_service.message, textAlign: TextAlign.center),
        )
      else if (_service.message.isNotEmpty && (_service.failed || finished))
        Padding(
          padding: const EdgeInsets.only(top: 16),
          child: NoticeBox(
            _service.message,
            tone: _service.failed ? Tone.danger : Tone.ok,
          ),
        ),
    ];
  }

  Widget _checkIcon(SetupCheck check, bool finished) {
    final status = StatusColors.of(context);
    if (_service.passedChecks.contains(check)) {
      return Icon(Icons.check_circle, color: status.ok);
    }
    if (_service.failedCheck == check) {
      return Icon(Icons.cancel, color: status.danger);
    }
    if (_service.busy && _service.currentCheck == check) {
      return const SizedBox(
        width: 24,
        height: 24,
        child: CircularProgressIndicator(strokeWidth: 3),
      );
    }
    return Icon(finished ? Icons.remove_circle_outline : Icons.circle_outlined);
  }

  List<Widget> _buildRoom() => [
    _header(
      _roomDescribed
          ? 'As dimensões desta sala já estão guardadas.'
          : 'Pode saltar, mas vale a pena. A app guia-o, com a câmara ou com '
                'uma fita métrica.',
    ),
    const RoomExample(height: 170),
    const SizedBox(height: 8),
    const RoomBenefits(),
  ];

  List<Widget> _buildModel() {
    final info = _service.info;
    final ready = !_service.busy && _service.connected;
    final api = _api;
    final room = _roomDescription;
    if (api != null) {
      _models ??= api.listModels();
      if (room != null) _recommendation ??= api.recommendModel(room);
    }
    return [
      _header(
        'O recetor já traz um modelo. Com as medidas da sala, a app sugere o '
        'que se portou melhor na sala de treino mais parecida.',
      ),
      ActionTile(
        icon: Icons.memory,
        tone: Tone.ok,
        title: info == null || info.modelId.isEmpty
            ? 'Sem modelo'
            : info.modelId,
        subtitle: switch (info?.modelSource) {
          ProvModelSource.builtIn => 'Em uso. Incluído no recetor.',
          ProvModelSource.uploaded => 'Em uso. Instalado pela app.',
          _ => 'O recetor não deteta quedas sem um modelo.',
        },
      ),
      if (info?.modelSource == ProvModelSource.uploaded)
        TextButton(
          onPressed: ready ? _service.useDefaultModel : null,
          child: const Text('Voltar ao modelo incluído'),
        ),
      if (api != null) ...[
        const SectionTitle('Sugerido para esta sala'),
        if (room == null)
          NoticeBox(
            'Meça a sala para a app sugerir o modelo mais adequado ao tamanho '
            'dela.',
            icon: Icons.straighten,
            action: 'Medir a sala',
            onAction: () => _go(SetupStep.room),
          )
        else
          FutureBuilder<ModelRecommendation?>(
            future: _recommendation,
            builder: (context, snapshot) => _Suggestion(
              snapshot: snapshot,
              installed: info?.modelId,
              onInstall: ready ? _install : null,
              onRetry: () =>
                  setState(() => _recommendation = api.recommendModel(room)),
            ),
          ),
      ],
      const SectionTitle('Modelos no servidor'),
      if (api == null)
        const NoticeBox('Na demonstração não há servidor, nem modelos.')
      else
        FutureBuilder<List<ServerModel>>(
          future: _models,
          builder: (context, snapshot) => _ServerModels(
            snapshot: snapshot,
            installed: info?.modelId,
            onInstall: ready ? _install : null,
            onRetry: () => setState(() => _models = api.listModels()),
          ),
        ),
      const SizedBox(height: 16),
      _technical(),
    ];
  }

  Widget _technical() {
    final info = _service.info;
    return TechnicalInfo({
      'Recetor': info?.deviceId ?? '',
      'Firmware': '${info?.projectName ?? ''} ${info?.firmwareVersion ?? ''}',
      'Modelo': info?.modelId ?? '',
      'Rede': info?.wifiSsid ?? '',
      'Sala': info?.roomId ?? '',
      'API': info?.backendUrl ?? '',
    });
  }

  List<Widget> _buildFinish() {
    if (_service.finished) {
      return [
        EmptyState(
          icon: Icons.celebration_outlined,
          title: 'Está pronto!',
          text:
              'O recetor está a reiniciar. Dentro de um minuto começa a detetar '
              'quedas em "${_room.text.trim()}".',
        ),
        if (!_roomDescribed)
          const NoticeBox(
            'Pode medir a sala mais tarde, no menu Recetores.',
            icon: Icons.straighten,
            title: 'Faltam as dimensões da sala',
          ),
      ];
    }
    return [
      _header('Confirme o que ficou feito.'),
      _SummaryTile(
        done: _saved,
        title: 'Wi-Fi e nome da sala',
        text: _room.text.trim(),
      ),
      _SummaryTile(
        done: _linked == true,
        title: 'Alertas no telemóvel',
        text: switch ((_api, _linked)) {
          (null, _) => 'Não disponível na demonstração',
          (_, true) => 'O recetor está na sua conta',
          _ => 'O recetor ainda não está na sua conta',
        },
        onTap: _linked == true || _api == null
            ? null
            : () => _go(SetupStep.name),
      ),
      _SummaryTile(
        done: _roomDescribed,
        title: 'Dimensões da sala',
        text: _roomDescribed
            ? 'Guardadas'
            : 'Ainda não. Toque para medir: ajuda a detetar melhor.',
        onTap: _roomDescribed ? null : () => _go(SetupStep.room),
      ),
      const SizedBox(height: 12),
      _technical(),
    ];
  }

  Widget _field(
    TextEditingController controller,
    String label, {
    String? helper,
    bool obscure = false,
    IconData? icon,
    Widget? suffix,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: 14),
    child: TextField(
      controller: controller,
      obscureText: obscure,
      autocorrect: false,
      enableSuggestions: false,
      decoration: InputDecoration(
        labelText: label,
        helperText: helper,
        helperMaxLines: 2,
        prefixIcon: icon == null ? null : Icon(icon),
        suffixIcon: suffix,
      ),
    ),
  );
}

/// Percentagem sem casas decimais: 0,724 → "72 %".
String _percent(double share) => '${(share * 100).round()} %';

/// Uma casa decimal, com vírgula: 3,16 → "3,2".
String _decimal(double value) => value.toStringAsFixed(1).replaceAll('.', ',');

/// O modelo que a API sugere para a sala, e porquê.
class _Suggestion extends StatelessWidget {
  const _Suggestion({
    required this.snapshot,
    required this.installed,
    required this.onInstall,
    required this.onRetry,
  });

  final AsyncSnapshot<ModelRecommendation?> snapshot;
  final String? installed;

  /// Nulo enquanto não se pode enviar nada ao recetor.
  final ValueChanged<ServerModel>? onInstall;
  final VoidCallback onRetry;

  /// "numa cozinha", "num quarto"...
  static String _inKind(String? code) {
    final kind = RoomKind.values
        .where((kind) => kind.code == code && kind != RoomKind.other)
        .firstOrNull;
    if (kind == null) return 'numa sala';
    const masculine = {RoomKind.bedroom, RoomKind.hallway, RoomKind.office};
    return '${masculine.contains(kind) ? 'num' : 'numa'} '
        '${kind.label.toLowerCase()}';
  }

  static String _results(ModelProposal proposal) {
    final (recall, alarms) = (proposal.fallRecall, proposal.falseAlarmsPerHour);
    if (recall == null || alarms == null) return 'Sem resultados de testes.';
    return 'Nos testes detetou ${_percent(recall)} das quedas, com '
        '${_decimal(alarms)} falsos alarmes por hora de atividade.';
  }

  static String _reason(ModelRecommendation recommendation) {
    final size =
        '${formatMetres(recommendation.width)} × '
        '${formatMetres(recommendation.depth)} m';
    if (recommendation.similarRoom case final room?) {
      return 'Treinámos ${_inKind(room.kind)} de ${formatMetres(room.width)} × '
          '${formatMetres(room.depth)} m, parecida com esta ($size). Este foi o '
          'modelo que melhor se portou nos testes dessa sala.';
    }
    return 'Nenhuma sala onde treinámos tem medidas parecidas com esta '
        '($size). Por isso sugere o modelo treinado em mais salas, que pode falhar '
        'mais numa sala nova.';
  }

  @override
  Widget build(BuildContext context) {
    if (snapshot.hasError) {
      return NoticeBox(
        '${snapshot.error}',
        tone: Tone.warning,
        action: 'Tentar de novo',
        onAction: onRetry,
      );
    }
    if (snapshot.connectionState != ConnectionState.done) {
      return const LinearProgressIndicator();
    }
    final recommendation = snapshot.data;
    final proposal = recommendation?.model;
    if (recommendation == null) {
      return const NoticeBox(
        'Este servidor ainda não sugere modelos. Escolha da lista, se lhe tiverem '
        'pedido.',
      );
    }
    if (proposal == null) {
      return const NoticeBox(
        'O servidor ainda não tem modelos com resultados por sala. O modelo '
        'incluído no recetor serve.',
      );
    }
    final model = proposal.model;
    final inUse = model.name == installed;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        ActionTile(
          icon: Icons.recommend_outlined,
          tone: inUse ? Tone.ok : Tone.info,
          title: model.name,
          subtitle: _results(proposal),
          trailing: inUse ? const Chip(label: Text('Em uso')) : null,
          onTap: inUse || onInstall == null ? null : () => onInstall!(model),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(4, 6, 4, 0),
          child: Text(
            _reason(recommendation),
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ),
      ],
    );
  }
}

/// Os modelos que a API oferece, com o que está em uso marcado.
class _ServerModels extends StatelessWidget {
  const _ServerModels({
    required this.snapshot,
    required this.installed,
    required this.onInstall,
    required this.onRetry,
  });

  final AsyncSnapshot<List<ServerModel>> snapshot;
  final String? installed;

  /// Nulo enquanto não se pode enviar nada ao recetor.
  final ValueChanged<ServerModel>? onInstall;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    if (snapshot.hasError) {
      return NoticeBox(
        '${snapshot.error}',
        tone: Tone.warning,
        action: 'Tentar de novo',
        onAction: onRetry,
      );
    }
    final models = snapshot.data;
    if (models == null) return const LinearProgressIndicator();
    if (models.isEmpty) {
      return const NoticeBox('O servidor ainda não tem modelos publicados.');
    }
    final localizations = MaterialLocalizations.of(context);
    return Column(
      children: [
        for (final model in models)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: ActionTile(
              icon: Icons.download,
              tone: model.name == installed ? Tone.ok : Tone.info,
              title: model.name,
              subtitle: [
                if (model.notes.isNotEmpty) model.notes,
                if (model.rooms.isNotEmpty)
                  'Treinado em ${model.rooms.length} '
                      '${model.rooms.length == 1 ? 'sala' : 'salas'}',
                if (model.current) 'Com os dados mais recentes',
                if (model.createdAt case final date?)
                  'Publicado a ${localizations.formatMediumDate(date.toLocal())}',
              ].join(' · '),
              trailing: model.name == installed
                  ? const Chip(label: Text('Em uso'))
                  : null,
              onTap: model.name == installed || onInstall == null
                  ? null
                  : () => onInstall!(model),
            ),
          ),
      ],
    );
  }
}

/// Barra com um troço por passo.
class _Progress extends StatelessWidget {
  const _Progress({
    required this.step,
    required this.done,
    required this.skipped,
  });

  final SetupStep step;
  final Set<SetupStep> done;
  final Set<SetupStep> skipped;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 4, 20, 0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          ExcludeSemantics(
            child: Row(
              children: [
                for (final item in SetupStep.values)
                  Expanded(
                    child: Container(
                      height: 6,
                      margin: const EdgeInsets.symmetric(horizontal: 2),
                      decoration: BoxDecoration(
                        borderRadius: BorderRadius.circular(3),
                        color: item == step || done.contains(item)
                            ? colors.primary
                            : skipped.contains(item)
                            ? colors.outline
                            : colors.surfaceContainerHighest,
                      ),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 8),
          Text(
            'Passo ${step.index + 1} de ${SetupStep.values.length}'
            '${step.optional ? ' · opcional' : ''}',
            style: Theme.of(
              context,
            ).textTheme.labelLarge?.copyWith(color: colors.onSurfaceVariant),
          ),
        ],
      ),
    );
  }
}

class _StepTile extends StatelessWidget {
  const _StepTile({
    required this.step,
    required this.current,
    required this.done,
    required this.skipped,
    required this.onTap,
  });

  final SetupStep step;
  final bool current;
  final bool done;
  final bool skipped;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) => ListTile(
    enabled: onTap != null || current,
    selected: current,
    leading: Icon(
      done
          ? Icons.check_circle
          : skipped
          ? Icons.remove_circle_outline
          : step.icon,
      color: done ? StatusColors.of(context).ok : null,
    ),
    title: Text('${step.index + 1}. ${step.title}'),
    subtitle: skipped
        ? const Text('Saltado')
        : step.optional
        ? const Text('Opcional')
        : null,
    onTap: onTap,
  );
}

class _SummaryTile extends StatelessWidget {
  const _SummaryTile({
    required this.done,
    required this.title,
    required this.text,
    this.onTap,
  });

  final bool done;
  final String title;
  final String text;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 10),
    child: ActionTile(
      icon: done ? Icons.check : Icons.priority_high,
      tone: done ? Tone.ok : Tone.warning,
      title: title,
      subtitle: text,
      onTap: onTap,
    ),
  );
}
