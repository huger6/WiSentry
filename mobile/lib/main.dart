import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart' show kDebugMode;
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_messaging/firebase_messaging.dart';

import 'models/alert.dart';
import 'screens/known_receivers_card.dart';
import 'screens/provisioning_page.dart';
import 'screens/room_page.dart';
import 'services/alert_repository.dart';
import 'services/backend_api.dart';
import 'services/caregiver_auth_gate.dart';
import 'services/notification_service.dart';
import 'services/receiver_repository.dart';
import 'services/room_store.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const WiSentryApp());
}

class WiSentryApp extends StatelessWidget {
  const WiSentryApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'WiSentry',
    debugShowCheckedModeBanner: false,
    locale: const Locale('pt', 'PT'),
    supportedLocales: const [Locale('pt', 'PT')],
    localizationsDelegates: const [
      GlobalMaterialLocalizations.delegate,
      GlobalWidgetsLocalizations.delegate,
      GlobalCupertinoLocalizations.delegate,
    ],
    theme: ThemeData(
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xff176b87)),
      useMaterial3: true,
    ),
    home: CaregiverAuthGate(
      dummyPageBuilder: (signOut) => AlertListPage(onDummySignOut: signOut),
      authenticatedPageBuilder: (auth) => AlertListPage(auth: auth),
    ),
  );
}

class AlertListPage extends StatefulWidget {
  const AlertListPage({super.key, this.auth, this.onDummySignOut});

  final FirebaseAuth? auth;
  final Future<void> Function()? onDummySignOut;

  @override
  State<AlertListPage> createState() => _AlertListPageState();
}

class _AlertListPageState extends State<AlertListPage> {
  final _repository = AlertRepository();
  final _receiverRepository = const ReceiverRepository();
  late final NotificationService _notifications;
  late final BackendApi? _backendApi;
  late final AppLifecycleListener _lifecycle;
  List<Alert> _alerts = [];
  List<CaregiverDevice> _devices = [];
  List<KnownReceiver> _receivers = [];
  String? _caregiverEmail;
  String? _backendError;
  String? _registeredFcmTokenId;
  bool _loading = true;
  bool _backendLoading = true;

  /// Nulo enquanto ainda não se sabe.
  bool? _firebaseReady;

  @override
  void initState() {
    super.initState();
    _notifications = NotificationService(
      onAlert: _receiveAlert,
      onAlertOpened: _openDetails,
      onSeverityUpdate: _updateSeverity,
      onDeviceOfflineOpened: () => unawaited(_refreshBackend()),
    );
    final auth = widget.auth;
    _backendApi = auth == null
        ? null
        : BackendApi(
            idTokenProvider: () async {
              return auth.currentUser?.getIdToken();
            },
          );
    // Mostra os alertas recebidos enquanto a app esteve em segundo plano.
    _lifecycle = AppLifecycleListener(
      onResume: () => unawaited(_reloadAlerts()),
    );
    _load();
  }

  Future<void> _reloadAlerts() async {
    final alerts = await _repository.load();
    if (mounted) setState(() => _alerts = alerts);
  }

  Future<void> _reloadReceivers() async {
    final receivers = await _receiverRepository.load();
    if (mounted) setState(() => _receivers = receivers);
  }

  Future<void> _forgetReceiver(String deviceId) async {
    await _receiverRepository.forget(deviceId);
    await _reloadReceivers();
  }

  Future<void> _load() async {
    // Mostra já o que está no telemóvel: o Firebase e a API podem demorar ou falhar.
    await _reloadReceivers();
    await _reloadAlerts();
    if (!mounted) return;
    setState(() => _loading = false);
    await _notifications.initialize(onTokenUpdated: _registerFcmToken);
    // Carregar depois inclui o alerta que eventualmente tenha aberto a app.
    await _reloadAlerts();
    if (!mounted) return;
    setState(() => _firebaseReady = _notifications.firebaseReady);
    await _refreshBackend();
  }

  Future<void> _refreshBackend() async {
    final api = _backendApi;
    if (api == null) return;
    setState(() {
      _backendLoading = true;
      _backendError = null;
    });
    try {
      final email = await api.getCaregiverEmail();
      final devices = await api.listDevices();
      if (!mounted) return;
      setState(() {
        _caregiverEmail = email;
        _devices = devices;
      });
      final token = _notifications.fcmToken;
      if (token != null) await _registerFcmToken(token);
    } on BackendApiException catch (error) {
      if (mounted) setState(() => _backendError = error.message);
    } on FirebaseAuthException catch (error) {
      if (mounted) {
        setState(
          () => _backendError =
              error.message ?? 'Não foi possível obter o token Firebase.',
        );
      }
    } finally {
      if (mounted) setState(() => _backendLoading = false);
    }
  }

