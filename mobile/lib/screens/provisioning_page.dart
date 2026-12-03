import 'dart:async';
import 'dart:typed_data';

import 'package:file_selector/file_selector.dart';
import 'package:flutter/material.dart';
import 'package:flutter_blue_plus/flutter_blue_plus.dart';
import 'package:permission_handler/permission_handler.dart';

import '../services/backend_api.dart';
import '../services/provisioning_protocol.dart';
import '../services/provisioning_service.dart';
import '../services/receiver_repository.dart';
import '../services/room_store.dart';
import 'room_page.dart';

/// Endereço da API que o recetor usa. Vazio quando a app não o conhece.
const _defaultDeviceApiUrl = String.fromEnvironment('WISENTRY_DEVICE_API_URL');

class ProvisioningPage extends StatefulWidget {
  const ProvisioningPage({super.key, this.backendApi});

  /// API do cuidador, para associar o recetor à conta e instalar ficheiros. Nula na
  /// sessão de demonstração.
  final BackendApi? backendApi;

  @override
  State<ProvisioningPage> createState() => _ProvisioningPageState();
}

class _ProvisioningPageState extends State<ProvisioningPage> {
  final _service = ProvisioningService();
  final _labelCode = TextEditingController();
  final _ssid = TextEditingController();
  final _password = TextEditingController();
  final _room = TextEditingController();
  late final _apiUrl = TextEditingController(text: _defaultApiUrl);
  final _token = TextEditingController();
  BluetoothDevice? _selected;
  bool _hidePassword = true;
  String? _checkedDeviceId;

  /// Último recetor guardado no telemóvel, para não o gravar a cada atualização.
  (String, String)? _remembered;
  Future<String>? _apiStatus;

  /// Associar o recetor à conta ao guardar. Só existe com sessão iniciada.
  bool _linkAccount = false;

  /// O recetor já está na conta: a API já aceita a descrição da sala.
  bool _linked = false;

  String get _defaultApiUrl => _defaultDeviceApiUrl.isNotEmpty
      ? _defaultDeviceApiUrl
      : widget.backendApi?.deviceUrl ?? '';

  @override
  void initState() {
    super.initState();
    _service.addListener(_refresh);
  }

  @override
  void dispose() {
    _service.removeListener(_refresh);
    _service.dispose();
    for (final controller in [
      _labelCode,
      _ssid,
      _password,
      _room,
      _apiUrl,
      _token,
    ]) {
      controller.dispose();
    }
    super.dispose();
  }

  void _refresh() {
    if (!mounted) return;
    final info = _service.info;
    if (info != null && info.deviceId != _checkedDeviceId) {
      _checkedDeviceId = info.deviceId;
      _linkAccount = false;
      _linked = false;
      _ssid.text = info.wifiSsid;
      _room.text = info.roomName;
      if (info.backendUrl.isNotEmpty) _apiUrl.text = info.backendUrl;
      _apiStatus = _loadApiStatus(info.deviceId);
    }
    // Só depois de o recetor ter a configuração guardada nele.
    if (info != null && info.configured) {
      final receiver = (info.deviceId, info.roomName);
      if (receiver != _remembered) {
        _remembered = receiver;
        unawaited(
          const ReceiverRepository().remember(
            KnownReceiver(deviceId: info.deviceId, roomName: info.roomName),
          ),
        );
      }
    }
    setState(() {});
  }

  Future<String> _loadApiStatus(String deviceId) async {
    final api = widget.backendApi;
    if (api == null) return 'Sessão de demonstração: sem ligação à API.';
    try {
      final devices = await api.listDevices();
      final linked = devices.any((device) => device.deviceId == deviceId);
      if (mounted && deviceId == _checkedDeviceId) {
        setState(() {
          _linked = linked;
          _linkAccount = !linked;
        });
      }
      return linked
          ? 'Este recetor já está associado à sua conta.'
          : 'Este recetor ainda não está associado à sua conta.';
    } on Exception catch (error) {
      return 'Não foi possível consultar a API: $error';
    }
  }

