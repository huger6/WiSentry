import 'dart:convert';
import 'dart:async';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:flutter/foundation.dart';

import '../firebase_options.dart';
import '../models/alert.dart';
import 'alert_repository.dart';

typedef AlertReceived = Future<void> Function(Alert alert);
typedef AlertOpened = void Function(Alert alert);
typedef SeverityUpdateReceived =
    Future<Alert?> Function(String eventId, String severity);
typedef DeviceOfflineOpened = void Function();
typedef FcmTokenUpdated = Future<void> Function(String token);

// Um alerta pode chegar já avaliado, se a primeira mensagem não tiver sido entregue.
String _alertTitle(Alert alert) => alert.severity == 'no_recovery'
    ? 'Sem recuperação detetada'
    : 'Possível queda detetada';

@pragma('vm:entry-point')
Future<void> _firebaseMessagingBackgroundHandler(RemoteMessage message) async {
  try {
    if (Firebase.apps.isEmpty) {
      await Firebase.initializeApp(
        options: DefaultFirebaseOptions.currentPlatform,
      );
    }
  } on FirebaseException {
    return;
  } on UnsupportedError {
    return;
  }
  final alert = Alert.fromNotificationData(message.data);
  final type = message.data['type'];
  final severity = message.data['severity'];
  final eventId = message.data['event_id'];
  final deviceId = message.data['device_id'];
  final roomName = message.data['room_name'];
  final String? title;
  final String? body;
  final int notificationId;
  final String? payload;
  var deliveredAlert = alert;
  final repository = AlertRepository();
  if (alert != null) {
    // Guarda já o alerta: a app pode ser aberta pelo ícone e não pela notificação.
    final alerts = await repository.update(
      (stored) => repository.merge(stored, alert),
    );
    deliveredAlert = alerts.firstWhere((item) => item.eventId == alert.eventId);
  } else if (type == 'severity_update' &&
      eventId is String &&
      severity is String) {
    final alerts = await repository.update(
      (stored) => repository.updateSeverity(stored, eventId, severity),
    );
    for (final item in alerts) {
      if (item.eventId == eventId) deliveredAlert = item;
    }
  }
  if (type == 'severity_update' &&
      severity == 'no_recovery' &&
      eventId is String) {
    title = 'Sem recuperação detetada';
    body = deliveredAlert == null
        ? 'Verifique presencialmente a situação da ocorrência.'
        : '${deliveredAlert.roomName} - verifique presencialmente a situação.';
    notificationId = eventId.hashCode;
    payload = deliveredAlert == null
        ? null
        : jsonEncode(deliveredAlert.toJson());
  } else if (type == 'severity_update') {
    return;
  } else if (deliveredAlert != null) {
    title = _alertTitle(deliveredAlert);
    body = '${deliveredAlert.roomName} - toque para ver os detalhes';
    notificationId = deliveredAlert.eventId.hashCode;
    payload = jsonEncode(deliveredAlert.toJson());
  } else if (type == 'device_offline' && deviceId is String) {
    title = 'Detetor offline';
    body = roomName is String
        ? 'O detetor de $roomName deixou de comunicar.'
        : 'Um detetor deixou de comunicar.';
    notificationId = deviceId.hashCode;
    payload = jsonEncode({'type': 'device_offline', 'device_id': deviceId});
  } else {
    return;
  }
  const channel = AndroidNotificationChannel(
    'possible_falls',
    'Alertas de possível queda',
    description: 'Notificações de ocorrências detetadas pelo WiSentry.',
    importance: Importance.high,
    playSound: true,
  );
  final local = FlutterLocalNotificationsPlugin();
  final android = local
      .resolvePlatformSpecificImplementation<
        AndroidFlutterLocalNotificationsPlugin
      >();
  await android?.createNotificationChannel(channel);
  await local.initialize(
    settings: const InitializationSettings(
      android: AndroidInitializationSettings('@mipmap/ic_launcher'),
    ),
  );
  await local.show(
    id: notificationId,
    title: title,
    body: body,
    notificationDetails: const NotificationDetails(
      android: AndroidNotificationDetails(
        'possible_falls',
        'Alertas de possível queda',
        channelDescription:
            'Notificações de ocorrências detetadas pelo WiSentry.',
        importance: Importance.high,
        priority: Priority.high,
        playSound: true,
      ),
    ),
    payload: payload,
  );
}