  Future<void> _registerFcmToken(String token) async {
    final api = _backendApi;
    if (api == null) return;
    try {
      final previousTokenId = _registeredFcmTokenId;
      final tokenId = await api.registerFcmToken(token);
      _registeredFcmTokenId = tokenId;
      if (previousTokenId != null && previousTokenId != tokenId) {
        await api.deleteFcmToken(previousTokenId);
      }
      if (mounted) setState(() => _backendError = null);
    } on BackendApiException catch (error) {
      if (mounted) setState(() => _backendError = error.message);
    } on FirebaseAuthException catch (error) {
      if (mounted) {
        setState(
          () => _backendError =
              error.message ?? 'Não foi possível obter o token Firebase.',
        );
      }
    }
  }

  Future<void> _signOut() async {
    final api = _backendApi;
    final tokenId = _registeredFcmTokenId;
    if (api != null && tokenId != null) {
      try {
        await api.deleteFcmToken(tokenId);
        _registeredFcmTokenId = null;
      } on BackendApiException catch (error) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(
                'Não foi possível remover o token FCM do backend: '
                '${error.message}',
              ),
            ),
          );
        }
      }
    }
    await widget.auth?.signOut();
    await widget.onDummySignOut?.call();
  }

  @override
  void dispose() {
    _lifecycle.dispose();
    unawaited(_notifications.dispose());
    _backendApi?.close();
    super.dispose();
  }

  // As alterações partem sempre da lista guardada, que pode ser mais recente que _alerts.
  Future<List<Alert>> _changeAlerts(
    List<Alert> Function(List<Alert> alerts) change,
  ) async {
    final updated = await _repository.update(change);
    if (mounted) setState(() => _alerts = updated);
    return updated;
  }

  Future<void> _receiveAlert(Alert alert) async {
    await _changeAlerts((stored) => _repository.merge(stored, alert));
  }

  Future<void> _acknowledge(Alert alert) async {
    await _changeAlerts(
      (stored) => _repository.acknowledge(stored, alert.eventId),
    );
  }

  Future<Alert?> _updateSeverity(String eventId, String severity) async {
    final updated = await _changeAlerts(
      (stored) => _repository.updateSeverity(stored, eventId, severity),
    );
    for (final alert in updated) {
      if (alert.eventId == eventId) return alert;
    }
    return null;
  }

  Future<void> _simulate() async {
    final now = DateTime.now().toUtc();
    await _receiveAlert(
      Alert(
        eventId: 'demo-${now.microsecondsSinceEpoch}',
        roomId: 'sala-demo',
        roomName: 'Sala de demonstração',
        occurredAt: now,
        isDemo: true,
      ),
    );
  }

  Future<void> _addDevice() async {
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => ProvisioningPage(backendApi: _backendApi),
      ),
    );
    await _reloadReceivers();
    // O recetor pode ter acabado de contactar a API.
    if (mounted) await _refreshBackend();
  }

  Future<void> _describeRoom(RoomStore store, String? title) =>
      Navigator.of(context).push(
        MaterialPageRoute<void>(
          builder: (_) => RoomPage(store: store, title: title),
        ),
      );

  Future<void> _renameRoom(CaregiverDevice device) async {
    final api = _backendApi;
    if (api == null) return;
    final name = await showDialog<String>(
      context: context,
      builder: (context) => _RenameRoomDialog(name: device.roomName),
    );
    if (name == null || name == device.roomName || !mounted) return;
    try {
      await api.renameRoom(device.deviceId, name);
      if (_receivers.any((item) => item.deviceId == device.deviceId)) {
        await _receiverRepository.remember(
          KnownReceiver(deviceId: device.deviceId, roomName: name),
        );
        await _reloadReceivers();
      }
    } on BackendApiException catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(error.message)));
      }
    }
    if (mounted) await _refreshBackend();
  }

  Future<void> _unlinkDevice(CaregiverDevice device) async {
    final api = _backendApi;
    if (api == null) return;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Remover da sua conta?'),
        content: Text(
          'Deixa de receber os alertas de "${device.roomName}" neste telemóvel. '
          'O recetor continua a detetar quedas e os outros cuidadores continuam '
          'a ser avisados.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Remover'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    try {
      await api.unlinkDevice(device.deviceId);
      await _forgetReceiver(device.deviceId);
    } on BackendApiException catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(error.message)));
      }
    }
    if (mounted) await _refreshBackend();
  }

  /// Os recetores que a API já mostra não precisam de aparecer duas vezes.
  List<KnownReceiver> get _receiversOutsideApi => [
    for (final item in _receivers)
      if (!_devices.any((device) => device.deviceId == item.deviceId)) item,
  ];

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('WiSentry'),
      actions: [
        if (widget.auth != null || widget.onDummySignOut != null)
          IconButton(
            tooltip: 'Terminar sessão',
            onPressed: _signOut,
            icon: const Icon(Icons.logout),
          ),
      ],
    ),
    body: _loading
        ? const Center(child: CircularProgressIndicator())
        : RefreshIndicator(
            onRefresh: () async {
              await _reloadAlerts();
              await _refreshBackend();
            },
            child: ListView(
              padding: const EdgeInsets.all(16),
              children: [
                if (_firebaseReady case final ready?) ...[
                  _ConfigurationBanner(
                    firebaseReady: ready,
                    dummySession: widget.onDummySignOut != null,
                  ),
                  const SizedBox(height: 12),
                ],
                Card(
                  child: ListTile(
                    leading: const Icon(Icons.bluetooth_searching),
                    title: const Text('Configurar recetor'),
                    subtitle: const Text(
                      'Wi-Fi, sala, modelo e firmware, por Bluetooth ou cabo.',
                    ),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: _addDevice,
                  ),
                ),
                if (widget.onDummySignOut != null)
                  Card(
                    child: ListTile(
                      leading: const Icon(Icons.meeting_room_outlined),
                      title: const Text('Descrever a sala (demonstração)'),
                      subtitle: const Text('Fica guardada só neste telemóvel.'),
                      trailing: const Icon(Icons.chevron_right),
                      onTap: () => _describeRoom(const LocalRoomStore(), null),
                    ),
                  ),
                if (_backendApi != null) ...[
                  const SizedBox(height: 12),
                  _BackendDevicesCard(
                    email: _caregiverEmail,
                    devices: _devices,
                    error: _backendError,
                    loading: _backendLoading,
                    onRefresh: _refreshBackend,
                    onDescribeRoom: (device) => _describeRoom(
                      ApiRoomStore(_backendApi, device.deviceId),
                      device.roomName,
                    ),
                    onRename: _renameRoom,
                    onUnlink: _unlinkDevice,
                  ),
                ],
                if (_receiversOutsideApi.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  KnownReceiversCard(
                    receivers: _receiversOutsideApi,
                    onForget: (item) => _forgetReceiver(item.deviceId),
                  ),
                ],
                if (kDebugMode) ...[
                  const SizedBox(height: 12),
                  _FcmDiagnosticsCard(service: _notifications),
                ],
                const SizedBox(height: 16),
                if (_alerts.isEmpty)
                  const _EmptyState()
                else
                  ..._alerts.map(
                    (alert) => _AlertCard(
                      alert: alert,
                      onTap: () => _openDetails(alert),
                      onAcknowledge: () => _acknowledge(alert),
                    ),
                  ),
              ],
            ),
          ),
    floatingActionButton: FloatingActionButton.extended(
      onPressed: _simulate,
      icon: const Icon(Icons.science_outlined),
      label: const Text('Simular queda'),
    ),
  );

  void _openDetails(Alert alert) {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => AlertDetailsPage(
          alert: alert,
          onAcknowledge: () => _acknowledge(alert),
        ),
      ),
    );
  }
}

