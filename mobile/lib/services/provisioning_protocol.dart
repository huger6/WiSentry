// Mensagens de configuração do recetor (docs/provisioning.md). Os números vêm de
// provisioning_spec.json e tests/test_provisioning.py confirma que coincidem.

import 'dart:convert';
import 'dart:typed_data';

/// Código para testes, aceite só por firmware compilado para isso.
const rootCode = 'root';

/// Acrescenta a uma mensagem da sessão o aviso de que se usa [rootCode]. É um campo que um
/// firmware normal ignora.
Uint8List withRootHint(Uint8List message) {
  final code = ascii.encode(rootCode);
  return Uint8List.fromList([...message, 0x7a, code.length, ...code]);
}

enum ProvOp {
  getInfo(1),
  getStatus(2),
  setConfig(3),
  commitConfig(4),
  uploadBegin(5),
  uploadChunk(6),
  uploadCommit(7),
  uploadAbort(8),
  useDefaultModel(9),
  finish(10),
  factoryReset(11),
  enterSetup(12),
  getLabel(13);

  const ProvOp(this.code);
  final int code;
}

enum ProvStatus {
  ok(0),
  unknownOp(1),
  badRequest(2),
  invalidField(3),
  busy(4),
  notAllowed(5),
  storageError(6),
  badOffset(7),
  badHash(8),
  badPackage(9),
  incompatible(10),
  tooLarge(11),
  setupRequired(12);

  const ProvStatus(this.code);
  final int code;

  static ProvStatus? fromCode(int code) {
    for (final status in values) {
      if (status.code == code) return status;
    }
    return null;
  }
}

enum ProvConfigField {
  wifiSsid(1),
  wifiPassword(2),
  backendUrl(3),
  deviceToken(4),
  roomId(5),
  roomName(6),
  heartbeatInterval(7);

  const ProvConfigField(this.code);
  final int code;
}

enum ProvInfoField {
  protocolVersion(1),
  deviceId(2),
  firmwareVersion(3),
  configured(4),
  modelId(5),
  modelSource(6),
  modelHash(7),
  maxMessage(8),
  maxModelSize(9),
  roomId(10),
  wifiSsid(11),
  backendUrl(12),
  projectName(13),
  maxFirmwareSize(14),
  setupMode(15),
  roomName(16);

  const ProvInfoField(this.code);
  final int code;
}

enum ProvStatusField {
  state(1),
  wifiError(2),
  ipv4(3),
  rssi(4),
  wifiChannel(5),
  backendHttpStatus(6),
  backendError(7),
  uploadKind(8),
  uploadOffset(9),
  uploadSize(10);

  const ProvStatusField(this.code);
  final int code;
}

enum ProvState {
  unconfigured(0),
  configured(1),
  wifiConnecting(2),
  wifiFailed(3),
  wifiConnected(4),
  backendChecking(5),
  backendFailed(6),
  online(7),
  detecting(8),
  saveFailed(9),
  localOnly(10);

  const ProvState(this.code);
  final int code;

  /// O recetor ainda está a testar a ligação.
  bool get inProgress =>
      this == wifiConnecting ||
      this == wifiConnected ||
      this == backendChecking;
}

enum ProvWifiError {
  none(0),
  notFound(1),
  authFailed(2),
  assocFailed(3),
  dhcpTimeout(4),
  disconnected(5);

  const ProvWifiError(this.code);
  final int code;
}

enum ProvBackendError {
  none(0),
  dns(1),
  connect(2),
  tls(3),
  timeout(4),
  httpStatus(5),
  other(6);

  const ProvBackendError(this.code);
  final int code;
}

enum ProvUploadKind {
  model(1),
  firmware(2);

  const ProvUploadKind(this.code);
  final int code;
}

enum ProvModelSource {
  none(0),
  builtIn(1),
  uploaded(2);

  const ProvModelSource(this.code);
  final int code;
}

/// O recetor recusou um pedido.
class ProvisioningException implements Exception {
  const ProvisioningException(this.op, this.status, this.payload);

  final ProvOp op;
  final ProvStatus? status;
  final Uint8List payload;

  /// Campo inválido indicado por SET_CONFIG ou COMMIT_CONFIG.
  ProvConfigField? get field {
    if (status != ProvStatus.invalidField || payload.isEmpty) return null;
    for (final field in ProvConfigField.values) {
      if (field.code == payload.first) return field;
    }
    return null;
  }

