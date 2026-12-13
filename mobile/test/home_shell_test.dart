import 'dart:async';
import 'dart:convert';

import 'package:crypto/crypto.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:wisentry_mobile/models/alert.dart';
import 'package:wisentry_mobile/models/room_description.dart';
import 'package:wisentry_mobile/screens/home_shell.dart';
import 'package:wisentry_mobile/services/app_controller.dart';
import 'package:wisentry_mobile/services/backend_api.dart';
import 'package:wisentry_mobile/services/receiver_repository.dart';
import 'package:wisentry_mobile/services/room_store.dart';
import 'package:wisentry_mobile/theme.dart';

const deviceId = 'wisentry-a0b1c2d3e4f5';
final now = DateTime.utc(2026, 12, 3, 15);

/// Uma API em memória, com um recetor.
class FakeServer {
  List<Map<String, dynamic>> devices = [device()];
  List<Map<String, dynamic>> alerts = [];

  /// Modelos publicados: nome e conteúdo.
  Map<String, List<int>> models = {};
  String? phone;
  Map<String, dynamic>? room;
  int? failWith;

  /// O que a API sugere para uma sala. Nulo responde 404, como uma API antiga.
  Map<String, dynamic>? recommendation;

  /// A sala do último pedido de sugestão.
  Map<String, dynamic>? recommendedFor;

  /// Um modelo como a API o descreve.
  Map<String, dynamic> model(String name, {int index = 0}) => {
    'model_id': name,
    'sha256': sha256.convert(models[name]!).toString(),
    'size': models[name]!.length,
    'rooms': ['room_hugo', 'academy_3'],
    'notes': 'Modelo $index',
    'created_at': now.add(Duration(days: index)).toIso8601String(),
  };

  static Map<String, dynamic> device({
    DateTime? lastSeen,
    String state = 'detecting',
    List<String> warnings = const [],
    List<Map<String, dynamic>> others = const [],
  }) => {
    'other_caregivers': others,
    'device_id': deviceId,
    'room_id': 'sala-01',
    'room_name': 'Sala de estar',
    'last_seen': (lastSeen ?? now.subtract(const Duration(minutes: 2)))
        .toIso8601String(),
    'last_heartbeat': {'state': state, 'warnings': warnings, 'rssi': -50},
  };

  static Map<String, dynamic> alert(
    int sequence,
    Duration age, {
    String severity = 'pending',
  }) => {
    'event_id': '$deviceId-1-$sequence',
    'device_id': deviceId,
    'room_id': 'sala-01',
    'room_name': 'Sala de estar',
    'occurred_at': now.subtract(age).toIso8601String(),
    'severity': severity,
  };

  Future<http.Response> answer(http.Request request) async {
    if (failWith case final status?) return http.Response('{}', status);
    final path = request.url.path;
    if (path == '/v1/models') {
      return http.Response(
        jsonEncode([
          for (final (index, name) in models.keys.indexed)
            model(name, index: index),
        ]),
        200,
      );
    }
    if (request.method == 'POST' && path == '/v1/models/recommendation') {
      recommendedFor = jsonDecode(request.body) as Map<String, dynamic>;
      if (recommendation == null) return http.Response('{}', 404);
      return http.Response(
        jsonEncode(recommendation),
        200,
        headers: {'content-type': 'application/json; charset=utf-8'},
      );
    }
    if (RegExp(r'^/v1/models/(.+)/file$').firstMatch(path) case final match?) {
      return http.Response.bytes(models[match.group(1)]!, 200);
    }
    final body = switch ((request.method, path)) {
      ('GET', '/v1/caregivers/me') => _me(),
      ('PATCH', '/v1/caregivers/me') => _savePhone(request),
      ('GET', '/v1/caregivers/me/devices') => devices,
      ('GET', '/v1/caregivers/me/alerts') => alerts,
      ('GET', '/v1/caregivers/me/devices/$deviceId/room') => {
        'description': room,
        'updated_at': null,
      },
      ('PUT', '/v1/caregivers/me/devices/$deviceId/room') => _saveRoom(request),
      _ => throw StateError('${request.method} $path'),
    };
    return http.Response(
      jsonEncode(body),
      200,
      headers: {'content-type': 'application/json; charset=utf-8'},
    );
  }

  Map<String, dynamic> _me() => {
    'uid': 'ana',
    'email': 'ana@example.test',
    'name': 'Ana',
    'phone': phone,
  };

  Map<String, dynamic> _savePhone(http.Request request) {
    phone = (jsonDecode(request.body) as Map<String, dynamic>)['phone'];
    return _me();
  }

