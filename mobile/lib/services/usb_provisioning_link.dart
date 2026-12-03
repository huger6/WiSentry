// Ligação ao recetor por cabo USB-C (OTG). A porta USB do ESP32-C5 é um dispositivo série
// normal; as mensagens seguem em tramas PROVISION (docs/protocol.md).

import 'dart:async';
import 'dart:typed_data';

import 'package:usb_serial/usb_serial.dart';

import 'provisioning_client.dart';
import 'usb_frame_codec.dart';

class UsbProvisioningLink implements ProvisioningLink {
  UsbProvisioningLink._(this._port) {
    _subscription = _port.inputStream?.listen(_onData, onDone: _onClosed);
  }

  static const _espressifVendorId = 0x303a;
  static const _usbSerialJtagProductId = 0x1001;

  final UsbPort _port;
  final UsbFrameDecoder _decoder = UsbFrameDecoder();
  StreamSubscription<Uint8List>? _subscription;
  Completer<Uint8List>? _pending;
  int _expectedOp = 0;
  int _expectedId = 0;

  /// Liga ao recetor que estiver no cabo. O Android pede permissão ao utilizador.
  static Future<UsbProvisioningLink> open() async {
    final devices = await UsbSerial.listDevices();
    final receivers = devices.where(
      (device) =>
          device.vid == _espressifVendorId &&
          device.pid == _usbSerialJtagProductId,
    );
    if (receivers.isEmpty) {
      throw StateError(
        'Não há nenhum recetor no cabo. Confirme que o cabo transmite dados e '
        'que o telemóvel suporta USB OTG.',
      );
    }
    final port = await receivers.first.create(UsbSerial.CDC);
    // DTR e RTS ficam como estão: mudá-los reinicia a placa.
    if (port == null || !await port.open()) {
      throw StateError('Não foi possível abrir a ligação por cabo.');
    }
    return UsbProvisioningLink._(port);
  }

  /// Liga ao recetor e, se estiver a detetar quedas, reinicia-o em configuração.
  static Future<UsbProvisioningLink> openInSetup({
    void Function(String message)? onMessage,
  }) async {
    var link = await open();
    try {
      final client = ProvisioningClient(link);
      if ((await client.info()).setupMode) return link;
      onMessage?.call('A reiniciar o recetor em modo de configuração…');
      await client.enterSetup();
    } catch (_) {
      await link.close();
      rethrow;
    }
    await link.close();
    final waited = Stopwatch()..start();
    while (waited.elapsed < const Duration(seconds: 30)) {
      await Future<void>.delayed(const Duration(seconds: 2));
      try {
        link = await open(); // A porta desaparece por momentos durante o reinício.
      } on Object {
        continue;
      }
      try {
        final info = await ProvisioningClient(
          link,
        ).info(timeout: const Duration(seconds: 2));
        if (info.setupMode) return link;
      } on Object {
        // Ainda a arrancar: tenta de novo.
      }
      await link.close();
    }
    throw StateError(
      'O recetor não voltou em modo de configuração. Desligue e volte a ligar o cabo.',
    );
  }

  @override
  int get maxMessage => 1024;

  @override
  bool get canRepeat => true;

  @override
  Future<Uint8List> exchange(Uint8List request, Duration timeout) async {
    final pending = Completer<Uint8List>();
    _pending = pending;
    _expectedOp = request[0] | 0x80;
    _expectedId = request[1];
    try {
      await _port.write(encodeUsbFrame(UsbFrameType.provision, request));
      return await pending.future.timeout(timeout);
    } finally {
      _pending = null;
    }
  }

  void _onData(Uint8List data) {
    for (final frame in _decoder.feed(data)) {
      final pending = _pending;
      // Uma resposta atrasada a um pedido anterior é ignorada.
      if (frame.type == UsbFrameType.provisionResult &&
          frame.payload.length >= 3 &&
          frame.payload[0] == _expectedOp &&
          frame.payload[1] == _expectedId &&
          pending != null &&
          !pending.isCompleted) {
        pending.complete(frame.payload);
      }
    }
  }

  void _onClosed() {
    final pending = _pending;
    if (pending != null && !pending.isCompleted) {
      pending.completeError(StateError('O cabo foi desligado.'));
    }
  }

  @override
  Future<void> close() async {
    await _subscription?.cancel();
    _subscription = null;
    await _port.close();
  }
}