  @override
  String toString() => switch (status) {
    ProvStatus.invalidField => switch (field) {
      ProvConfigField.wifiSsid => 'O nome da rede Wi-Fi não é válido.',
      ProvConfigField.wifiPassword =>
        'A palavra-passe Wi-Fi tem de ter 8 a 64 caracteres.',
      ProvConfigField.backendUrl =>
        'O endereço da API não é válido. Tem de começar por https:// e não '
            'pode terminar em /.',
      ProvConfigField.deviceToken =>
        'O token do dispositivo está em falta ou não é válido.',
      ProvConfigField.roomId ||
      ProvConfigField.roomName => 'O nome da sala não é válido.',
      _ => 'Um dos campos não é válido.',
    },
    ProvStatus.busy =>
      'O recetor está ocupado. Tente de novo dentro de momentos.',
    ProvStatus.storageError => 'O recetor não conseguiu gravar os dados.',
    ProvStatus.badHash => 'O ficheiro chegou danificado. Envie-o de novo.',
    ProvStatus.badPackage => 'O recetor recusou o ficheiro: não é válido.',
    ProvStatus.incompatible =>
      'O ficheiro é válido, mas não serve para este recetor.',
    ProvStatus.tooLarge => 'O ficheiro é demasiado grande para o recetor.',
    ProvStatus.setupRequired => 'O recetor não está em modo de configuração.',
    ProvStatus.unknownOp =>
      'O firmware deste recetor não conhece este pedido. Atualize-o.',
    _ => 'O recetor recusou o pedido (${status?.name ?? 'erro desconhecido'}).',
  };
}

/// Identidade e estado do recetor (GET_INFO).
class ProvInfo {
  const ProvInfo({
    required this.protocolVersion,
    required this.deviceId,
    required this.projectName,
    required this.firmwareVersion,
    required this.setupMode,
    required this.configured,
    required this.modelId,
    required this.modelSource,
    required this.maxMessage,
    required this.maxModelSize,
    required this.maxFirmwareSize,
    required this.wifiSsid,
    required this.roomId,
    required this.roomName,
    required this.backendUrl,
  });

  final int protocolVersion;
  final String deviceId;
  final String projectName;
  final String firmwareVersion;
  final bool setupMode;
  final bool configured;
  final String modelId;
  final ProvModelSource modelSource;
  final int maxMessage;
  final int maxModelSize;
  final int maxFirmwareSize;
  final String wifiSsid;
  final String roomId;
  final String roomName;
  final String backendUrl;
}

/// Progresso da ligação e do envio de ficheiros (GET_STATUS).
class ProvLinkStatus {
  const ProvLinkStatus({
    required this.state,
    required this.wifiError,
    required this.backendHttpStatus,
    required this.backendError,
    this.ipv4,
    this.rssi,
    this.wifiChannel,
  });

  final ProvState state;
  final ProvWifiError wifiError;
  final int backendHttpStatus;
  final ProvBackendError backendError;
  final String? ipv4;
  final int? rssi;
  final int? wifiChannel;
}

abstract final class ProvisioningProtocol {
  static const version = 2;
  static const chunkOverhead = 6;
  static const labelCodeLength = 24;
  static const commitSkipTest = 1;
  static const factoryResetGuard = 'RSET';

  static Uint8List encodeRequest(
    ProvOp op,
    int requestId, [
    List<int> payload = const [],
  ]) => Uint8List.fromList([op.code, requestId, ...payload]);

  /// Devolve o conteúdo de uma resposta com sucesso.
  static Uint8List decodeResponse(
    ProvOp op,
    int requestId,
    Uint8List response,
  ) {
    if (response.length < 3 ||
        response[0] != (op.code | 0x80) ||
        response[1] != requestId) {
      throw const FormatException('O recetor deu uma resposta inesperada.');
    }
    final payload = Uint8List.sublistView(response, 3);
    if (response[2] != ProvStatus.ok.code) {
      throw ProvisioningException(
        op,
        ProvStatus.fromCode(response[2]),
        payload,
      );
    }
    return payload;
  }

  static Uint8List encodeTlvs(Map<int, List<int>> fields) {
    final out = BytesBuilder();
    fields.forEach((type, value) {
      if (value.length > 255) {
        throw ArgumentError.value(type, 'type', 'Campo com mais de 255 bytes.');
      }
      out
        ..addByte(type)
        ..addByte(value.length)
        ..add(value);
    });
    return out.toBytes();
  }

  static Map<int, Uint8List> parseTlvs(Uint8List data) {
    final fields = <int, Uint8List>{};
    var offset = 0;
    while (offset < data.length) {
      if (data.length - offset < 2 ||
          data.length - offset - 2 < data[offset + 1]) {
        throw const FormatException('Campo incompleto na resposta.');
      }
      final size = data[offset + 1];
      fields[data[offset]] = Uint8List.sublistView(
        data,
        offset + 2,
        offset + 2 + size,
      );
      offset += 2 + size;
    }
    return fields;
  }