class _FcmDiagnosticsCard extends StatelessWidget {
  const _FcmDiagnosticsCard({required this.service});

  final NotificationService service;

  @override
  Widget build(BuildContext context) => Card(
    child: ListTile(
      leading: const Icon(Icons.bug_report_outlined),
      title: const Text('Diagnóstico FCM (debug)'),
      subtitle: Text(
        'Permissão: ${_permissionLabel(service.notificationAuthorizationStatus)}'
        '\nToken FCM: ${service.fcmToken == null ? 'indisponível' : 'obtido'}'
        '${service.fcmTokenError == null ? '' : '\n${service.fcmTokenError}'}',
      ),
    ),
  );
}

String _permissionLabel(AuthorizationStatus? status) => switch (status) {
  AuthorizationStatus.authorized => 'autorizada',
  AuthorizationStatus.provisional => 'provisória',
  AuthorizationStatus.denied => 'negada',
  AuthorizationStatus.deniedPermanently => 'negada permanentemente',
  AuthorizationStatus.notDetermined => 'não determinada',
  null => 'desconhecida',
};

class _ConfigurationBanner extends StatelessWidget {
  const _ConfigurationBanner({
    required this.firebaseReady,
    required this.dummySession,
  });
  final bool firebaseReady;
  final bool dummySession;

