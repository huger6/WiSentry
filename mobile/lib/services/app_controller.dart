// Estado da app: alertas, recetores, o que está pendente e a ligação à API. Os ecrãs só o
// mostram.

import 'dart:async';

import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/foundation.dart';

import '../models/alert.dart';
import 'alert_repository.dart';
import 'backend_api.dart';
import 'notification_service.dart';
import 'receiver_repository.dart';
import 'room_store.dart';

/// Um recetor, venha da API ou só deste telemóvel.
class Receiver {
  const Receiver({
    required this.deviceId,
    required this.roomName,
    required this.device,
    required this.roomDescribed,
  });

  final String deviceId;
  final String roomName;

  /// Nulo enquanto o recetor não estiver na conta.
  final CaregiverDevice? device;

  /// Se a sala tem dimensões. Nulo enquanto não se sabe.
  final bool? roomDescribed;

  bool get linked => device != null;
}

enum TodoKind {
  addReceiver,
  notifications,
  connection,
  offline,
  problem,
  link,
  room,
  phone,
}

/// Uma coisa à espera do cuidador.
class Todo {
  const Todo(this.kind, this.title, this.text, {this.receiver});

  final TodoKind kind;
  final String title;
  final String text;
  final Receiver? receiver;

  /// Enquanto não for resolvido, uma queda pode não ser avisada.
  bool get serious => switch (kind) {
    TodoKind.addReceiver || TodoKind.room || TodoKind.phone => false,
    _ => true,
  };
}

class AppController extends ChangeNotifier {
  AppController({
    this.api,
    AlertRepository? alertRepository,
    this.receiverRepository = const ReceiverRepository(),
    this.drafts = const RoomDrafts(),
    DateTime Function()? clock,
  }) : alertRepository = alertRepository ?? AlertRepository(),
       now = clock ?? DateTime.now {
    notifications = NotificationService(
      onAlert: receiveAlert,
      onAlertOpened: (alert) => onOpenAlert?.call(alert),
      onSeverityUpdate: updateSeverity,
      onDeviceOfflineOpened: () => unawaited(refresh()),
    );
  }

  /// Com que frequência o estado é atualizado com a app aberta.
  static const refreshPeriod = Duration(seconds: 60);

  /// Nula na sessão de demonstração.
  final BackendApi? api;
  final AlertRepository alertRepository;
  final ReceiverRepository receiverRepository;
  final RoomDrafts drafts;
  final DateTime Function() now;
  late final NotificationService notifications;

  /// Abre o ecrã de um alerta, quando o utilizador toca na notificação.
  void Function(Alert alert)? onOpenAlert;

  List<Alert> alerts = const [];
  List<CaregiverDevice> devices = const [];
  List<KnownReceiver> known = const [];

  /// Quem tem a app. Nulo na demonstração, ou enquanto a API não responder.
  CaregiverProfile? profile;
  String? error;
  bool loading = true;
  bool refreshing = false;

  /// A última vez que a API respondeu.
  DateTime? refreshedAt;

  /// Nulo enquanto não se sabe.
  bool? firebaseReady;

  final Map<String, bool> _described = {};
  String? _fcmTokenId;
  Timer? _timer;
  bool _disposed = false;

  bool get demo => api == null;

  String? get email => profile?.email;

  /// Os outros cuidadores deste recetor: também recebem os alertas dele.
  List<OtherCaregiver> otherCaregivers(String? deviceId) => [
    for (final device in devices)
      if (device.deviceId == deviceId) ...device.otherCaregivers,
  ];

  // ---------------------------------------------------------------------------
  // O que os ecrãs mostram
  // ---------------------------------------------------------------------------

  List<Alert> get pendingAlerts => [
    for (final alert in alerts)
      if (alert.pending) alert,
  ];

  List<Receiver> get receivers => [
    for (final device in devices)
      Receiver(
        deviceId: device.deviceId,
        roomName: device.roomName,
        device: device,
        roomDescribed: _described[device.deviceId],
      ),
    // Os que a API já mostra não aparecem duas vezes.
    for (final item in known)
      if (!devices.any((device) => device.deviceId == item.deviceId))
        Receiver(
          deviceId: item.deviceId,
          roomName: item.roomName.isEmpty ? 'Sala sem nome' : item.roomName,
          device: null,
          roomDescribed: _described[item.deviceId],
        ),
  ];

