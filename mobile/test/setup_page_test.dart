import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:wisentry_mobile/screens/setup/label_code_field.dart';
import 'package:wisentry_mobile/screens/setup/setup_page.dart';
import 'package:wisentry_mobile/services/app_controller.dart';
import 'package:wisentry_mobile/services/provisioning_protocol.dart';
import 'package:wisentry_mobile/services/provisioning_service.dart';
import 'package:wisentry_mobile/services/receiver_repository.dart';
import 'package:wisentry_mobile/services/room_store.dart';
import 'package:wisentry_mobile/theme.dart';

import 'home_shell_test.dart' show FakeServer, deviceId, describedRoom;

ProvInfo receiverInfo({bool configured = false}) => ProvInfo(
  protocolVersion: 2,
  deviceId: deviceId,
  projectName: 'wisentry_detector_ble',
  firmwareVersion: '1.0',
  setupMode: true,
  configured: configured,
  modelId: 'global_v1',
  modelSource: ProvModelSource.builtIn,
  maxMessage: 512,
  maxModelSize: 1000,
  maxFirmwareSize: 1000,
  wifiSsid: configured ? 'CasaNet' : '',
  roomId: '',
  roomName: configured ? 'Quarto' : '',
  backendUrl: '',
);

/// Um recetor de mentira: guarda o que lhe é enviado.
class FakeService extends ProvisioningService {
  FakeService({this.configured = false});

  bool configured;

  /// O que falha na próxima vez que se guarda.
  SetupCheck? failAt;
  final List<String> sent = [];
  bool _connected = false;
  bool dropped = false;

  @override
  bool get connected => _connected && !dropped;

  @override
  bool get lost => dropped && !finished;

  @override
  Future<void> connectUsb() async {
    _connected = true;
    info = receiverInfo(configured: configured);
    notifyListeners();
  }

  @override
  Future<void> reconnect() async {
    dropped = false;
    notifyListeners();
  }

  void drop() {
    dropped = true;
    notifyListeners();
  }

  @override
  Future<bool> configure({
    required String ssid,
    required String password,
    required String roomName,
    required String backendUrl,
    required String deviceToken,
    ClaimReceiver? claim,
  }) async {
    sent.add('$ssid/$password/$roomName/${claim != null}');
    passedChecks
      ..clear()
      ..add(SetupCheck.send);
    failedCheck = failAt;
    failed = failAt != null;
    message = failed ? 'Falhou.' : 'Guardado.';
    final saved = failAt == null || failAt == SetupCheck.server;
    if (saved) {
      passedChecks.add(SetupCheck.wifi);
      if (!failed) passedChecks.add(SetupCheck.server);
      configured = true;
      info = receiverInfo(configured: true);
    }
    notifyListeners();
    return saved;
  }

  @override
  Future<void> installModel(Uint8List data) async {
    sent.add('model ${data.length}');
    notifyListeners();
  }

  @override
  Future<void> finish() async {
    finished = true;
    sent.add('finish');
    notifyListeners();
  }

  @override
  Future<void> disconnect() async {
    _connected = false;
    info = null;
    notifyListeners();
  }
}