  Future<void> _configure() async {
    final api = _linkAccount ? widget.backendApi : null;
    final saved = await _service.configure(
      ssid: _ssid.text,
      password: _password.text,
      roomName: _room.text,
      // O endereço só segue com um token: o recetor precisa dos dois.
      backendUrl: api == null && _token.text.trim().isEmpty ? '' : _apiUrl.text,
      deviceToken: api == null ? _token.text : '',
      claim: api?.claimDevice,
    );
    if (saved && mounted) {
      _password.clear();
      _token.clear();
      final deviceId = _checkedDeviceId;
      if (deviceId != null) {
        setState(() => _apiStatus = _loadApiStatus(deviceId));
      }
    }
  }

  /// Ficheiro escolhido na API ou no telemóvel: nome e conteúdo. Nulo se foi cancelado.
  Future<(String, Uint8List)?> _chooseFile(ServerFileKind kind) async {
    final api = widget.backendApi;
    if (api != null) {
      final choice = await showModalBottomSheet<_FileChoice>(
        context: context,
        builder: (context) =>
            _ServerFilesSheet(load: () => api.listFiles(kind)),
      );
      if (choice == null || !mounted) return null;
      if (choice.file case final file?) {
        return (file.name, await api.downloadFile(file));
      }
    }
    final file = await openFile();
    return file == null ? null : (file.name, await file.readAsBytes());
  }

