import 'package:flutter/foundation.dart' show kDebugMode;
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/services.dart';

import 'models/alert.dart';
import 'screens/provisioning_page.dart';
import 'services/alert_repository.dart';
import 'services/notification_service.dart';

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
    home: const AlertListPage(),
  );
}

class AlertListPage extends StatefulWidget {
  const AlertListPage({super.key});

  @override
  State<AlertListPage> createState() => _AlertListPageState();
}

class _AlertListPageState extends State<AlertListPage> {
  final _repository = AlertRepository();
  late final NotificationService _notifications;
  List<Alert> _alerts = [];
  bool _loading = true;
  bool _firebaseReady = false;

  @override
  void initState() {
    super.initState();
    _notifications = NotificationService(
      onAlert: _receiveAlert,
      onAlertOpened: _openDetails,
    );
    _load();
  }

  Future<void> _load() async {
    final alerts = await _repository.load();
    await _notifications.initialize();
    if (!mounted) return;
    setState(() {
      _alerts = alerts;
      _firebaseReady = _notifications.firebaseReady;
      _loading = false;
    });
  }

  Future<void> _receiveAlert(Alert alert) async {
    final updated = _repository.merge(_alerts, alert);
    if (updated.length == _alerts.length) return;
    await _repository.save(updated);
    if (mounted) setState(() => _alerts = updated);
  }

  Future<void> _acknowledge(Alert alert) async {
    final updated = _repository.acknowledge(_alerts, alert.eventId);
    await _repository.save(updated);
    if (mounted) setState(() => _alerts = updated);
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

  void _addDevice() {
    Navigator.of(
      context,
    ).push(MaterialPageRoute<void>(builder: (_) => const ProvisioningPage()));
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('WiSentry')),
    body: _loading
        ? const Center(child: CircularProgressIndicator())
        : RefreshIndicator(
            onRefresh: () async {
              final alerts = await _repository.load();
              if (mounted) setState(() => _alerts = alerts);
            },
            child: ListView(
              padding: const EdgeInsets.all(16),
              children: [
                _ConfigurationBanner(firebaseReady: _firebaseReady),
                const SizedBox(height: 12),
                Card(
                  child: ListTile(
                    leading: const Icon(Icons.bluetooth_searching),
                    title: const Text('Adicionar dispositivo'),
                    subtitle: const Text(
                      'Configurar um ESP32-C5 por Bluetooth BLE.',
                    ),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: _addDevice,
                  ),
                ),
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
        'Permissão: ${_permissionLabel(service.notificationAuthorizationStatus)}',
      ),
      trailing: const Icon(Icons.chevron_right),
      onTap: () => _showDiagnostics(context),
    ),
  );

  Future<void> _showDiagnostics(BuildContext context) async {
    final token = service.fcmToken;
    await showDialog<void>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Diagnóstico FCM'),
        content: SingleChildScrollView(
          child: ListBody(
            children: [
              Text(
                'Permissão de notificações: '
                '${_permissionLabel(service.notificationAuthorizationStatus)}',
              ),
              const SizedBox(height: 16),
              const Text('Token FCM atual:'),
              const SizedBox(height: 4),
              SelectableText(token ?? 'Não disponível'),
              if (service.fcmTokenError case final error?) ...[
                const SizedBox(height: 16),
                Text(
                  error,
                  style: TextStyle(
                    color: Theme.of(context).colorScheme.error,
                  ),
                ),
              ],
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: token == null
                ? null
                : () async {
                    await Clipboard.setData(ClipboardData(text: token));
                    if (dialogContext.mounted) Navigator.pop(dialogContext);
                    if (context.mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(content: Text('Token FCM copiado.')),
                      );
                    }
                  },
            child: const Text('Copiar token'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(dialogContext),
            child: const Text('Fechar'),
          ),
        ],
      ),
    );
  }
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
  const _ConfigurationBanner({required this.firebaseReady});
  final bool firebaseReady;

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
        firebaseReady ? 'Notificações configuradas' : 'Modo de demonstração',
      ),
      subtitle: Text(
        firebaseReady
            ? 'Aguardando alertas enviados pelo backend.'
            : 'Firebase não configurado. Os alertas apresentados são fictícios.',
      ),
    ),
  );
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
        '${alert.acknowledged ? 'Reconhecido' : 'Pendente'}',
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