void main() {
  setUp(() {
    AndroidFlutterLocalNotificationsPlugin.registerWith();
    SharedPreferences.setMockInitialValues({});
  });

  Future<AppController> open(
    WidgetTester tester,
    FakeService service, {
    FakeServer? server,
  }) async {
    tester.view.physicalSize = const Size(412, 915);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final controller = AppController(api: server?.api());
    addTearDown(controller.dispose);
    await tester.pumpWidget(
      MaterialApp(
        theme: buildTheme(Brightness.light),
        home: Builder(
          builder: (context) => Scaffold(
            body: TextButton(
              onPressed: () => Navigator.of(context).push(
                MaterialPageRoute<void>(
                  builder: (_) =>
                      SetupPage(controller: controller, service: service),
                ),
              ),
              child: const Text('abrir'),
            ),
          ),
        ),
      ),
    );
    await tester.tap(find.text('abrir'));
    await tester.pumpAndSettle();
    return controller;
  }

  Future<void> press(WidgetTester tester, String text) async {
    await tester.ensureVisible(find.text(text).last);
    await tester.pumpAndSettle();
    await tester.tap(find.text(text).last);
    await tester.pumpAndSettle();
  }

  bool enabled(WidgetTester tester, String button) =>
      tester
          .widget<FilledButton>(find.widgetWithText(FilledButton, button))
          .onPressed !=
      null;

  Future<void> write(WidgetTester tester, String label, String text) async {
    await tester.enterText(find.widgetWithText(TextField, label), text);
    await tester.pumpAndSettle();
  }

  testWidgets('configura um recetor novo, passo a passo', (tester) async {
    final service = FakeService();
    await open(tester, service);
    expect(find.textContaining('Passo 1 de 8'), findsOneWidget);

    // O cabo não pede o código da etiqueta.
    await press(tester, 'Usar o cabo USB');
    expect(find.textContaining('Passo 3 de 8'), findsOneWidget);
    expect(enabled(tester, 'Continuar'), isFalse);
    await write(tester, 'Nome da rede', 'CasaNet');
    await write(tester, 'Palavra-passe', 'segredo123');
    await press(tester, 'Continuar');

    expect(enabled(tester, 'Guardar e testar'), isFalse);
    await press(tester, 'Sala de estar');
    await press(tester, 'Guardar e testar');
    expect(service.sent, ['CasaNet/segredo123/Sala de estar/false']);
    expect(find.text('O recetor está configurado.'), findsOneWidget);
    await press(tester, 'Continuar');

    expect(find.textContaining('Passo 6 de 8 · opcional'), findsOneWidget);
    expect(find.text('Ajuda a detetar melhor'), findsOneWidget);
    await press(tester, 'Fazer mais tarde');
    expect(find.textContaining('Passo 7 de 8 · opcional'), findsOneWidget);
    await press(tester, 'Continuar');
    expect(find.textContaining('Ainda não. Toque para medir'), findsOneWidget);
    await press(tester, 'Começar a detetar');
    expect(service.sent.last, 'finish');
    expect(find.text('Está pronto!'), findsOneWidget);
    await press(tester, 'Ir para o início');
    expect(find.text('abrir'), findsOneWidget);
    expect(await const ReceiverRepository().load(), hasLength(1));
  });

  testWidgets('a lista mostra todos os passos e só deixa ir aos possíveis', (
    tester,
  ) async {
    final service = FakeService();
    await open(tester, service);
    Future<void> showSteps() async {
      await tester.tap(find.byTooltip('Ver todos os passos'));
      await tester.pumpAndSettle();
    }

    await showSteps();
    for (final step in SetupStep.values) {
      expect(find.text('${step.index + 1}. ${step.title}'), findsOneWidget);
    }
    expect(find.text('Opcional'), findsNWidgets(2));
    // Sem recetor, não se pode ir ao Wi-Fi.
    await press(tester, '3. Rede Wi-Fi');
    expect(find.text('3. Rede Wi-Fi'), findsOneWidget);
    await tester.tapAt(const Offset(200, 20));
    await tester.pumpAndSettle();

    await press(tester, 'Usar o cabo USB');
    await showSteps();
    await press(tester, '4. Nome da sala');
    expect(find.textContaining('Passo 4 de 8'), findsOneWidget);
    // Sem nada guardado no recetor, ainda não se pode concluir.
    await showSteps();
    await press(tester, '8. Começar a detetar');
    expect(find.text('8. Começar a detetar'), findsOneWidget);
  });

  testWidgets('um recetor já configurado pode manter tudo', (tester) async {
    final service = FakeService(configured: true);
    await open(tester, service);
    await press(tester, 'Usar o cabo USB');
    expect(find.text('CasaNet'), findsOneWidget);
    await press(tester, 'Manter como está');
    await press(tester, 'Manter como está');
    expect(find.textContaining('Passo 6 de 8'), findsOneWidget);
    await press(tester, 'Fazer mais tarde');
    await press(tester, 'Continuar');
    await press(tester, 'Começar a detetar');
    expect(service.sent, ['finish']);
  });

  testWidgets('uma palavra-passe errada volta ao Wi-Fi', (tester) async {
    final service = FakeService()..failAt = SetupCheck.wifi;
    await open(tester, service);
    await press(tester, 'Usar o cabo USB');
    await write(tester, 'Nome da rede', 'CasaNet');
    await press(tester, 'Continuar');
    await press(tester, 'Quarto');
    await press(tester, 'Guardar e testar');
    expect(find.text('Falhou.'), findsOneWidget);
    // Nada ficou guardado: não se pode continuar.
    expect(find.text('Continuar assim'), findsNothing);
    await press(tester, 'Corrigir a rede Wi-Fi');
    expect(find.text('Falhou.'), findsNothing);
    service.failAt = null;
    await write(tester, 'Palavra-passe', 'outra12345');
    await press(tester, 'Continuar');
    await press(tester, 'Guardar e testar');
    expect(service.sent.last, 'CasaNet/outra12345/Quarto/false');
    expect(find.text('O recetor está configurado.'), findsOneWidget);
  });

  testWidgets('se só a API falhar, pode continuar', (tester) async {
    final service = FakeService()..failAt = SetupCheck.server;
    await open(tester, service);
    await press(tester, 'Usar o cabo USB');
    await write(tester, 'Nome da rede', 'CasaNet');
    await press(tester, 'Continuar');
    await press(tester, 'Quarto');
    await press(tester, 'Guardar e testar');
    await press(tester, 'Continuar assim');
    expect(find.textContaining('Passo 6 de 8'), findsOneWidget);
  });

  testWidgets('com conta, associa o recetor sem perguntar', (tester) async {
    final service = FakeService();
    await open(tester, service, server: FakeServer()..devices = []);
    await press(tester, 'Usar o cabo USB');
    await write(tester, 'Nome da rede', 'CasaNet');
    await press(tester, 'Continuar');
    expect(
      tester.widget<SwitchListTile>(find.byType(SwitchListTile).first).value,
      isTrue,
    );
    await press(tester, 'Quarto');
    await press(tester, 'Guardar e testar');
    expect(service.sent.single, endsWith('/true'));
  });

  testWidgets('mostra que a sala já tem dimensões', (tester) async {
    await const RoomDrafts().save(deviceId, describedRoom());
    final service = FakeService(configured: true);
    await open(tester, service);
    await press(tester, 'Usar o cabo USB');
    await press(tester, 'Manter como está');
    await press(tester, 'Manter como está');
    expect(find.text('Mudar as medidas'), findsOneWidget);
    expect(find.text('Medir a sala'), findsNothing);
  });

  testWidgets('se a ligação cair, oferece ligar de novo', (tester) async {
    final service = FakeService(configured: true);
    await open(tester, service);
    await press(tester, 'Usar o cabo USB');
    service.drop();
    await tester.pumpAndSettle();
    expect(find.text('A ligação ao recetor caiu'), findsOneWidget);
    await press(tester, 'Ligar de novo');
    expect(find.text('A ligação ao recetor caiu'), findsNothing);
  });

  testWidgets('cabe num ecrã pequeno com letras grandes', (tester) async {
    final service = FakeService(configured: true);
    await open(tester, service);
    tester.view.physicalSize = const Size(320, 600);
    tester.platformDispatcher.textScaleFactorTestValue = 1.6;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    await tester.pumpAndSettle();
    await press(tester, 'Usar o cabo USB');
    for (final step in SetupStep.values.skip(SetupStep.wifi.index)) {
      await tester.tap(find.byTooltip('Ver todos os passos'));
      await tester.pumpAndSettle();
      await press(tester, '${step.index + 1}. ${step.title}');
      expect(find.textContaining('Passo ${step.index + 1} de'), findsOneWidget);
    }
    expect(tester.takeException(), isNull);
  });

  testWidgets('os modelos vêm da API e o que está em uso fica marcado', (
    tester,
  ) async {
    final service = FakeService(configured: true);
    final server = FakeServer()
      ..models = {
        'global_v1': [1, 2, 3],
        'quatro_salas_v2': List.filled(40, 7),
      };
    await open(tester, service, server: server);
    await press(tester, 'Usar o cabo USB');
    await tester.tap(find.byTooltip('Ver todos os passos'));
    await tester.pumpAndSettle();
    await press(tester, '7. Modelo');

    expect(find.text('Modelos no servidor'), findsOneWidget);
    expect(find.text('Atualizar o firmware'), findsNothing);
    // O mais recente primeiro; o que está no recetor diz "Em uso".
    final names = tester
        .widgetList<Text>(find.textContaining(RegExp(r'^(global|quatro)')))
        .map((text) => text.data)
        .toList();
    expect(names, ['global_v1', 'quatro_salas_v2', 'global_v1']);
    expect(find.text('Em uso'), findsOneWidget);
    expect(find.textContaining('Treinado em 2 salas'), findsNWidgets(2));

    // Tocar no que já está em uso não faz nada.
    await press(tester, 'global_v1');
    expect(find.text('Instalar global_v1?'), findsNothing);
    await press(tester, 'quatro_salas_v2');
    await press(tester, 'Instalar');
    expect(service.sent, ['model 40']);
  });

  Future<void> openModelStep(WidgetTester tester) async {
    await press(tester, 'Usar o cabo USB');
    await tester.tap(find.byTooltip('Ver todos os passos'));
    await tester.pumpAndSettle();
    await press(tester, '7. Modelo');
  }

  testWidgets('com a sala medida, sugere o modelo da sala mais parecida', (
    tester,
  ) async {
    await const RoomDrafts().save(deviceId, describedRoom());
    final service = FakeService(configured: true);
    final server = FakeServer()
      ..models = {
        'global_v1': [1, 2, 3],
        'sala_hugo_v2': List.filled(30, 5),
      };
    server.recommendation = {
      'width_m': 5.0,
      'depth_m': 4.0,
      'area_m2': 20.0,
      'basis': 'similar_room',
      'room': 'room_hugo',
      'max_size_difference': 0.223,
      'max_false_alarms_per_hour': 10.0,
      'training_rooms': [
        {
          'room': 'room_hugo',
          'kind': 'living_room',
          'width_m': 5.0,
          'depth_m': 4.5,
          'area_m2': 22.5,
          'size_difference': 0.118,
          'similar': true,
        },
      ],
      'model': {
        ...server.model('sala_hugo_v2', index: 1),
        'result': {
          'room': 'room_hugo',
          'fall_recall': 0.933,
          'false_alarms_per_hour': 7.81,
        },
      },
      'alternatives': <Object>[],
    };
    await open(tester, service, server: server);
    await openModelStep(tester);

    expect(find.text('Sugerido para esta sala'), findsOneWidget);
    expect(server.recommendedFor?['size'], [5, 4]);
    expect(
      find.textContaining('detetou 93 % das quedas, com 7,8 falsos alarmes'),
      findsOneWidget,
    );
    expect(
      find.textContaining(
        'numa sala de estar de 5 × 4,5 m, parecida com esta (5 × 4 m)',
      ),
      findsOneWidget,
    );
    // A sugestão vem antes da lista, onde o mesmo modelo também aparece.
    await tester.tap(find.text('sala_hugo_v2').first);
    await tester.pumpAndSettle();
    await press(tester, 'Instalar');
    expect(service.sent, ['model 30']);
  });

  testWidgets('sem a sala medida, pede para a medir antes de sugerir', (
    tester,
  ) async {
    final service = FakeService(configured: true);
    final server = FakeServer()
      ..models = {
        'global_v1': [1, 2, 3],
      };
    await open(tester, service, server: server);
    await openModelStep(tester);
    expect(
      find.textContaining('Meça a sala para a app sugerir'),
      findsOneWidget,
    );
    expect(server.recommendedFor, isNull);
    await press(tester, 'Medir a sala');
    expect(find.textContaining('Passo 6 de 8'), findsOneWidget);
  });

  testWidgets('sem sala parecida, explica que sugere o modelo geral', (
    tester,
  ) async {
    await const RoomDrafts().save(deviceId, describedRoom());
    final service = FakeService(configured: true);
    final server = FakeServer()
      ..models = {
        'geral_v3': [1, 2, 3, 4],
      };
    server.recommendation = {
      'width_m': 5.0,
      'depth_m': 4.0,
      'basis': 'general',
      'room': null,
      'training_rooms': <Object>[],
      'model': {
        ...server.model('geral_v3'),
        'result': {
          'room': null,
          'fall_recall': 0.72,
          'false_alarms_per_hour': 4.5,
        },
      },
      'alternatives': <Object>[],
    };
    await open(tester, service, server: server);
    await openModelStep(tester);
    expect(
      find.textContaining('Nenhuma sala onde treinámos tem medidas parecidas'),
      findsOneWidget,
    );
    expect(find.textContaining('detetou 72 % das quedas'), findsOneWidget);
  });

  testWidgets('uma API que ainda não sugere modelos mostra só a lista', (
    tester,
  ) async {
    await const RoomDrafts().save(deviceId, describedRoom());
    final service = FakeService(configured: true);
    final server = FakeServer()
      ..models = {
        'global_v1': [1, 2, 3],
      };
    await open(tester, service, server: server);
    await openModelStep(tester);
    expect(find.textContaining('ainda não sugere modelos'), findsOneWidget);
    expect(find.text('Modelos no servidor'), findsOneWidget);
  });

  testWidgets('na demonstração não há modelos para instalar', (tester) async {
    final service = FakeService(configured: true);
    await open(tester, service);
    await press(tester, 'Usar o cabo USB');
    await tester.tap(find.byTooltip('Ver todos os passos'));
    await tester.pumpAndSettle();
    await press(tester, '7. Modelo');
    expect(find.textContaining('não há servidor'), findsOneWidget);
  });

  testWidgets('sair a meio pede confirmação', (tester) async {
    final service = FakeService();
    await open(tester, service);
    await press(tester, 'Usar o cabo USB');
    await tester.tap(find.byTooltip('Sair da configuração'));
    await tester.pumpAndSettle();
    expect(find.textContaining('ainda não está configurado'), findsOneWidget);
    await press(tester, 'Ficar');
    expect(find.textContaining('Passo 3 de 8'), findsOneWidget);
    await tester.tap(find.byTooltip('Sair da configuração'));
    await tester.pumpAndSettle();
    await press(tester, 'Sair');
    expect(find.text('abrir'), findsOneWidget);
  });

  testWidgets('configurar outro recetor limpa o que era do primeiro', (
    tester,
  ) async {
    final service = FakeService(configured: true);
    await open(tester, service);
    await press(tester, 'Usar o cabo USB');
    await write(tester, 'Palavra-passe', 'segredo123');
    await tester.tap(find.byTooltip('Ver todos os passos'));
    await tester.pumpAndSettle();
    await press(tester, 'Configurar outro recetor');
    expect(find.textContaining('Passo 1 de 8'), findsOneWidget);
    service.configured = false;
    await press(tester, 'Usar o cabo USB');
    expect(find.text('segredo123'), findsNothing);
  });

  group('código da etiqueta', () {
    String type(String text) => const LabelCodeFormatter()
        .formatEditUpdate(
          TextEditingValue.empty,
          TextEditingValue(
            text: text,
            selection: TextSelection.collapsed(offset: text.length),
          ),
        )
        .text;

    test('agrupa, aceita maiúsculas e corta o que sobra', () {
      expect(type('0A1B2c3'), '0a1b 2c3');
      expect(type('root'), 'root');
      expect(type('0a-1b 2c_3d'), '0a1b 2c3d');
      expect(
        type('0123456789abcdef01234567ffff'),
        '0123 4567 89ab cdef 0123 4567',
      );
      expect(LabelCodeFormatter.clean(type('0A1B2c3')), '0a1b2c3');
    });

    test('o cursor fica depois da mesma letra', () {
      const formatter = LabelCodeFormatter();
      TextEditingValue at(String text, int offset) =>
          formatter.formatEditUpdate(
            TextEditingValue.empty,
            TextEditingValue(
              text: text,
              selection: TextSelection.collapsed(offset: offset),
            ),
          );
      expect(at('01234', 5).selection.baseOffset, 6);
      expect(at('0123', 4).selection.baseOffset, 4);
      expect(at('', 0).selection.baseOffset, 0);
      // Escrita a meio: "0x" entre letras já escritas.
      expect(at('01a2 345', 3).selection.baseOffset, 3);
    });
  });
}