  @override
  Widget build(BuildContext context) => Card(
    child: ListTile(
      leading: Icon(
        firebaseReady ? Icons.notifications_active : Icons.science_outlined,
        color: firebaseReady
            ? Theme.of(context).colorScheme.primary
            : Theme.of(context).colorScheme.tertiary,
      ),
      title: Text(
        dummySession
            ? 'Sessão de demonstração (root)'
            : firebaseReady
            ? 'Notificações configuradas'
            : 'Modo de demonstração',
      ),
      subtitle: Text(
        dummySession
            ? 'Sem ligação à API. Inicie sessão com uma conta para a usar.'
            : firebaseReady
            ? 'FCM ativo. A ligação à API e os dispositivos aparecem abaixo.'
            : 'Firebase não configurado. Os alertas apresentados são fictícios.',
      ),
    ),
  );
}

class _BackendDevicesCard extends StatelessWidget {
  const _BackendDevicesCard({
    required this.email,
    required this.devices,
    required this.error,
    required this.loading,
    required this.onRefresh,
    required this.onDescribeRoom,
    required this.onRename,
    required this.onUnlink,
  });

  final String? email;
  final List<CaregiverDevice> devices;
  final String? error;
  final bool loading;
  final Future<void> Function() onRefresh;
  final Future<void> Function(CaregiverDevice device) onDescribeRoom;
  final Future<void> Function(CaregiverDevice device) onRename;
  final Future<void> Function(CaregiverDevice device) onUnlink;

  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              const Expanded(
                child: Text(
                  'Ligação à API',
                  style: TextStyle(fontWeight: FontWeight.bold),
                ),
              ),
              IconButton(
                tooltip: 'Atualizar dados da API',
                onPressed: loading ? null : onRefresh,
                icon: const Icon(Icons.refresh),
              ),
            ],
          ),
          if (loading)
            const LinearProgressIndicator()
          else if (error != null)
            Text(
              error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            )
          else ...[
            if (email != null) Text('Conta: $email'),
            if (devices.isEmpty)
              const Padding(
                padding: EdgeInsets.only(top: 8),
                child: Text(
                  'Ainda não há dispositivos associados a esta conta.',
                ),
              )
            else
              ...devices.map(
                (device) => ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: const Icon(Icons.sensors),
                  title: Text(device.roomName),
                  subtitle: Text(
                    '${device.deviceId}\n'
                    'Último sinal: ${_formatLastSeen(context, device.lastSeen)}',
                  ),
                  isThreeLine: true,
                  trailing: PopupMenuButton<VoidCallback>(
                    tooltip: 'Opções do recetor',
                    onSelected: (action) => action(),
                    itemBuilder: (context) => [
                      PopupMenuItem(
                        value: () => onDescribeRoom(device),
                        child: const Text('Descrever a sala'),
                      ),
                      PopupMenuItem(
                        value: () => onRename(device),
                        child: const Text('Mudar o nome da sala'),
                      ),
                      PopupMenuItem(
                        value: () => onUnlink(device),
                        child: const Text('Remover da minha conta'),
                      ),
                    ],
                  ),
                ),
              ),
          ],
        ],
      ),
    ),
  );
}

class _RenameRoomDialog extends StatefulWidget {
  const _RenameRoomDialog({required this.name});

  final String name;

  @override
  State<_RenameRoomDialog> createState() => _RenameRoomDialogState();
}

class _RenameRoomDialogState extends State<_RenameRoomDialog> {
  late final _name = TextEditingController(text: widget.name);
  String? _error;

  @override
  void dispose() {
    _name.dispose();
    super.dispose();
  }

  void _submit() {
    final name = _name.text.trim();
    // O mesmo limite do recetor e da API.
    if (name.isEmpty || utf8.encode(name).length > 48) {
      setState(() => _error = 'Escreva um nome mais curto, até 48 letras.');
    } else {
      Navigator.of(context).pop(name);
    }
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: const Text('Nome da sala'),
    content: TextField(
      controller: _name,
      autofocus: true,
      onSubmitted: (_) => _submit(),
      decoration: InputDecoration(
        helperText: 'Aparece nos alertas.',
        errorText: _error,
      ),
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.of(context).pop(),
        child: const Text('Cancelar'),
      ),
      FilledButton(onPressed: _submit, child: const Text('Guardar')),
    ],
  );
}

