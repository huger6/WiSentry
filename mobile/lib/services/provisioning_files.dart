// Verifica um modelo antes de o enviar, para não gastar tempo com um ficheiro errado. O
// recetor volta a verificar tudo. Os firmwares instalam-se com tools/provision.py.

import 'dart:convert';
import 'dart:typed_data';

import 'package:crypto/crypto.dart';

/// O único firmware com a configuração pela app.
const wisentryProjectName = 'wisentry_detector_ble';

/// Confirma o cabeçalho e o SHA-256 final de um modelo. Lança [FormatException].
void checkModelFile(Uint8List data) {
  if (data.length < 64 ||
      ascii.decode(data.sublist(0, 4), allowInvalid: true) != 'WSMP') {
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