  /// O que está à espera do cuidador, do mais grave para o menos.
  List<Todo> get todos {
    final list = <Todo>[];
    final receivers = this.receivers;
    final time = now();
    if (notifications.blocked) {
      list.add(
        const Todo(
          TodoKind.notifications,
          'Notificações desligadas',
          'Sem elas, não é avisado de uma queda.',
        ),
      );
    }
    if (error case final message?) {
      list.add(Todo(TodoKind.connection, 'Sem ligação ao servidor', message));
    }
    for (final receiver in receivers) {
      final name = receiver.roomName;
      final device = receiver.device;
      if (device == null) {
        // Sem conta não há nada a associar.
        if (!demo && refreshedAt != null) {
          list.add(
            Todo(
              TodoKind.link,
              '$name ainda não está na sua conta',
              'Não recebe os alertas deste recetor. Configure-o outra vez.',
              receiver: receiver,
            ),
          );
        }
      } else if (!device.isOnline(time)) {
        list.add(
          Todo(
            TodoKind.offline,
            '$name sem sinal',
            device.lastSeen == null
                ? 'O recetor ainda não contactou o servidor.'
                : 'O recetor não dá notícias e pode não estar a detetar quedas.',
            receiver: receiver,
          ),
        );
      } else if (device.problem case final problem?) {
        list.add(Todo(TodoKind.problem, name, problem, receiver: receiver));
      }
    }
    if (receivers.isEmpty) {
      if (!loading && (demo || refreshedAt != null)) {
        list.add(
          const Todo(
            TodoKind.addReceiver,
            'Configure o primeiro recetor',
            'A app guia-o passo a passo. Demora cerca de 5 minutos.',
          ),
        );
      }
      return list;
    }
    for (final receiver in receivers) {
      if (receiver.roomDescribed == false) {
        list.add(
          Todo(
            TodoKind.room,
            'Dimensões: ${receiver.roomName}',
            'Meça a sala em 3 minutos e ajude a detetar melhor.',
            receiver: receiver,
          ),
        );
      }
    }
    // Só faz falta quando há outra pessoa que lhe possa ligar.
    final shared = devices.where((item) => item.otherCaregivers.isNotEmpty);
    if (shared.isNotEmpty && profile != null && profile!.phone == null) {
      list.add(
        Todo(
          TodoKind.phone,
          'O seu número',
          'Deixe os outros cuidadores de ${shared.first.roomName} ligarem-lhe a '
              'partir de um alerta.',
        ),
      );
    }
    return list;
  }

  /// Os recetores que estão a trabalhar neste momento.
  int get working => devices
      .where((device) => device.isOnline(now()) && device.problem == null)
      .length;

  RoomStore roomStore(String deviceId) =>
      ReceiverRoomStore(deviceId, api: api, drafts: drafts);

  // ---------------------------------------------------------------------------
  // Carregar e atualizar
  // ---------------------------------------------------------------------------

  Future<void> start() async {
    // Mostra já o que está no telemóvel: o Firebase e a API podem demorar ou falhar.
    await reloadPhone();
    loading = false;
    _notify();
    _timer = Timer.periodic(refreshPeriod, (_) => unawaited(refresh()));
    await notifications.initialize(onTokenUpdated: _registerFcmToken);
    if (_disposed) return;
    firebaseReady = notifications.firebaseReady;
    // Carregar depois inclui o alerta que eventualmente tenha aberto a app.
    await reloadPhone();
    await refresh();
  }

  /// O que está guardado no telemóvel.
  Future<void> reloadPhone() async {
    alerts = await alertRepository.load();
    known = await receiverRepository.load();
    for (final item in known) {
      if (await drafts.load(item.deviceId) != null) {
        _described[item.deviceId] = true;
      } else if (demo) {
        _described[item.deviceId] = false;
      }
    }
    _notify();
  }

  Future<void> resume() async {
    await reloadPhone();
    await refresh();
  }

  Future<void> refresh() async {
    final api = this.api;
    if (api == null) {
      _notify(); // As horas relativas mudam.
      return;
    }
    if (refreshing || _disposed) return;
    refreshing = true;
    _notify();
    try {
      profile = await api.getCaregiver();
      devices = await api.listDevices();
      final history = await api.listAlerts();
      alerts = await alertRepository.update(
        (stored) => alertRepository.mergeHistory(stored, history, now: now()),
      );
      refreshedAt = now();
      error = null;
      await _refreshRooms(api);
      final token = notifications.fcmToken;
      if (token != null && _fcmTokenId == null) await _registerFcmToken(token);
    } on BackendApiException catch (failure) {
      error = failure.message;
    } on FirebaseAuthException catch (failure) {
      error = failure.message ?? 'Não foi possível obter o token Firebase.';
    } finally {
      refreshing = false;
      _notify();
    }
  }