class NotificationService {
  NotificationService({
    required this.onAlert,
    required this.onAlertOpened,
    required this.onSeverityUpdate,
    required this.onDeviceOfflineOpened,
  });

  final AlertReceived onAlert;
  final AlertOpened onAlertOpened;
  final SeverityUpdateReceived onSeverityUpdate;
  final DeviceOfflineOpened onDeviceOfflineOpened;
  final FlutterLocalNotificationsPlugin _local =
      FlutterLocalNotificationsPlugin();
  bool _firebaseReady = false;
  String? _fcmToken;
  AuthorizationStatus? _notificationAuthorizationStatus;
  String? _fcmTokenError;
  StreamSubscription<String>? _tokenRefreshSubscription;

  bool get firebaseReady => _firebaseReady;
  String? get fcmToken => _fcmToken;
  AuthorizationStatus? get notificationAuthorizationStatus =>
      _notificationAuthorizationStatus;
  String? get fcmTokenError => _fcmTokenError;

  /// O utilizador não deixa a app mostrar notificações.
  bool get blocked => switch (_notificationAuthorizationStatus) {
    AuthorizationStatus.denied || AuthorizationStatus.deniedPermanently => true,
    _ => false,
  };

  Future<void> initialize({FcmTokenUpdated? onTokenUpdated}) async {
    const channel = AndroidNotificationChannel(
      'possible_falls',
      'Alertas de possível queda',
      description: 'Notificações de ocorrências detetadas pelo WiSentry.',
      importance: Importance.high,
      playSound: true,
    );
    final android = _local
        .resolvePlatformSpecificImplementation<
          AndroidFlutterLocalNotificationsPlugin
        >();
    await android?.createNotificationChannel(channel);
    await _local.initialize(
      settings: const InitializationSettings(
        android: AndroidInitializationSettings('@mipmap/ic_launcher'),
      ),
      onDidReceiveNotificationResponse: (response) =>
          _handleLocalNotificationResponse(response.payload),
    );
    final launchDetails = await _local.getNotificationAppLaunchDetails();
    if (launchDetails?.didNotificationLaunchApp ?? false) {
      _handleLocalNotificationResponse(
        launchDetails!.notificationResponse?.payload,
      );
    }
    await android?.requestNotificationsPermission();

    try {
      if (Firebase.apps.isEmpty) {
        await Firebase.initializeApp(
          options: DefaultFirebaseOptions.currentPlatform,
        );
      }
      _firebaseReady = true;
    } on FirebaseException {
      return;
    } on UnsupportedError {
      return;
    }
    final messaging = FirebaseMessaging.instance;
    FirebaseMessaging.onBackgroundMessage(_firebaseMessagingBackgroundHandler);
    try {
      final settings = await messaging.requestPermission(
        alert: true,
        badge: true,
        sound: true,
      );
      _notificationAuthorizationStatus = settings.authorizationStatus;
    } catch (error, stackTrace) {
      _fcmTokenError = 'Erro ao pedir permissão de notificações: $error';
      debugPrintStack(label: 'FCM permission error', stackTrace: stackTrace);
    }
    try {
      // ignore: deprecated_member_use
      _fcmToken = await messaging.getToken();
    } catch (error, stackTrace) {
      _fcmTokenError = 'Erro ao obter o token FCM: $error';
      debugPrintStack(label: 'FCM token error', stackTrace: stackTrace);
    }
    if (_fcmToken != null) {
      await onTokenUpdated?.call(_fcmToken!);
    }
    // ignore: deprecated_member_use
    _tokenRefreshSubscription = messaging.onTokenRefresh.listen((token) {
      _fcmToken = token;
      if (onTokenUpdated != null) unawaited(onTokenUpdated(token));
    });
    FirebaseMessaging.onMessage.listen(_handleMessage);
    FirebaseMessaging.onMessageOpenedApp.listen(_handleOpenedMessage);
    final initial = await messaging.getInitialMessage();
    if (initial != null) await _handleOpenedMessage(initial);
  }

