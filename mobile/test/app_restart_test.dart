import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:wisentry_mobile/main.dart';
import 'package:wisentry_mobile/services/receiver_repository.dart';

void main() {
  testWidgets('a lista aparece ao abrir a app, sem API', (tester) async {
    AndroidFlutterLocalNotificationsPlugin.registerWith();
    // As notificações nunca respondem.
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      const MethodChannel('dexterous.com/flutter/local_notifications'),
      (_) => Completer<Object?>().future,
    );
    SharedPreferences.setMockInitialValues({});
    await const ReceiverRepository().remember(
      const KnownReceiver(
        deviceId: 'wisentry-a0b1c2d3e4f5',
        roomName: 'Sala de estar',
      ),
    );
    Future<void> openApp() async {
      await tester.pumpWidget(
        MaterialApp(
          key: UniqueKey(),
          home: AlertListPage(onDummySignOut: () async {}),
        ),
      );
      for (var i = 0; i < 20; i++) {
        await tester.pump(const Duration(milliseconds: 100));
      }
    }

    for (var i = 0; i < 2; i++) {
      await openApp();
      expect(find.text('Sala de estar'), findsOneWidget);
      expect(find.byType(CircularProgressIndicator), findsNothing);
    }
    await tester.tap(find.byTooltip('Esquecer neste telemóvel'));
    await tester.pumpAndSettle();
    expect(find.text('Sala de estar'), findsNothing);
    await openApp();
    expect(find.text('Recetores neste telemóvel'), findsNothing);
  });
}
