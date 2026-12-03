import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:crypto/crypto.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:wisentry_mobile/services/provisioning_files.dart';
import 'package:wisentry_mobile/services/provisioning_protocol.dart';
import 'package:wisentry_mobile/services/usb_frame_codec.dart';

Uint8List hex(String text) => Uint8List.fromList([
  for (var i = 0; i < text.length; i += 2)
    int.parse(text.substring(i, i + 2), radix: 16),
]);

// Os mesmos vetores que o C e o Python verificam.
List<Map<String, dynamic>> vectors(String name) =>
    ((jsonDecode(File('../docs/$name').readAsStringSync())
                as Map<String, dynamic>)['vectors']
            as List)
        .cast<Map<String, dynamic>>();

ProvOp opNamed(String name) => ProvOp.values.firstWhere(
  (op) => op.name.toLowerCase() == name.replaceAll('_', '').toLowerCase(),
);

void main() {
  final messages = vectors('provisioning_golden_vectors.json');
  Map<String, dynamic> vector(String name) =>
      messages.firstWhere((item) => item['name'] == name);

  for (final message in messages) {
    test('codifica ${message['name']}', () {
      final request = ProvisioningProtocol.encodeRequest(
        opNamed(message['op'] as String),
        message['request_id'] as int,
        hex(message['payload'] as String),
      );
      expect(request, hex(message['request'] as String));
    });
  }

  test('acrescenta o aviso do código de testes', () {
    // root_hint de provisioning_spec.json.
    expect(
      withRootHint(hex('0102')),
      hex(
        '0102'
        '7a04726f6f74',
      ),
    );
  });

  test('codifica os campos da configuração', () {
    expect(
      ProvisioningProtocol.encodeTlvs(
        ProvisioningProtocol.configFields(ssid: 'Casa', password: 'segredo123'),
      ),
      hex(vector('set_config_wifi')['payload'] as String),
    );
    expect(
      ProvisioningProtocol.encodeTlvs(
        ProvisioningProtocol.configFields(
          roomId: 'sala-01',
          roomName: 'Sala de estar',
          heartbeatIntervalS: 300,
        ),
      ),
      hex(vector('set_config_room')['payload'] as String),
    );
    expect(ProvisioningProtocol.configFields(), isEmpty);
  });

  test('lê a identidade do recetor', () {
    final info = ProvisioningProtocol.decodeInfo(
      ProvisioningProtocol.decodeResponse(
        ProvOp.getInfo,
        1,
        hex(vector('get_info_configured_ble')['response'] as String),
      ),
    );
    expect(info.deviceId, 'wisentry-a0b1c2d3e4f5');
    expect(info.projectName, wisentryProjectName);
    expect(info.setupMode, isTrue);
    expect(info.configured, isTrue);
    expect(info.modelSource, ProvModelSource.builtIn);
    expect(info.maxMessage, 512);
    expect(info.wifiSsid, 'OldNet');
    expect(info.roomName, 'Old room');
  });

  test('recusa um dispositivo que não é WiSentry', () {
    expect(
      () => ProvisioningProtocol.decodeInfo(
        ProvisioningProtocol.encodeTlvs({
          ProvInfoField.protocolVersion.code: [2],
          ProvInfoField.deviceId.code: utf8.encode('outro-a0b1c2d3e4f5'),
        }),
      ),
      throwsFormatException,
    );
  });

  test('lê o estado da ligação', () {
    final status = ProvisioningProtocol.decodeStatus(
      ProvisioningProtocol.decodeResponse(
        ProvOp.getStatus,
        5,
        hex(vector('get_status_online')['response'] as String),
      ),
    );
    expect(status.state, ProvState.online);
    expect(status.state.inProgress, isFalse);
    expect(status.ipv4, '192.168.4.2');
    expect(status.rssi, -48);
    expect(status.wifiChannel, 36);
  });

  test('explica uma recusa em português', () {
    expect(
      () => ProvisioningProtocol.decodeResponse(
        ProvOp.setConfig,
        10,
        hex(vector('set_config_invalid_password')['response'] as String),
      ),
      throwsA(
        isA<ProvisioningException>()
            .having(
              (error) => error.field,
              'field',
              ProvConfigField.wifiPassword,
            )
            .having((error) => '$error', 'texto', contains('8 a 64')),
      ),
    );
    expect(
      () =>
          ProvisioningProtocol.decodeResponse(ProvOp.getInfo, 1, hex('810200')),
      throwsFormatException,
    );
  });

  test('recusa campos incompletos', () {
    expect(
      () => ProvisioningProtocol.parseTlvs(hex('0105ab')),
      throwsFormatException,
    );
  });

  test('cria o identificador ASCII da sala', () {
    expect(
      ProvisioningProtocol.roomIdFor(
        'Sala de estar, coração',
        'wisentry-a0b1c2d3e4f5',
      ),
      'sala-de-estar-coracao',
    );
    expect(
      ProvisioningProtocol.roomIdFor('***', 'wisentry-a0b1c2d3e4f5'),
      'room-d3e4f5',
    );
  });

  group('tramas USB', () {
    for (final frame in vectors('protocol_golden_vectors.json')) {
      test('codifica e descodifica ${frame['name']}', () {
        final payload = hex(frame['payload'] as String);
        final encoded = hex(frame['frame'] as String);
        final type = encoded[3];
        expect(encodeUsbFrame(type, payload), encoded);
        final decoded = UsbFrameDecoder().feed(encoded);
        expect(decoded.single.type, type);
        expect(decoded.single.payload, payload);
      });
    }

    test('ignora texto, bytes soltos e tramas danificadas', () {
      final good = encodeUsbFrame(UsbFrameType.provisionResult, [1, 2, 3]);
      final broken = Uint8List.fromList(good)..[7] ^= 0xff;
      final stream = [
        ...utf8.encode('I (312) boot: '),
        0xc3,
        ...broken,
        0xc3,
        ...good,
        ...good,
      ];
      final decoder = UsbFrameDecoder();
      final frames = [
        for (final byte in stream) ...decoder.feed([byte]),
      ];
      expect(frames, hasLength(2));
      expect(frames.first.payload, [1, 2, 3]);
    });
  });

  group('ficheiros', () {
    Uint8List image({
      String project = wisentryProjectName,
      int chip = 0x17,
      int magic = 0xabcd5432,
    }) {
      final data = Uint8List(400);
      ByteData.sublistView(data)
        ..setUint8(0, 0xe9)
        ..setUint16(12, chip, Endian.little)
        ..setUint32(32, magic, Endian.little);
      data.setAll(48, utf8.encode('v1'));
      data.setAll(80, utf8.encode(project));
      return data;
    }

    test('aceita só o firmware deste projeto', () {
      expect(checkFirmwareFile(image()), 'v1');
      for (final bad in [
        Uint8List(0),
        Uint8List(400),
        image(project: 'wisentry_collector'),
        image(chip: 5),
        image(magic: 0),
      ]) {
        expect(() => checkFirmwareFile(bad), throwsFormatException);
      }
    });

    test('aceita só um modelo completo', () {
      final body = Uint8List(96);
      body.setAll(0, utf8.encode('WSMP'));
      ByteData.sublistView(body).setUint32(8, 128, Endian.little);
      final model = Uint8List.fromList([
        ...body,
        ...sha256.convert(body).bytes,
      ]);
      checkModelFile(model);
      for (final bad in [
        Uint8List(0),
        Uint8List.sublistView(model, 0, 127),
        Uint8List.fromList(model)..[40] = 1,
        Uint8List.fromList(model)..[0] = 0,
      ]) {
        expect(() => checkModelFile(bad), throwsFormatException);
      }
    });

    test('aceita o modelo incluído no firmware', () {
      checkModelFile(
        File(
          '../firmware/components/detector_app/model/default_model.wsm',
        ).readAsBytesSync(),
      );
    });
  });
}