  /// Envia as salas que ficaram por enviar e vê quais faltam descrever.
  Future<void> _refreshRooms(BackendApi api) async {
    for (final device in devices) {
      final id = device.deviceId;
      try {
        final store = ReceiverRoomStore(id, api: api, drafts: drafts);
        await store.sendDraft();
        // Uma sala já descrita não volta a ficar por descrever.
        if (_described[id] != true) _described[id] = await store.load() != null;
      } on BackendApiException {
        // Fica para a próxima atualização.
      }
    }
  }

  Future<void> _registerFcmToken(String token) async {
    final api = this.api;
    if (api == null) return;
    try {
      final previous = _fcmTokenId;
      final id = await api.registerFcmToken(token);
      _fcmTokenId = id;
      if (previous != null && previous != id) {
        await api.deleteFcmToken(previous);
      }
    } on BackendApiException catch (failure) {
      error = failure.message;
    } on FirebaseAuthException catch (failure) {
      error = failure.message ?? 'Não foi possível obter o token Firebase.';
    }
    _notify();
  }

  /// Este telemóvel deixa de receber os alertas da conta. Devolve o erro, se houver.
  Future<String?> removePhoneFromAccount() async {
    final api = this.api;
    final id = _fcmTokenId;
    if (api == null || id == null) return null;
    try {
      await api.deleteFcmToken(id);
      _fcmTokenId = null;
      return null;
    } on BackendApiException catch (failure) {
      return failure.message;
    }
  }

  // ---------------------------------------------------------------------------
  // Alertas
  // ---------------------------------------------------------------------------

  // As alterações partem sempre da lista guardada, que pode ser mais recente.
  Future<void> _change(List<Alert> Function(List<Alert> alerts) change) async {
    alerts = await alertRepository.update(change);
    _notify();
  }

  Alert? alert(String eventId) {
    for (final item in alerts) {
      if (item.eventId == eventId) return item;
    }
    return null;
  }

  Future<void> receiveAlert(Alert alert) =>
      _change((stored) => alertRepository.merge(stored, alert));

  Future<Alert?> updateSeverity(String eventId, String severity) async {
    await _change(
      (stored) => alertRepository.updateSeverity(stored, eventId, severity),
    );
    return alert(eventId);
  }

  Future<void> acknowledge(String eventId) =>
      _change((stored) => alertRepository.acknowledge(stored, eventId));

  Future<void> acknowledgeAll() => _change(alertRepository.acknowledgeAll);

  Future<void> setOutcome(String eventId, AlertOutcome outcome) =>
      _change((stored) => alertRepository.setOutcome(stored, eventId, outcome));

  /// Um alerta fictício, para experimentar a app.
  Future<void> simulate() {
    final time = now().toUtc();
    final receiver = receivers.firstOrNull;
    return receiveAlert(
      Alert(
        eventId: 'demo-${time.microsecondsSinceEpoch}',
        roomId: 'sala-demo',
        roomName: receiver?.roomName ?? 'Sala de demonstração',
        occurredAt: time,
        isDemo: true,
        severity: 'pending',
      ),
    );
  }

  Future<void> deleteDemos() => _change(alertRepository.withoutDemos);

  // ---------------------------------------------------------------------------
  // Recetores e o número de quem tem a app
  // ---------------------------------------------------------------------------

  Future<void> rename(Receiver receiver, String name) async {
    if (receiver.linked) await api?.renameRoom(receiver.deviceId, name);
    if (!receiver.linked ||
        known.any((item) => item.deviceId == receiver.deviceId)) {
      await receiverRepository.remember(
        KnownReceiver(deviceId: receiver.deviceId, roomName: name),
      );
    }
    await resume();
  }

  /// Sai da conta, ou só da lista deste telemóvel se nunca lá esteve.
  Future<void> remove(Receiver receiver) async {
    if (receiver.linked) await api?.unlinkDevice(receiver.deviceId);
    await receiverRepository.forget(receiver.deviceId);
    await drafts.delete(receiver.deviceId);
    _described.remove(receiver.deviceId);
    devices = [
      for (final item in devices)
        if (item.deviceId != receiver.deviceId) item,
    ];
    await resume();
  }

  void roomSaved(String deviceId) {
    _described[deviceId] = true;
    _notify();
  }

  /// Lança [BackendApiException] se a API o recusar.
  Future<void> savePhone(String phone) async {
    final api = this.api;
    if (api == null) return;
    profile = await api.setPhone(phone);
    _notify();
  }

  void _notify() {
    if (!_disposed) notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    _timer?.cancel();
    unawaited(notifications.dispose());
    api?.close();
    super.dispose();
  }
}