  Future<void> _pickAndInstall({required bool firmware}) async {
    (String, Uint8List)? chosen;
    try {
      chosen = await _chooseFile(
        firmware ? ServerFileKind.firmware : ServerFileKind.model,
      );
    } on Exception catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text('$error')));
      }
      return;
    }
    if (chosen == null || !mounted) return;
    final (name, data) = chosen;
    if (firmware) {
      final confirmed = await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          title: const Text('Instalar firmware?'),
          content: Text(
            '$name\n\nO envio por Bluetooth demora alguns minutos. Não '
            'afaste o telemóvel. Se o novo firmware não arrancar, o recetor '
            'volta sozinho ao anterior.',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(context).pop(false),
              child: const Text('Cancelar'),
            ),
            FilledButton(
              onPressed: () => Navigator.of(context).pop(true),
              child: const Text('Instalar'),
            ),
          ],
        ),
      );
      if (confirmed != true) return;
      await _service.installFirmware(data);
    } else {
      await _service.installModel(data);
    }
  }

  @override
  Widget build(BuildContext context) => PopScope(
    // Sair a meio de um envio interrompia-o.
    canPop: _service.progress == null,
    child: Scaffold(
      appBar: AppBar(title: const Text('Configurar recetor')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (_service.busy) LinearProgressIndicator(value: _service.progress),
          const SizedBox(height: 12),
          Card(
            child: ListTile(
              leading: Icon(
                _service.failed
                    ? Icons.error_outline
                    : _service.finished
                    ? Icons.check_circle_outline
                    : Icons.info_outline,
              ),
              title: Text(_service.message),
            ),
          ),
          const SizedBox(height: 12),
          if (_service.finished)
            FilledButton(
              onPressed: () => Navigator.of(context).pop(),
              child: const Text('Fechar'),
            )
          else if (_service.connected || _service.info != null)
            ..._buildConnected(_service.info!)
          else if (_selected case final device?)
            ..._buildLabelCode(device)
          else
            ..._buildDiscovery(),
        ],
      ),
    ),
  );

  List<Widget> _buildDiscovery() => [
    const Text(
      'Um recetor novo já está pronto a configurar. Num recetor que já '
      'funciona, mantenha o botão BOOT premido 3 segundos, até o LED ficar '
      'aceso, e largue.',
    ),
    const SizedBox(height: 12),
    FilledButton.icon(
      onPressed: _service.busy ? null : _service.scanBle,
      icon: const Icon(Icons.bluetooth_searching),
      label: Text(
        _service.scanned ? 'Procurar de novo' : 'Procurar por Bluetooth',
      ),
    ),
    const SizedBox(height: 8),
    OutlinedButton.icon(
      onPressed: _service.busy ? null : _service.connectUsb,
      icon: const Icon(Icons.usb),
      label: const Text('Ligar por cabo USB'),
    ),
    if (_service.permissionsPermanentlyDenied)
      TextButton.icon(
        onPressed: openAppSettings,
        icon: const Icon(Icons.settings),
        label: const Text('Abrir as permissões da app'),
      ),
    const SizedBox(height: 12),
    for (final result in _service.devices)
      Card(
        child: ListTile(
          leading: const Icon(Icons.sensors),
          title: Text(ProvisioningService.nameOf(result)),
          subtitle: Text('Sinal: ${result.rssi} dBm'),
          trailing: const Icon(Icons.chevron_right),
          onTap: _service.busy
              ? null
              : () => setState(() => _selected = result.device),
        ),
      ),
  ];

  List<Widget> _buildLabelCode(BluetoothDevice device) => [
    _field(
      _labelCode,
      'Código da etiqueta',
      helper: '24 caracteres do recetor. Em testes, pode escrever root.',
    ),
    FilledButton.icon(
      onPressed: _service.busy
          ? null
          : () => _service.connectBle(device, _labelCode.text),
      icon: const Icon(Icons.bluetooth_connected),
      label: const Text('Ligar'),
    ),
    TextButton(
      onPressed: _service.busy ? null : () => setState(() => _selected = null),
      child: const Text('Escolher outro recetor'),
    ),
  ];

  List<Widget> _buildConnected(ProvInfo info) {
    final enabled = !_service.busy && _service.connected;
    return [
      Card(
        child: ListTile(
          leading: const Icon(Icons.verified_user_outlined),
          title: Text(info.deviceId),
          subtitle: Text(
            'Firmware ${info.firmwareVersion}\n'
            'Modelo: ${info.modelId.isEmpty ? 'nenhum' : info.modelId}'
            '${info.modelSource == ProvModelSource.builtIn ? ' (incluído)' : ''}',
          ),
        ),
      ),
      _section('Wi-Fi e sala'),
      _field(
        _ssid,
        'Nome da rede Wi-Fi',
        helper: 'Tem de ser uma rede de 5 GHz.',
      ),
      _field(
        _password,
        'Palavra-passe Wi-Fi',
        obscure: _hidePassword,
        helper: info.configured ? 'Vazio mantém a atual.' : null,
        suffix: IconButton(
          onPressed: () => setState(() => _hidePassword = !_hidePassword),
          icon: Icon(_hidePassword ? Icons.visibility : Icons.visibility_off),
          tooltip: _hidePassword ? 'Mostrar' : 'Ocultar',
        ),
      ),
      _field(_room, 'Nome da sala'),
      _section('Alertas no telemóvel'),
      FutureBuilder<String>(
        future: _apiStatus,
        builder: (context, snapshot) => Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Text(snapshot.data ?? 'A consultar a API…'),
        ),
      ),
      if (widget.backendApi != null)
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: const Text('Associar à minha conta'),
          subtitle: const Text('Recebe os alertas deste recetor.'),
          value: _linkAccount,
          onChanged: enabled
              ? (value) => setState(() => _linkAccount = value)
              : null,
        ),
      if (widget.backendApi case final api? when _linked)
        OutlinedButton.icon(
          onPressed: _service.busy
              ? null
              : () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => RoomPage(
                      store: ApiRoomStore(api, info.deviceId),
                      title: info.roomName.isEmpty ? null : info.roomName,
                    ),
                  ),
                ),
          icon: const Icon(Icons.meeting_room_outlined),
          label: const Text('Descrever a sala'),
        ),
      ExpansionTile(
        tilePadding: EdgeInsets.zero,
        title: const Text('Opções avançadas'),
        children: [
          const SizedBox(height: 8),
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
      const SizedBox(height: 12),
      FilledButton.icon(
        onPressed: enabled ? _configure : null,
        icon: const Icon(Icons.save_outlined),
        label: const Text('Guardar e testar'),
      ),
      _section('Modelo e firmware'),
      OutlinedButton.icon(
        onPressed: enabled ? () => _pickAndInstall(firmware: false) : null,
        icon: const Icon(Icons.psychology_outlined),
        label: const Text('Instalar modelo (.wsm)'),
      ),
      if (info.modelSource == ProvModelSource.uploaded)
        TextButton(
          onPressed: enabled ? _service.useDefaultModel : null,
          child: const Text('Voltar ao modelo incluído'),
        ),
      const SizedBox(height: 8),
      OutlinedButton.icon(
        onPressed: enabled ? () => _pickAndInstall(firmware: true) : null,
        icon: const Icon(Icons.system_update_alt),
        label: const Text('Instalar firmware (.bin)'),
      ),
      const SizedBox(height: 24),
      FilledButton.icon(
        onPressed: enabled ? _service.finish : null,
        icon: const Icon(Icons.check),
        label: const Text('Concluir e começar a detetar'),
      ),
      TextButton(
        onPressed: _service.busy
            ? null
            : () {
                _selected = null;
                _checkedDeviceId = null;
                _password.clear();
                _token.clear();
                _service.disconnect();
              },
        child: const Text('Desligar deste recetor'),
      ),
    ];
  }

  Widget _section(String title) => Padding(
    padding: const EdgeInsets.only(top: 24, bottom: 12),
    child: Text(title, style: Theme.of(context).textTheme.titleMedium),
  );

  Widget _field(
    TextEditingController controller,
    String label, {
    String? helper,
    bool obscure = false,
    Widget? suffix,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: TextField(
      controller: controller,
      obscureText: obscure,
      autocorrect: false,
      enableSuggestions: false,
      decoration: InputDecoration(
        labelText: label,
        helperText: helper,
        helperMaxLines: 2,
        border: const OutlineInputBorder(),
        suffixIcon: suffix,
      ),
    ),
  );
}

