// Pedidos de configuração sobre qualquer ligação ao recetor (BLE ou cabo USB).

import 'dart:async';
import 'dart:convert';
import 'dart:math';
import 'dart:typed_data';

import 'package:crypto/crypto.dart';

import 'provisioning_protocol.dart';

/// Prova à API que o utilizador conhece o código da etiqueta, sem lho revelar
/// (docs/backend_api.md).
String labelProof(String deviceId, String labelCode) => sha256
    .convert(utf8.encode('wisentry-label-v1:$deviceId:$labelCode'))
    .toString();

/// Ligação que troca uma mensagem pela respetiva resposta.
abstract interface class ProvisioningLink {
  /// Maior pedido que cabe numa mensagem desta ligação.
  int get maxMessage;

  /// Um pedido sem resposta pode ser repetido. Na sessão BLE cifrada não pode:
  /// uma mensagem perdida desacerta a cifra e é preciso ligar de novo.
  bool get canRepeat;

  Future<Uint8List> exchange(Uint8List request, Duration timeout);

  Future<void> close();
}

class ProvisioningClient {
  ProvisioningClient(
    this.link, {
    this.busyWait = const Duration(seconds: 45),
    this.busyPause = const Duration(milliseconds: 500),
  });

  final ProvisioningLink link;

  /// Quanto tempo insistir enquanto o recetor responde que está ocupado.
  final Duration busyWait;
  final Duration busyPause;

  int _lastId = 0;

  // Repetir estes pedidos não muda nada no recetor.
  static const _repeatable = {
    ProvOp.getInfo,
    ProvOp.getStatus,
    ProvOp.setConfig,
    ProvOp.uploadBegin,
    ProvOp.uploadChunk,
    ProvOp.enterSetup,
    ProvOp.getLabel,
  };

  Future<Uint8List> request(
    ProvOp op, {
    List<int> payload = const [],
    Duration timeout = const Duration(seconds: 10),
  }) async {
    _lastId = _lastId % 255 + 1;
    final id = _lastId;
    final message = ProvisioningProtocol.encodeRequest(op, id, payload);
    var lost = link.canRepeat && _repeatable.contains(op) ? 2 : 0;
    final waited = Stopwatch()..start();
    while (true) {
      try {
        final response = await link.exchange(message, timeout);
        return ProvisioningProtocol.decodeResponse(op, id, response);
      } on TimeoutException {
        if (lost == 0) rethrow;
        lost--;
      } on ProvisioningException catch (error) {
        if (error.status != ProvStatus.busy || waited.elapsed > busyWait) {
          rethrow;
        }
        await Future<void>.delayed(busyPause);
      }
    }
  }

  Future<ProvInfo> info({
    Duration timeout = const Duration(seconds: 10),
  }) async => ProvisioningProtocol.decodeInfo(
    await request(ProvOp.getInfo, timeout: timeout),
  );

  Future<ProvLinkStatus> status() async =>
      ProvisioningProtocol.decodeStatus(await request(ProvOp.getStatus));

  /// Envia cada campo na sua mensagem, para caber em pacotes BLE pequenos.
  Future<void> setConfig(Map<int, List<int>> fields) async {
    for (final entry in fields.entries) {
      await request(
        ProvOp.setConfig,
        payload: ProvisioningProtocol.encodeTlvs({entry.key: entry.value}),
      );
    }
  }

  Future<void> commit() => request(ProvOp.commitConfig);

  /// Espera pelo fim do teste da ligação e devolve o último estado.
  Future<ProvLinkStatus> waitCommit({
    Duration timeout = const Duration(seconds: 90),
    Duration pause = const Duration(seconds: 1),
    void Function(ProvState state)? onState,
  }) async {
    final waited = Stopwatch()..start();
    ProvState? last;
    while (true) {
      final current = await status();
      if (current.state != last) onState?.call(current.state);
      last = current.state;
      if (!current.state.inProgress || waited.elapsed > timeout) return current;
      await Future<void>.delayed(pause);
    }
  }

  /// Envia um modelo ou firmware. Devolve o ID do modelo ou a versão do firmware.
  /// Enviar o mesmo ficheiro depois de uma falha continua onde parou.
  Future<String> upload(
    ProvUploadKind kind,
    Uint8List data, {
    void Function(int done, int total)? onProgress,
  }) async {
    final begin = BytesBuilder()
      ..addByte(kind.code)
      ..add(_u32(data.length))
      ..add(sha256.convert(data).bytes);
    final started = await request(
      ProvOp.uploadBegin,
      payload: begin.toBytes(),
      timeout: const Duration(seconds: 20),
    );
    final view = ByteData.sublistView(started);
    final size = min(
      view.getUint16(0, Endian.little),
      link.maxMessage - ProvisioningProtocol.chunkOverhead,
    );
    var offset = view.getUint32(2, Endian.little);
    while (offset < data.length) {
      final end = min(offset + size, data.length);
      Uint8List reply;
      try {
        reply = await request(
          ProvOp.uploadChunk,
          payload: [..._u32(offset), ...data.getRange(offset, end)],
        );
      } on ProvisioningException catch (error) {
        // O recetor diz em que ponto continuar.
        if (error.status != ProvStatus.badOffset) rethrow;
        reply = error.payload;
      }
      offset = ByteData.sublistView(reply).getUint32(0, Endian.little);
      onProgress?.call(offset, data.length);
    }
    final done = await request(
      ProvOp.uploadCommit,
      timeout: const Duration(seconds: 30),
    );
    return String.fromCharCodes(done.sublist(1, 1 + done.first));
  }

  Future<void> useDefaultModel() => request(ProvOp.useDefaultModel);

  Future<void> finish() => request(ProvOp.finish);

  Future<void> enterSetup() => request(ProvOp.enterSetup);

  /// Código da etiqueta. O recetor só o dá pelo cabo, ou com o código de testes.
  Future<String> labelCode() async =>
      ascii.decode(await request(ProvOp.getLabel));

  static List<int> _u32(int value) => [
    for (var shift = 0; shift < 32; shift += 8) (value >> shift) & 0xff,
  ];
}