  Future<void> dispose() async {
    await _tokenRefreshSubscription?.cancel();
  }

  Future<void> _handleMessage(RemoteMessage message) async {
    if (message.data['type'] == 'severity_update') {
      final eventId = message.data['event_id'];
      final severity = message.data['severity'];
      if (eventId is! String || severity is! String) return;
      final alert = await onSeverityUpdate(eventId, severity);
      // Avisa mesmo que o evento já não esteja guardado neste telemóvel.
      if (severity == 'no_recovery') {
        await _showLocalNotification(
          id: eventId.hashCode,
          title: 'Sem recuperação detetada',
          body: alert == null
              ? 'Verifique presencialmente a situação da ocorrência.'
              : '${alert.roomName} - verifique presencialmente a situação.',
          payload: alert == null ? null : jsonEncode(alert.toJson()),
        );
      }
      return;
    }
    if (message.data['type'] == 'device_offline') {
      await _showDeviceOffline(message.data);
      return;
    }
    final alert = Alert.fromNotificationData(message.data);
    if (alert == null) return;
    await onAlert(alert);
    await _showLocalNotification(
      id: alert.eventId.hashCode,
      title: _alertTitle(alert),
      body: '${alert.roomName} - toque para ver os detalhes',
      payload: jsonEncode(alert.toJson()),
    );
  }

  Future<void> _handleOpenedMessage(RemoteMessage message) async {
    if (message.data['type'] == 'severity_update') {
      final eventId = message.data['event_id'];
      final severity = message.data['severity'];
      if (eventId is! String || severity is! String) return;
      final alert = await onSeverityUpdate(eventId, severity);
      if (alert != null) onAlertOpened(alert);
      return;
    }
    if (message.data['type'] == 'device_offline') {
      onDeviceOfflineOpened();
      return;
    }
    final alert = Alert.fromNotificationData(message.data);
    if (alert == null) return;
    await onAlert(alert);
    onAlertOpened(alert);
  }

  Future<void> _showDeviceOffline(Map<String, dynamic> data) async {
    final deviceId = data['device_id'];
    if (deviceId is! String) return;
    final roomName = data['room_name'];
    await _showLocalNotification(
      id: deviceId.hashCode,
      title: 'Detetor offline',
      body: roomName is String
          ? 'O detetor de $roomName deixou de comunicar.'
          : 'Um detetor deixou de comunicar.',
      payload: jsonEncode({'type': 'device_offline', 'device_id': deviceId}),
    );
  }

  void _handleLocalNotificationResponse(String? payload) {
    final alert = _decode(payload);
    if (alert != null) {
      onAlertOpened(alert);
      return;
    }
    if (payload == null) return;
    try {
      final decoded = jsonDecode(payload);
      if (decoded is Map<String, dynamic> &&
          decoded['type'] == 'device_offline') {
        onDeviceOfflineOpened();
      }
    } on FormatException {
      return;
    }
  }

  /// Notificação de teste, para confirmar que se vê e se ouve.
  Future<void> showTest() => _showLocalNotification(
    id: 1,
    title: 'Teste do WiSentry',
    body: 'É assim que vai ser avisado de uma possível queda.',
  );

  Future<void> _showLocalNotification({
    required int id,
    required String title,
    required String body,
    String? payload,
  }) => _local.show(
    id: id,
    title: title,
    body: body,
    notificationDetails: const NotificationDetails(
      android: AndroidNotificationDetails(
        'possible_falls',
        'Alertas de possível queda',
        channelDescription:
            'Notificações de ocorrências detetadas pelo WiSentry.',
        importance: Importance.high,
        priority: Priority.high,
        playSound: true,
      ),
    ),
    payload: payload,
  );

  Alert? _decode(String? payload) {
    if (payload == null) return null;
    try {
      final decoded = jsonDecode(payload);
      return decoded is Map<String, dynamic> ? Alert.fromJson(decoded) : null;
    } on FormatException {
      return null;
    }
  }
}