  Map<String, dynamic> _saveRoom(http.Request request) =>
      room = jsonDecode(request.body) as Map<String, dynamic>;

  BackendApi api() => BackendApi(
    idTokenProvider: () async => 'id-token',
    client: MockClient(answer),
    baseUri: Uri.parse('https://api.example.test'),
  );
}

RoomDescription describedRoom() => RoomDescription.empty(5, 4).copyWith(
  receiver: const RoomBoard(x: 4, y: 1, height: 1, surface: BoardSurface.table),
  emitter: const RoomBoard(x: 1, y: 3, height: 1, surface: BoardSurface.shelf),
);

void main() {
  setUp(() {
    AndroidFlutterLocalNotificationsPlugin.registerWith();
    SharedPreferences.setMockInitialValues({});
  });

  Future<AppController> open(WidgetTester tester, {FakeServer? server}) async {
    tester.view.physicalSize = const Size(412, 915);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    // As notificações nunca respondem; a app tem de funcionar na mesma.
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      const MethodChannel('dexterous.com/flutter/local_notifications'),
      (_) => Completer<Object?>().future,
    );
    final controller = AppController(api: server?.api(), clock: () => now);
    await tester.pumpWidget(
      MaterialApp(
        key: UniqueKey(),
        theme: buildTheme(Brightness.light),
        home: HomeShell(
          controller: controller,
          onDummySignOut: server == null ? () async {} : null,
        ),
      ),
    );
    await tester.pumpAndSettle();
    if (server != null) {
      await controller.refresh();
      await tester.pumpAndSettle();
    }
    return controller;
  }

  Future<void> tapText(WidgetTester tester, String text) async {
    await tester.scrollUntilVisible(
      find.text(text),
      80,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.ensureVisible(find.text(text));
    await tester.pumpAndSettle();
    await tester.tap(find.text(text));
    await tester.pumpAndSettle();
  }

  Future<void> menu(WidgetTester tester, String name) async {
    await tester.tap(
      find.descendant(
        of: find.byType(NavigationBar),
        matching: find.text(name),
      ),
    );
    await tester.pumpAndSettle();
  }

  testWidgets('sem recetores, convida a configurar o primeiro', (tester) async {
    await open(tester);
    expect(find.text('Bem-vindo ao WiSentry'), findsOneWidget);
    expect(find.text('Configure o primeiro recetor'), findsOneWidget);
  });

  testWidgets('com tudo feito, diz que está tudo bem', (tester) async {
    await open(tester, server: FakeServer()..room = describedRoom().toJson());
    expect(find.text('Está tudo bem'), findsOneWidget);
    expect(find.text('1 recetor a vigiar.'), findsOneWidget);
    expect(find.text('Por fazer'), findsNothing);
  });

  testWidgets('o que falta aparece em Por fazer, sem alarmar', (tester) async {
    await open(tester, server: FakeServer());
    expect(find.text('Está tudo bem'), findsOneWidget);
    expect(find.text('Dimensões: Sala de estar'), findsOneWidget);
    // Sem outros cuidadores, ninguém lhe vai ligar.
    expect(find.text('O seu número'), findsNothing);
  });

  testWidgets('um recetor sem sinal pede atenção', (tester) async {
    await open(
      tester,
      server: FakeServer()
        ..devices = [
          FakeServer.device(lastSeen: now.subtract(const Duration(hours: 2))),
        ],
    );
    expect(find.text('Precisa da sua atenção'), findsOneWidget);
    expect(find.text('Sala de estar sem sinal'), findsOneWidget);
    await tapText(tester, 'Sala de estar sem sinal');
    expect(find.text('Sem sinal há 2 h'), findsOneWidget);
  });

  testWidgets('um recetor que não deteta pede atenção', (tester) async {
    await open(
      tester,
      server: FakeServer()..devices = [FakeServer.device(state: 'no_model')],
    );
    expect(find.text('Precisa da sua atenção'), findsOneWidget);
    expect(find.textContaining('Não tem um modelo instalado'), findsWidgets);
  });

  testWidgets('sem servidor, mostra o que está no telemóvel e avisa', (
    tester,
  ) async {
    await const ReceiverRepository().remember(
      const KnownReceiver(deviceId: deviceId, roomName: 'Quarto'),
    );
    await open(tester, server: FakeServer()..failWith = 503);
    expect(find.text('Sem ligação ao servidor'), findsOneWidget);
    expect(find.text('Quarto'), findsOneWidget);
    // Sem saber o que está na conta, não diz que falta associar.
    expect(find.textContaining('ainda não está na sua conta'), findsNothing);
  });

  testWidgets('um alerta muda o início e nota-se em todos os menus', (
    tester,
  ) async {
    final server = FakeServer()
      ..alerts = [FakeServer.alert(1, const Duration(minutes: 5))];
    await open(tester, server: server);
    expect(find.text('Possível queda'), findsOneWidget);
    expect(find.text('Está tudo bem'), findsNothing);

    for (final name in ['Alertas', 'Recetores', 'Definições']) {
      await menu(tester, name);
      expect(find.text('Possível queda: Sala de estar'), findsOneWidget);
    }
    await tester.tap(find.text('Possível queda: Sala de estar'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Já vi, vou verificar'));
    await tester.pumpAndSettle();
    expect(find.text('Já vi, vou verificar'), findsNothing);
    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(find.text('Possível queda: Sala de estar'), findsNothing);
    await menu(tester, 'Início');
    expect(find.text('Está tudo bem'), findsOneWidget);
  });

  testWidgets('a resposta do cuidador fica guardada e filtra o histórico', (
    tester,
  ) async {
    final server = FakeServer()
      ..alerts = [
        FakeServer.alert(
          2,
          const Duration(minutes: 5),
          severity: 'no_recovery',
        ),
        FakeServer.alert(1, const Duration(minutes: 50)),
      ];
    final controller = await open(tester, server: server);
    await tester.tap(find.text('Ver o que fazer'));
    await tester.pumpAndSettle();
    expect(find.text('A pessoa não se levantou'), findsOneWidget);
    await tapText(tester, 'Falso alarme');
    expect(controller.alerts.first.outcome, AlertOutcome.falseAlarm);
    expect(controller.pendingAlerts, hasLength(1));
    await tester.pageBack();
    await tester.pumpAndSettle();

    await menu(tester, 'Alertas');
    expect(find.text('Hoje'), findsOneWidget);
    expect(find.byIcon(Icons.warning_amber), findsWidgets);
    await tester.tap(find.text('Falsos alarmes'));
    await tester.pumpAndSettle();
    expect(find.textContaining('· Falso alarme'), findsOneWidget);
    expect(find.textContaining('· Por ver'), findsNothing);
    await tester.tap(find.text('Quedas'));
    await tester.pumpAndSettle();
    expect(find.text('Nenhum alerta com este filtro'), findsOneWidget);

    await tester.tap(find.byTooltip('Marcar todos como vistos'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Marcar'));
    await tester.pumpAndSettle();
    expect(controller.pendingAlerts, isEmpty);
    // Uma atualização não volta a pô-los por ver.
    await controller.refresh();
    expect(controller.pendingAlerts, isEmpty);
    expect(controller.alerts.first.outcome, AlertOutcome.falseAlarm);
  });

  testWidgets('num telemóvel novo, os alertas antigos não ficam por ver', (
    tester,
  ) async {
    final controller = await open(
      tester,
      server: FakeServer()
        ..alerts = [
          FakeServer.alert(3, const Duration(hours: 1)),
          FakeServer.alert(2, const Duration(hours: 30)),
          FakeServer.alert(1, const Duration(days: 9)),
        ],
    );
    expect(controller.alerts, hasLength(3));
    expect(controller.pendingAlerts.single.eventId, endsWith('-3'));
  });

  testWidgets('sozinho, o alerta não oferece ligar a ninguém além do 112', (
    tester,
  ) async {
    await open(
      tester,
      server: FakeServer()
        ..alerts = [FakeServer.alert(1, const Duration(minutes: 1))],
    );
    await tester.tap(find.text('Ver o que fazer'));
    await tester.pumpAndSettle();
    expect(find.text('Ligar 112'), findsOneWidget);
    expect(find.textContaining('Ligar a '), findsNothing);
    expect(find.textContaining('É o único cuidador'), findsOneWidget);
  });

  testWidgets('com outros cuidadores, o alerta diz quem foi avisado', (
    tester,
  ) async {
    await open(
      tester,
      server: FakeServer()
        ..devices = [
          FakeServer.device(
            others: [
              {'name': 'Rita', 'phone': '912345678'},
              {'name': null, 'phone': null},
            ],
          ),
        ]
        ..alerts = [FakeServer.alert(1, const Duration(minutes: 1))],
    );
    await tester.tap(find.text('Ver o que fazer'));
    await tester.pumpAndSettle();
    expect(
      find.textContaining('Também receberam este alerta: Rita, Outro cuidador'),
      findsOneWidget,
    );
    // Só se liga a quem deixou o número.
    await tester.scrollUntilVisible(
      find.text('Ligar a Rita'),
      80,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('Ligar a Rita'), findsOneWidget);
    expect(find.text('Ligar a Outro cuidador'), findsNothing);
    expect(find.textContaining('É o único cuidador'), findsNothing);
  });

  testWidgets('com outros cuidadores, pede o seu número e guarda-o', (
    tester,
  ) async {
    final server = FakeServer()
      ..devices = [
        FakeServer.device(
          others: [
            {'name': 'Rita', 'phone': '912345678'},
          ],
        ),
      ];
    final controller = await open(tester, server: server);
    await tapText(tester, 'O seu número');
    await tester.enterText(find.widgetWithText(TextField, 'Telefone'), 'abc');
    await tester.tap(find.text('Guardar'));
    await tester.pumpAndSettle();
    expect(find.text('Escreva um número válido.'), findsOneWidget);
    await tester.enterText(
      find.widgetWithText(TextField, 'Telefone'),
      '+351 912 000 111',
    );
    await tester.tap(find.text('Guardar'));
    await tester.pumpAndSettle();
    expect(server.phone, '+351 912 000 111');
    expect(controller.profile?.phone, '+351 912 000 111');
    expect(find.text('O seu número'), findsNothing);

    await menu(tester, 'Recetores');
    await tapText(tester, 'Sala de estar');
    expect(find.text('Quem recebe os alertas'), findsOneWidget);
    expect(find.text('Você'), findsOneWidget);
    expect(find.byTooltip('Ligar a Rita'), findsOneWidget);
    // Apagar também se faz pela API.
    await tapText(tester, 'Você');
    await tester.tap(find.text('Apagar'));
    await tester.pumpAndSettle();
    expect(server.phone, isNull);
  });

  testWidgets('na demonstração não há número a pedir', (tester) async {
    await open(tester);
    await menu(tester, 'Definições');
    expect(find.text('O seu número'), findsNothing);
  });

  testWidgets('simular uma queda, e apagá-la', (tester) async {
    final controller = await open(tester);
    await menu(tester, 'Definições');
    await tapText(tester, 'Simular uma queda');
    expect(find.textContaining('Possível queda:'), findsOneWidget);
    await tapText(tester, 'Apagar os alertas de demonstração');
    expect(controller.alerts, isEmpty);
  });

  testWidgets('uma sala por enviar segue quando o recetor entra na conta', (
    tester,
  ) async {
    await const RoomDrafts().save(deviceId, describedRoom());
    final server = FakeServer();
    final controller = await open(tester, server: server);
    expect(server.room, describedRoom().toJson());
    expect(await const RoomDrafts().load(deviceId), isNull);
    expect(controller.receivers.single.roomDescribed, isTrue);
  });

  testWidgets('cabe num ecrã pequeno com letras grandes', (tester) async {
    await open(
      tester,
      server: FakeServer()
        ..devices = [
          FakeServer.device(
            others: [
              {'name': 'Rita', 'phone': '912345678'},
            ],
          ),
        ]
        ..alerts = [
          FakeServer.alert(2, const Duration(minutes: 2)),
          FakeServer.alert(1, const Duration(hours: 30)),
        ],
    );
    tester.view.physicalSize = const Size(320, 600);
    tester.platformDispatcher.textScaleFactorTestValue = 1.6;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    await tester.pumpAndSettle();
    for (final name in ['Alertas', 'Recetores', 'Definições', 'Início']) {
      await menu(tester, name);
    }
    await tapText(tester, 'Ver o que fazer');
    expect(tester.takeException(), isNull);
  });

  testWidgets('a lista aparece ao abrir a app, sem API, e pode esquecer-se', (
    tester,
  ) async {
    await const ReceiverRepository().remember(
      const KnownReceiver(deviceId: deviceId, roomName: 'Sala de estar'),
    );
    for (var i = 0; i < 2; i++) {
      await open(tester);
      expect(find.text('Sala de estar'), findsOneWidget);
      expect(find.byType(CircularProgressIndicator), findsNothing);
    }
    await menu(tester, 'Recetores');
    await tapText(tester, 'Sala de estar');
    await tapText(tester, 'Esquecer neste telemóvel');
    await tester.tap(find.text('Remover'));
    await tester.pumpAndSettle();
    expect(find.text('Ainda não há recetores'), findsOneWidget);
    expect(await const ReceiverRepository().load(), isEmpty);
  });
}