/// O que o utilizador escolheu na lista. Sem [file], quer um ficheiro do telemóvel.
class _FileChoice {
  const _FileChoice([this.file]);

  final ServerFile? file;
}

class _ServerFilesSheet extends StatefulWidget {
  const _ServerFilesSheet({required this.load});

  final Future<List<ServerFile>> Function() load;

  @override
  State<_ServerFilesSheet> createState() => _ServerFilesSheetState();
}

class _ServerFilesSheetState extends State<_ServerFilesSheet> {
  late final _files = widget.load();

  @override
  Widget build(BuildContext context) => SafeArea(
    child: FutureBuilder<List<ServerFile>>(
      future: _files,
      builder: (context, snapshot) => ListView(
        shrinkWrap: true,
        children: [
          if (snapshot.hasError)
            ListTile(
              leading: const Icon(Icons.cloud_off),
              title: Text('${snapshot.error}'),
            )
          else if (!snapshot.hasData)
            const LinearProgressIndicator()
          else if (snapshot.data!.isEmpty)
            const ListTile(
              leading: Icon(Icons.cloud_outlined),
              title: Text('A API ainda não tem ficheiros.'),
            )
          else
            for (final file in snapshot.data!)
              ListTile(
                leading: const Icon(Icons.cloud_download_outlined),
                title: Text(file.name),
                subtitle: Text(
                  '${(file.size / 1024).round()} KB'
                  '${file.notes.isEmpty ? '' : ' · ${file.notes}'}',
                ),
                onTap: () => Navigator.of(context).pop(_FileChoice(file)),
              ),
          const Divider(),
          ListTile(
            leading: const Icon(Icons.folder_open),
            title: const Text('Escolher um ficheiro do telemóvel'),
            onTap: () => Navigator.of(context).pop(const _FileChoice()),
          ),
        ],
      ),
    ),
  );
}
