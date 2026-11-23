import 'dart:convert';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:flutter/foundation.dart';

import '../firebase_options.dart';
import '../models/alert.dart';

typedef AlertReceived = Future<void> Function(Alert alert);
typedef AlertOpened = void Function(Alert alert);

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
  if (alert == null) return;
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
    id: alert.eventId.hashCode,
    title: 'Possível queda detetada',
    body: '${alert.roomName} - toque para ver os detalhes',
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
    payload: jsonEncode(alert.toJson()),
  );
}

class NotificationService {
  NotificationService({required this.onAlert, required this.onAlertOpened});

  final AlertReceived onAlert;
  final AlertOpened onAlertOpened;
  final FlutterLocalNotificationsPlugin _local =
      FlutterLocalNotificationsPlugin();
  bool _firebaseReady = false;
  String? _fcmToken;
  AuthorizationStatus? _notificationAuthorizationStatus;
  String? _fcmTokenError;

  bool get firebaseReady => _firebaseReady;
  String? get fcmToken => _fcmToken;
  AuthorizationStatus? get notificationAuthorizationStatus =>
      _notificationAuthorizationStatus;
  String? get fcmTokenError => _fcmTokenError;

  Future<void> initialize() async {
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
      onDidReceiveNotificationResponse: (response) {
        final alert = _decode(response.payload);
        if (alert != null) onAlertOpened(alert);
      },
    );
    final launchDetails = await _local.getNotificationAppLaunchDetails();
    if (launchDetails?.didNotificationLaunchApp ?? false) {
      final alert = _decode(launchDetails!.notificationResponse?.payload);
      if (alert != null) onAlertOpened(alert);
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
      _fcmTokenError =
          'Erro ao pedir permissão de notificações: $error';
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
      debugPrint('WiSentry FCM token: $_fcmToken');
    }
    // ignore: deprecated_member_use
    messaging.onTokenRefresh.listen((token) {
      _fcmToken = token;
      debugPrint('WiSentry FCM token renovado: $token');
    });
    FirebaseMessaging.onMessage.listen(_handleMessage);
    FirebaseMessaging.onMessageOpenedApp.listen(_handleOpenedMessage);
    final initial = await messaging.getInitialMessage();
    if (initial != null) await _handleOpenedMessage(initial);
  }

  Future<void> _handleMessage(RemoteMessage message) async {
    final alert = Alert.fromNotificationData(message.data);
    if (alert == null) return;
    await onAlert(alert);
    await _local.show(
      id: alert.eventId.hashCode,
      title: 'Possível queda detetada',
      body: '${alert.roomName} - toque para ver os detalhes',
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
      payload: jsonEncode(alert.toJson()),
    );
  }

  Future<void> _handleOpenedMessage(RemoteMessage message) async {
    final alert = Alert.fromNotificationData(message.data);
    if (alert == null) return;
    await onAlert(alert);
    onAlertOpened(alert);
  }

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
