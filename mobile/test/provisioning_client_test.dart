import 'dart:async';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:wisentry_mobile/services/provisioning_client.dart';
import 'package:wisentry_mobile/services/provisioning_protocol.dart';

/// Recetor simulado: guarda o que recebe e responde como o firmware.
class FakeLink implements ProvisioningLink {
  FakeLink({this.maxMessage = 512, this.canRepeat = true});

  @override
  final int maxMessage;

  @override
  final bool canRepeat;

  final List<Uint8List> requests = [];
  final List<int> received = [];
  int maxChunk = 506;
  int size = 0;

  /// Ponto de partida que o recetor anuncia, se não for o real.
  int? beginOffset;

  /// Respostas a dar antes da normal: um estado, ou nulo para não responder.
  final List<ProvStatus?> first = [];

  @override
  Future<Uint8List> exchange(Uint8List request, Duration timeout) async {
    requests.add(request);
    if (first.isNotEmpty) {
      final status = first.removeAt(0);
      if (status == null) throw TimeoutException('sem resposta');
      if (status != ProvStatus.ok) return answer(request, [], status);
    }
    final view = ByteData.sublistView(request);
    if (request[0] == ProvOp.uploadBegin.code) {
      size = view.getUint32(3, Endian.little);
      final reply = ByteData(6)
        ..setUint16(0, maxChunk, Endian.little)
        ..setUint32(2, beginOffset ?? received.length, Endian.little);
      return answer(request, reply.buffer.asUint8List());
    }
    if (request[0] == ProvOp.uploadChunk.code) {
      expect(request.length, lessThanOrEqualTo(maxMessage));
      final offset = view.getUint32(2, Endian.little);
      final wrong = offset != received.length;
      if (!wrong) received.addAll(request.sublist(6));
      final reply = ByteData(4)..setUint32(0, received.length, Endian.little);
      return answer(
        request,
        reply.buffer.asUint8List(),
        wrong ? ProvStatus.badOffset : ProvStatus.ok,
      );
    }
    if (request[0] == ProvOp.uploadCommit.code) {
      expect(received.length, size);
      return answer(request, [2, 0x76, 0x32]);
    }
    if (request[0] == ProvOp.getLabel.code) {
      return answer(request, '0123456789abcdef01234567'.codeUnits);
    }
    return answer(request, []);
  }

  Uint8List answer(
    Uint8List request,
    List<int> payload, [
    ProvStatus status = ProvStatus.ok,
  ]) => Uint8List.fromList([
    request[0] | 0x80,
    request[1],
    status.code,
    ...payload,
  ]);

  @override
  Future<void> close() async {}
}

void main() {
  test('lê o código da etiqueta pelo cabo e calcula a prova da API', () async {
    final code = await ProvisioningClient(FakeLink()).labelCode();
    expect(code, '0123456789abcdef01234567');
    // O mesmo valor que a API espera (tests/test_backend_devices.py).
    expect(
      labelProof('wisentry-a0b1c2d3e4f5', code),
      '5b634e932045a20789442f417969ed9423bc3fdb915bf6302c1039d80e04ab73',
    );
  });

  final data = Uint8List.fromList(
    List.generate(2000, (i) => (7 * i + i ~/ 251) % 256),
  );

  for (final maxMessage in [182, 512, 1024]) {
    test('envia um ficheiro em mensagens de $maxMessage bytes', () async {
      final link = FakeLink(maxMessage: maxMessage)..maxChunk = maxMessage - 6;
      final progress = <int>[];
      final version = await ProvisioningClient(link).upload(
        ProvUploadKind.firmware,
        data,
        onProgress: (done, total) => progress.add(done),
      );
      expect(version, 'v2');
      expect(link.received, data);
      expect(progress.last, data.length);
    });
  }

  test('continua um envio interrompido', () async {
    final link = FakeLink()..received.addAll(data.sublist(0, 700));
    await ProvisioningClient(link).upload(ProvUploadKind.model, data);
    expect(link.received, data);
    expect(
      link.requests.where((r) => r[0] == ProvOp.uploadChunk.code),
      hasLength(3),
    );
  });

  test('recomeça no ponto que o recetor indica', () async {
    final link = FakeLink()
      ..received.addAll(data.sublist(0, 506))
      ..beginOffset = 0;
    await ProvisioningClient(link).upload(ProvUploadKind.model, data);
    expect(link.received, data);
  });

  test('repete por cabo um pedido sem resposta', () async {
    final link = FakeLink()..first.addAll([null, null]);
    await ProvisioningClient(link).enterSetup();
    expect(link.requests, hasLength(3));
    expect(link.requests.first, link.requests.last);
  });

  test('não repete por BLE nem repete o que muda o recetor', () async {
    final ble = FakeLink(canRepeat: false)..first.add(null);
    await expectLater(
      ProvisioningClient(ble).enterSetup(),
      throwsA(isA<TimeoutException>()),
    );
    expect(ble.requests, hasLength(1));
    final usb = FakeLink()..first.add(null);
    await expectLater(
      ProvisioningClient(usb).finish(),
      throwsA(isA<TimeoutException>()),
    );
    expect(usb.requests, hasLength(1));
  });

  test('espera por um recetor ocupado', () async {
    final link = FakeLink()..first.addAll([ProvStatus.busy, ProvStatus.busy]);
    await ProvisioningClient(link, busyPause: Duration.zero).commit();
    expect(link.requests, hasLength(3));
  });

  test('desiste de um recetor que fica ocupado', () async {
    final link = FakeLink()..first.addAll(List.filled(5, ProvStatus.busy));
    await expectLater(
      ProvisioningClient(
        link,
        busyWait: Duration.zero,
        busyPause: Duration.zero,
      ).commit(),
      throwsA(
        isA<ProvisioningException>().having(
          (error) => error.status,
          'status',
          ProvStatus.busy,
        ),
      ),
    );
  });

  test('envia cada campo na sua mensagem', () async {
    final link = FakeLink();
    await ProvisioningClient(link).setConfig(
      ProvisioningProtocol.configFields(ssid: 'Casa', password: 'segredo123'),
    );
    expect(link.requests, hasLength(2));
    expect(link.requests.first.sublist(2), [1, 4, 0x43, 0x61, 0x73, 0x61]);
  });
}