  /// Campos de SET_CONFIG. Um valor nulo mantém o que o recetor já tem.
  static Map<int, List<int>> configFields({
    String? ssid,
    String? password,
    String? backendUrl,
    String? deviceToken,
    String? roomId,
    String? roomName,
    int? heartbeatIntervalS,
  }) {
    final texts = {
      ProvConfigField.wifiSsid: ssid,
      ProvConfigField.wifiPassword: password,
      ProvConfigField.backendUrl: backendUrl,
      ProvConfigField.deviceToken: deviceToken,
      ProvConfigField.roomId: roomId,
      ProvConfigField.roomName: roomName,
    };
    return {
      for (final entry in texts.entries)
        if (entry.value case final value?) entry.key.code: utf8.encode(value),
      if (heartbeatIntervalS != null)
        ProvConfigField.heartbeatInterval.code: [
          heartbeatIntervalS & 0xff,
          heartbeatIntervalS >> 8,
        ],
    };
  }

  static ProvInfo decodeInfo(Uint8List payload) {
    final fields = parseTlvs(payload);
    String text(ProvInfoField field) =>
        utf8.decode(fields[field.code] ?? Uint8List(0), allowMalformed: true);
    int number(ProvInfoField field) => _unsigned(fields[field.code]);
    final deviceId = text(ProvInfoField.deviceId);
    if (number(ProvInfoField.protocolVersion) != version ||
        !RegExp(r'^wisentry-[0-9a-f]{12}$').hasMatch(deviceId)) {
      throw const FormatException(
        'Este dispositivo não é um recetor WiSentry compatível com a app.',
      );
    }
    return ProvInfo(
      protocolVersion: number(ProvInfoField.protocolVersion),
      deviceId: deviceId,
      projectName: text(ProvInfoField.projectName),
      firmwareVersion: text(ProvInfoField.firmwareVersion),
      setupMode: number(ProvInfoField.setupMode) == 1,
      configured: number(ProvInfoField.configured) == 1,
      modelId: text(ProvInfoField.modelId),
      modelSource: ProvModelSource.values.firstWhere(
        (source) => source.code == number(ProvInfoField.modelSource),
        orElse: () => ProvModelSource.none,
      ),
      maxMessage: number(ProvInfoField.maxMessage),
      maxModelSize: number(ProvInfoField.maxModelSize),
      maxFirmwareSize: number(ProvInfoField.maxFirmwareSize),
      wifiSsid: text(ProvInfoField.wifiSsid),
      roomId: text(ProvInfoField.roomId),
      roomName: text(ProvInfoField.roomName),
      backendUrl: text(ProvInfoField.backendUrl),
    );
  }

  static ProvLinkStatus decodeStatus(Uint8List payload) {
    final fields = parseTlvs(payload);
    int number(ProvStatusField field) => _unsigned(fields[field.code]);
    final rssi = fields[ProvStatusField.rssi.code];
    return ProvLinkStatus(
      state: ProvState.values.firstWhere(
        (state) => state.code == number(ProvStatusField.state),
        orElse: () => throw const FormatException(
          'O recetor indicou um estado desconhecido.',
        ),
      ),
      wifiError: ProvWifiError.values.firstWhere(
        (error) => error.code == number(ProvStatusField.wifiError),
        orElse: () => ProvWifiError.disconnected,
      ),
      backendHttpStatus: number(ProvStatusField.backendHttpStatus),
      backendError: ProvBackendError.values.firstWhere(
        (error) => error.code == number(ProvStatusField.backendError),
        orElse: () => ProvBackendError.other,
      ),
      ipv4: fields[ProvStatusField.ipv4.code]?.join('.'),
      rssi: rssi == null || rssi.isEmpty ? null : rssi.first.toSigned(8),
      wifiChannel: fields.containsKey(ProvStatusField.wifiChannel.code)
          ? number(ProvStatusField.wifiChannel)
          : null,
    );
  }

  /// Identificador ASCII da sala a partir do nome escrito pelo utilizador.
  static String roomIdFor(String roomName, String deviceId) {
    const replacements = {
      'á': 'a',
      'à': 'a',
      'â': 'a',
      'ã': 'a',
      'é': 'e',
      'ê': 'e',
      'í': 'i',
      'ó': 'o',
      'ô': 'o',
      'õ': 'o',
      'ú': 'u',
      'ç': 'c',
    };
    var normalized = roomName.toLowerCase();
    for (final entry in replacements.entries) {
      normalized = normalized.replaceAll(entry.key, entry.value);
    }
    var slug = normalized
        .replaceAll(RegExp(r'[^a-z0-9._-]+'), '-')
        .replaceAll(RegExp(r'^[-.]+|[-.]+$'), '');
    if (slug.isEmpty) {
      slug = 'room-${deviceId.substring(deviceId.length - 6)}';
    }
    return slug.length <= 36
        ? slug
        : slug.substring(0, 36).replaceFirst(RegExp(r'[-.]+$'), '');
  }

  static int _unsigned(Uint8List? bytes) {
    var value = 0;
    for (final byte in (bytes ?? Uint8List(0)).reversed) {
      value = value << 8 | byte;
    }
    return value;
  }
}
