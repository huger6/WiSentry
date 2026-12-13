// Tramas do protocolo USB do recetor (docs/protocol.md), com o necessário para a
// configuração: codificar PROVISION e encontrar PROVISION_RESULT no meio do resto.

import 'dart:typed_data';

class UsbFrame {
  const UsbFrame(this.type, this.payload);

  final int type;
  final Uint8List payload;
}

abstract final class UsbFrameType {
  static const provision = 9;
  static const provisionResult = 10;
}

const _sync0 = 0xc3;
const _sync1 = 0x5a;
const _version = 2;
const _maxPayload = 1024;
const _overhead = 10;
const _lastType = UsbFrameType.provisionResult;

/// CRC-32/ISO-HDLC, o mesmo do firmware.
int usbCrc32(Iterable<int> data) {
  var crc = 0xffffffff;
  for (final byte in data) {
    crc ^= byte;
    for (var bit = 0; bit < 8; bit++) {
      crc = crc.isOdd ? (crc >> 1) ^ 0xedb88320 : crc >> 1;
    }
  }
  return crc ^ 0xffffffff;
}

Uint8List encodeUsbFrame(int type, List<int> payload) {
  if (payload.length > _maxPayload) {
    throw ArgumentError.value(payload.length, 'payload', 'Trama demasiado longa.');
  }
  final body = [
    _version,
    type,
    payload.length & 0xff,
    payload.length >> 8,
    ...payload,
  ];
  final crc = usbCrc32(body);
  return Uint8List.fromList([
    _sync0,
    _sync1,
    ...body,
    for (var shift = 0; shift < 32; shift += 8) (crc >> shift) & 0xff,
  ]);
}

/// Descodificador incremental: ignora texto do arranque e tramas danificadas.
class UsbFrameDecoder {
  final List<int> _buffer = [];

  List<UsbFrame> feed(List<int> data) {
    final frames = <UsbFrame>[];
    _buffer.addAll(data);
    while (true) {
      _dropUntilSync();
      if (_buffer.length < 6) return frames;
      final length = _buffer[4] | _buffer[5] << 8;
      if (length > _maxPayload) {
        _buffer.removeAt(0);
        continue;
      }
      final size = length + _overhead;
      if (_buffer.length < size) return frames;
      var expected = 0;
      for (var i = 3; i >= 0; i--) {
        expected = expected << 8 | _buffer[size - 4 + i];
      }
      if (usbCrc32(_buffer.getRange(2, size - 4)) != expected) {
        _buffer.removeAt(0);
        continue;
      }
      final type = _buffer[3];
      if (_buffer[2] == _version && type >= 1 && type <= _lastType) {
        frames.add(
          UsbFrame(type, Uint8List.fromList(_buffer.sublist(6, size - 4))),
        );
      }
      _buffer.removeRange(0, size);
    }
  }

  void _dropUntilSync() {
    var start = 0;
    while (start + 1 < _buffer.length &&
        !(_buffer[start] == _sync0 && _buffer[start + 1] == _sync1)) {
      start++;
    }
    // Um último byte de sincronismo pode ser o início da próxima trama.
    if (start + 1 == _buffer.length && _buffer[start] != _sync0) start++;
    if (start > 0) _buffer.removeRange(0, start);
  }
}
