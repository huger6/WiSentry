// Verifica os ficheiros antes de os enviar, para não gastar minutos com um ficheiro errado.
// O recetor volta a verificar tudo.

import 'dart:convert';
import 'dart:typed_data';

import 'package:crypto/crypto.dart';

const wisentryProjectName = 'wisentry_detector_ble';
const _esp32c5ChipId = 0x17;
const _descriptionOffset = 32;
const _descriptionMagic = 0xabcd5432;

/// Versão de uma imagem de firmware deste projeto. Lança [FormatException].
String checkFirmwareFile(Uint8List data) {
  if (data.length < _descriptionOffset + 256 || data[0] != 0xe9) {
    throw const FormatException(
      'Este ficheiro não é um firmware ESP32 (.bin).',
    );
  }
  final view = ByteData.sublistView(data);
  if (view.getUint16(12, Endian.little) != _esp32c5ChipId) {
    throw const FormatException('Este firmware não é para o ESP32-C5.');
  }
  if (view.getUint32(_descriptionOffset, Endian.little) != _descriptionMagic) {
    throw const FormatException(
      'Este ficheiro não é a aplicação. Use wisentry_detector_ble.bin.',
    );
  }
  final project = _text(data, _descriptionOffset + 48);
  if (project != wisentryProjectName) {
    throw FormatException(
      'Este firmware é "$project". O recetor só aceita "$wisentryProjectName".',
    );
  }
  return _text(data, _descriptionOffset + 16);
}

/// Confirma o cabeçalho e o SHA-256 final de um modelo. Lança [FormatException].
void checkModelFile(Uint8List data) {
  if (data.length < 64 || ascii.decode(data.sublist(0, 4), allowInvalid: true) != 'WSMP') {
    throw const FormatException('Este ficheiro não é um modelo (.wsm).');
  }
  final body = Uint8List.sublistView(data, 0, data.length - 32);
  final digest = sha256.convert(body).bytes;
  final size = ByteData.sublistView(data).getUint32(8, Endian.little);
  var same = size == data.length;
  for (var i = 0; i < digest.length; i++) {
    same = same && digest[i] == data[body.length + i];
  }
  if (!same) {
    throw const FormatException('Este modelo está danificado ou incompleto.');
  }
}

String _text(Uint8List data, int offset) {
  final bytes = data.sublist(offset, offset + 32);
  final end = bytes.indexOf(0);
  return utf8.decode(
    end < 0 ? bytes : bytes.sublist(0, end),
    allowMalformed: true,
  );
}