String _formatLastSeen(BuildContext context, DateTime? lastSeen) {
  if (lastSeen == null) return 'Ainda não recebido';
  final local = lastSeen.toLocal();
  final localizations = MaterialLocalizations.of(context);
  return '${localizations.formatFullDate(local)}, '
      '${localizations.formatTimeOfDay(TimeOfDay.fromDateTime(local))}';
}

class _EmptyState extends StatelessWidget {
  const _EmptyState();

  @override
  Widget build(BuildContext context) => const Padding(
    padding: EdgeInsets.symmetric(vertical: 80),
    child: Column(
      children: [
        Icon(Icons.notifications_none, size: 56),
        SizedBox(height: 12),
        Text('Ainda não existem alertas.'),
        SizedBox(height: 4),
        Text('Use “Simular queda” para experimentar a aplicação.'),
      ],
    ),
  );
}

class _AlertCard extends StatelessWidget {
  const _AlertCard({
    required this.alert,
    required this.onTap,
    required this.onAcknowledge,
  });
  final Alert alert;
  final VoidCallback onTap;
  final VoidCallback onAcknowledge;

  @override
  Widget build(BuildContext context) => Card(
    child: ListTile(
      onTap: onTap,
      leading: Icon(
        alert.acknowledged ? Icons.check_circle : Icons.warning_amber,
        color: alert.acknowledged ? Colors.green : Colors.orange,
      ),
      title: Text(alert.roomName),
      subtitle: Text(
        '${_formatDate(context, alert.occurredAt)}\n'
        '${alert.isDemo ? 'DEMONSTRAÇÃO - ' : ''}'
        '${alert.acknowledged ? 'Reconhecido' : 'Pendente'}'
        '${alert.severity == null ? '' : ' - ${_severityLabel(alert.severity!)}'}',
      ),
      isThreeLine: true,
      trailing: alert.acknowledged
          ? null
          : IconButton(
              tooltip: 'Reconhecer alerta',
              onPressed: onAcknowledge,
              icon: const Icon(Icons.check),
            ),
    ),
  );
}

class AlertDetailsPage extends StatelessWidget {
  const AlertDetailsPage({
    super.key,
    required this.alert,
    required this.onAcknowledge,
  });
  final Alert alert;
  final VoidCallback onAcknowledge;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Detalhe do alerta')),
    body: Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (alert.isDemo)
            const Chip(
              avatar: Icon(Icons.science_outlined),
              label: Text('EVENTO DE DEMONSTRAÇÃO'),
            ),
          const SizedBox(height: 16),
          Text(
            'Possível queda detetada',
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          const SizedBox(height: 24),
          Text('Sala: ${alert.roomName} (${alert.roomId})'),
          Text('Data e hora: ${_formatDate(context, alert.occurredAt)}'),
          if (alert.severity != null)
            Text('Estado após a queda: ${_severityLabel(alert.severity!)}'),
          Text('ID da ocorrência: ${alert.eventId}'),
          const SizedBox(height: 24),
          const Text(
            'Reconhecer o alerta não confirma que a pessoa está bem. '
            'Verifique a situação presencialmente.',
          ),
          const Spacer(),
          if (!alert.acknowledged)
            FilledButton.icon(
              onPressed: () {
                onAcknowledge();
                Navigator.of(context).pop();
              },
              icon: const Icon(Icons.check),
              label: const Text('Reconhecer alerta'),
            )
          else
            const OutlinedButton(
              onPressed: null,
              child: Text('Alerta reconhecido localmente'),
            ),
        ],
      ),
    ),
  );
}

String _formatDate(BuildContext context, DateTime utc) {
  final local = utc.toLocal();
  final localizations = MaterialLocalizations.of(context);
  return '${localizations.formatFullDate(local)}, '
      '${localizations.formatTimeOfDay(TimeOfDay.fromDateTime(local))}';
}

String _severityLabel(String severity) => switch (severity) {
  'pending' => 'em avaliação',
  'no_recovery' => 'sem recuperação detetada',
  'recovered' => 'recuperação detetada',
  'unknown' => 'avaliação inconclusiva',
  _ => 'desconhecido',
};
