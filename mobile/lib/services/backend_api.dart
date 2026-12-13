import 'dart:convert';
import 'dart:io' show HandshakeException, SocketException;
import 'dart:typed_data';

import 'package:crypto/crypto.dart';
import 'package:http/http.dart' as http;

import '../models/alert.dart';
import '../models/room_description.dart';

typedef IdTokenProvider = Future<String?> Function();

class BackendApiException implements Exception {
  const BackendApiException(this.message, {this.statusCode});

  final String message;
  final int? statusCode;

  @override
  String toString() => message;
}

/// Um número de telefone, com ou sem espaços e indicativo. As mesmas regras da API.
bool isPhoneNumber(String text) {
  final value = text.trim();
  return RegExp(r'^\+?[0-9 ()-]{6,24}$').hasMatch(value) &&
      RegExp('[0-9]').allMatches(value).length >= 6;
}

/// O cuidador com sessão iniciada: é quem tem esta app.
class CaregiverProfile {
  const CaregiverProfile({this.email, this.name, this.phone});

  final String? email;
  final String? name;

  /// O seu número, para os outros cuidadores lhe poderem ligar.
  final String? phone;

  factory CaregiverProfile.fromJson(Object? json) {
    if (json case {
      'email': final String? email,
      'name': final String? name,
    } when json is Map<String, dynamic>) {
      final phone = json['phone'];
      return CaregiverProfile(
        email: email,
        name: name,
        phone: phone is String ? phone : null,
      );
    }
    throw const BackendApiException(
      'A API devolveu um perfil de cuidador com formato inválido.',
    );
  }
}

/// Outro cuidador do mesmo recetor. Recebe os mesmos alertas.
class OtherCaregiver {
  const OtherCaregiver({this.name, this.phone});

  final String? name;
  final String? phone;

  String get displayName =>
      name == null || name!.trim().isEmpty ? 'Outro cuidador' : name!;

  static OtherCaregiver? fromJson(Object? json) => switch (json) {
    {'name': final String? name, 'phone': final String? phone} =>
      OtherCaregiver(name: name, phone: phone),
    _ => null,
  };
}

class CaregiverDevice {
  const CaregiverDevice({
    required this.deviceId,
    required this.roomId,
    required this.roomName,
    required this.lastSeen,
    this.heartbeat = const {},
    this.otherCaregivers = const [],
  });

  /// Sem notícias durante três sinais de vida, que chegam de minuto a minuto
  /// (docs/backend_api.md).
  static const offlineAfter = Duration(minutes: 3);

  final String deviceId;
  final String roomId;
  final String roomName;
  final DateTime? lastSeen;

  /// Último sinal de vida, tal como o recetor o enviou. Vazio se ainda não houve nenhum.
  final Map<String, dynamic> heartbeat;

  /// Os outros cuidadores deste recetor, sem quem tem a app.
  final List<OtherCaregiver> otherCaregivers;

  bool isOnline(DateTime now) => switch (lastSeen) {
    final seen? => now.difference(seen) < offlineAfter,
    null => false,
  };

  /// Estado que impede a deteção, em palavras. Nulo quando está tudo bem.
  String? get problem {
    switch (heartbeat['state']) {
      case 'no_model':
        return 'Não tem um modelo instalado, por isso não deteta quedas.';
      case 'model_incompatible':
        return 'O modelo instalado não serve para esta rede Wi-Fi.';
      case 'provisioning':
        return 'Está em modo de configuração e não deteta quedas.';
    }
    final warnings = heartbeat['warnings'];
    if (warnings is! List) return null;
    if (warnings.contains('low_csi_rate')) {
      return 'Recebe poucos sinais Wi-Fi. A deteção pode falhar.';
    }
    if (warnings.contains('channel_mismatch') ||
        warnings.contains('bandwidth_mismatch')) {
      return 'O Wi-Fi não está no canal do modelo. A deteção pode piorar.';
    }
    if (warnings.contains('queue_full')) {
      return 'Há alertas que não conseguiu enviar.';
    }
    return null;
  }

  factory CaregiverDevice.fromJson(Map<String, dynamic> json) {
    final deviceId = json['device_id'];
    final roomId = json['room_id'];
    final roomName = json['room_name'];
    final lastSeenValue = json['last_seen'];
    final heartbeat = json['last_heartbeat'];
    final others = json['other_caregivers'];
    if (deviceId is! String || roomId is! String || roomName is! String) {
      throw const BackendApiException(
        'A API devolveu um dispositivo com formato inválido.',
      );
    }
    return CaregiverDevice(
      deviceId: deviceId,
      roomId: roomId,
      roomName: roomName,
      lastSeen: lastSeenValue is String
          ? DateTime.tryParse(lastSeenValue)?.toUtc()
          : null,
      heartbeat: heartbeat is Map<String, dynamic> ? heartbeat : const {},
      otherCaregivers: [
        if (others is List)
          for (final item in others) ?OtherCaregiver.fromJson(item),
      ],
    );
  }
}

double? _double(Object? value) => value is num ? value.toDouble() : null;

/// Sala onde um modelo foi treinado, e como se portou nos testes dessa sala.
class ModelTrainingRoom {
  const ModelTrainingRoom({
    required this.room,
    this.captures,
    this.fallRecall,
    this.falseAlarmsPerHour,
  });

  final String room;
  final int? captures;

  /// Parte das quedas detetadas nos testes, de 0 a 1.
  final double? fallRecall;

  /// Falsos alarmes por hora de atividade, nos testes.
  final double? falseAlarmsPerHour;

  static ModelTrainingRoom? fromJson(Object? json) {
    if (json is! Map<String, dynamic>) return null;
    final room = json['room'];
    if (room is! String) return null;
    final captures = json['captures'];
    return ModelTrainingRoom(
      room: room,
      captures: captures is int ? captures : null,
      fallRecall: _double(json['fall_recall']),
      falseAlarmsPerHour: _double(json['false_alarms_per_hour']),
    );
  }
}

/// Modelo publicado na API, para instalar num recetor.
class ServerModel {
  const ServerModel({
    required this.name,
    required this.sha256,
    required this.size,
    required this.notes,
    this.rooms = const [],
    this.createdAt,
    this.trainedAt,
    this.threshold,
    this.fallRecall,
    this.falseAlarmsPerHour,
    this.current = false,
    this.trainingRooms = const [],
  });

  /// O ID do modelo, o mesmo que o recetor indica.
  final String name;
  final String sha256;
  final int size;
  final String notes;

  /// Salas onde foi treinado.
  final List<String> rooms;
  final DateTime? createdAt;

  /// Os campos seguintes só existem numa API que guarda os detalhes dos modelos.
  final DateTime? trainedAt;
  final double? threshold;

  /// Resultados dos testes em todas as salas de treino.
  final double? fallRecall;
  final double? falseAlarmsPerHour;

  /// Treinado com os dados mais recentes de cada uma das suas salas.
  final bool current;
  final List<ModelTrainingRoom> trainingRooms;

  factory ServerModel.fromJson(Map<String, dynamic> json) {
    final name = json['model_id'];
    final digest = json['sha256'];
    final size = json['size'];
    final notes = json['notes'];
    final rooms = json['rooms'];
    final created = json['created_at'];
    final trained = json['trained_at'];
    final trainingRooms = json['training_rooms'];
    if (name is! String || digest is! String || size is! int) {
      throw const BackendApiException(
        'A API devolveu um modelo com formato inválido.',
      );
    }
    return ServerModel(
      name: name,
      sha256: digest,
      size: size,
      notes: notes is String ? notes : '',
      rooms: [
        if (rooms is List)
          for (final room in rooms)
            if (room is String) room,
      ],
      createdAt: created is String ? DateTime.tryParse(created) : null,
      trainedAt: trained is String ? DateTime.tryParse(trained) : null,
      threshold: _double(json['threshold']),
      fallRecall: _double(json['fall_recall']),
      falseAlarmsPerHour: _double(json['false_alarms_per_hour']),
      current: json['current'] == true,
      trainingRooms: [
        if (trainingRooms is List)
          for (final item in trainingRooms) ?ModelTrainingRoom.fromJson(item),
      ],
    );
  }
}

/// Uma sala onde houve treino, comparada com a sala do recetor.
class TrainingRoomMatch {
  const TrainingRoomMatch({
    required this.room,
    required this.width,
    required this.depth,
    required this.similar,
    this.kind,
  });

  final String room;
  final String? kind;
  final double width;
  final double depth;

  /// Os lados diferem no máximo 25 % dos da sala do recetor.
  final bool similar;

  static TrainingRoomMatch? fromJson(Object? json) {
    if (json is! Map<String, dynamic>) return null;
    final room = json['room'];
    final width = _double(json['width_m']);
    final depth = _double(json['depth_m']);
    if (room is! String || width == null || depth == null) return null;
    final kind = json['kind'];
    return TrainingRoomMatch(
      room: room,
      kind: kind is String ? kind : null,
      width: width,
      depth: depth,
      similar: json['similar'] == true,
    );
  }
}

/// Um modelo proposto, com os resultados que o fizeram ser escolhido.
class ModelProposal {
  const ModelProposal({
    required this.model,
    this.room,
    this.fallRecall,
    this.falseAlarmsPerHour,
  });

  final ServerModel model;

  /// A sala dos resultados; nula quando são de todas as salas de treino.
  final String? room;
  final double? fallRecall;
  final double? falseAlarmsPerHour;

  static ModelProposal? fromJson(Object? json) {
    if (json is! Map<String, dynamic>) return null;
    final result = json['result'];
    final room = result is Map<String, dynamic> ? result['room'] : null;
    return ModelProposal(
      model: ServerModel.fromJson(json),
      room: room is String ? room : null,
      fallRecall: result is Map<String, dynamic>
          ? _double(result['fall_recall'])
          : null,
      falseAlarmsPerHour: result is Map<String, dynamic>
          ? _double(result['false_alarms_per_hour'])
          : null,
    );
  }
}

/// Porque é que a API propôs aquele modelo.
enum RecommendationBasis {
  /// Pela sala de treino mais parecida em tamanho.
  similarRoom,

  /// Nenhuma sala de treino é parecida: o modelo treinado em mais salas.
  general,

  /// Não há modelos com resultados por sala.
  none,
}

/// O modelo que a API propõe para uma sala, escolhido pelo tamanho dela.
class ModelRecommendation {
  const ModelRecommendation({
    required this.width,
    required this.depth,
    required this.basis,
    this.room,
    this.trainingRooms = const [],
    this.model,
    this.alternatives = const [],
  });

  final double width;
  final double depth;
  final RecommendationBasis basis;

  /// A sala de treino que decidiu. Nula sem uma sala parecida.
  final String? room;

  /// Da mais parecida para a menos.
  final List<TrainingRoomMatch> trainingRooms;
  final ModelProposal? model;
  final List<ModelProposal> alternatives;

  /// A sala de treino em que a escolha se baseou, quando há uma parecida.
  TrainingRoomMatch? get similarRoom => switch (room) {
    final name? => trainingRooms.where((item) => item.room == name).firstOrNull,
    null => null,
  };

  factory ModelRecommendation.fromJson(Object? json) {
    if (json is! Map<String, dynamic>) {
      throw const BackendApiException(
        'A API devolveu uma sugestão de modelo com formato inválido.',
      );
    }
    final width = _double(json['width_m']);
    final depth = _double(json['depth_m']);
    final rooms = json['training_rooms'];
    final alternatives = json['alternatives'];
    final room = json['room'];
    if (width == null || depth == null) {
      throw const BackendApiException(
        'A API devolveu uma sugestão de modelo com formato inválido.',
      );
    }
    return ModelRecommendation(
      width: width,
      depth: depth,
      basis: switch (json['basis']) {
        'similar_room' => RecommendationBasis.similarRoom,
        'general' => RecommendationBasis.general,
        _ => RecommendationBasis.none,
      },
      room: room is String ? room : null,
      trainingRooms: [
        if (rooms is List)
          for (final item in rooms) ?TrainingRoomMatch.fromJson(item),
      ],
      model: ModelProposal.fromJson(json['model']),
      alternatives: [
        if (alternatives is List)
          for (final item in alternatives) ?ModelProposal.fromJson(item),
      ],
    );
  }
}

class BackendApi {
  BackendApi({
    required IdTokenProvider idTokenProvider,
    http.Client? client,
    Uri? baseUri,
  }) : _idTokenProvider = idTokenProvider,
       _client = client ?? http.Client(),
       _baseUri =
           baseUri ??
           Uri.parse(
             const String.fromEnvironment(
               'WISENTRY_API_URL',
               defaultValue: 'http://10.0.2.2:8000',
             ),
           );

  final IdTokenProvider _idTokenProvider;
  final http.Client _client;
  final Uri _baseUri;

  void close() => _client.close();

  String get address => _baseUri.toString();

  /// Endereço que o recetor também pode usar: ele só aceita HTTPS. Nulo se a app usar HTTP.
  String? get deviceUrl {
    if (_baseUri.scheme != 'https') return null;
    return _baseUri.toString().replaceFirst(RegExp(r'/+$'), '');
  }

  Future<CaregiverProfile> getCaregiver() async =>
      CaregiverProfile.fromJson(await _request('GET', '/v1/caregivers/me'));

  /// Guarda o número de quem tem a app. Vazio apaga-o.
  Future<CaregiverProfile> setPhone(String phone) async =>
      CaregiverProfile.fromJson(
        await _request(
          'PATCH',
          '/v1/caregivers/me',
          body: {'phone': phone.trim().isEmpty ? null : phone.trim()},
        ),
      );

  Future<List<CaregiverDevice>> listDevices() async {
    final response = await _request('GET', '/v1/caregivers/me/devices');
    if (response is! List) {
      throw const BackendApiException(
        'A API devolveu uma lista de dispositivos com formato inválido.',
      );
    }
    return response
        .map((item) {
          if (item is! Map<String, dynamic>) {
            throw const BackendApiException(
              'A API devolveu um dispositivo com formato inválido.',
            );
          }
          return CaregiverDevice.fromJson(item);
        })
        .toList(growable: false);
  }

  /// Alertas mais recentes, do mais novo para o mais antigo. Vazio se a API ainda não tiver
  /// histórico.
  Future<List<Alert>> listAlerts() async {
    final Object? response;
    try {
      response = await _request('GET', '/v1/caregivers/me/alerts');
    } on BackendApiException catch (error) {
      if (error.statusCode == 404) return const [];
      rethrow;
    }
    if (response is! List) {
      throw const BackendApiException(
        'A API devolveu um histórico com formato inválido.',
      );
    }
    return [
      for (final item in response)
        if (item is Map<String, dynamic>) ?Alert.fromJson(item),
    ];
  }

  /// Regista um recetor e devolve o token a escrever nele. O registo só fica ativo quando o
  /// recetor usar esse token.
  Future<String> claimDevice({
    required String deviceId,
    required String roomId,
    required String roomName,
    required String labelProof,
  }) async {
    final response = await _request(
      'POST',
      '/v1/caregivers/me/devices',
      body: {
        'device_id': deviceId,
        'room_id': roomId,
        'room_name': roomName,
        'label_proof': labelProof,
      },
    );
    final token = response is Map<String, dynamic>
        ? response['device_token']
        : null;
    if (token is! String || token.isEmpty) {
      throw const BackendApiException('A API não devolveu o token do recetor.');
    }
    return token;
  }

  /// Muda o nome da sala nos alertas deste recetor.
  Future<void> renameRoom(String deviceId, String roomName) async {
    await _request(
      'PATCH',
      _devicePath(deviceId),
      body: {'room_name': roomName},
      expectJson: false,
    );
  }

  /// Descrição da sala deste recetor. Nula se ainda ninguém a fez.
  Future<RoomDescription?> getRoom(String deviceId) async {
    final response = await _request('GET', '${_devicePath(deviceId)}/room');
    final description = response is Map<String, dynamic>
        ? response['description']
        : response;
    if (response is Map<String, dynamic> && description == null) return null;
    if (description is Map<String, dynamic>) {
      try {
        return RoomDescription.fromJson(description);
      } on FormatException catch (error) {
        throw BackendApiException(error.message);
      }
    }
    throw const BackendApiException(
      'A API devolveu uma sala com formato inválido.',
    );
  }

  Future<void> saveRoom(String deviceId, RoomDescription room) async {
    await _request(
      'PUT',
      '${_devicePath(deviceId)}/room',
      body: room.toJson(),
      expectJson: false,
    );
  }

  static String _devicePath(String deviceId) =>
      '/v1/caregivers/me/devices/${Uri.encodeComponent(deviceId)}';

  /// Deixa de receber os alertas deste recetor. Os outros cuidadores continuam.
  Future<void> unlinkDevice(String deviceId) async {
    await _request('DELETE', _devicePath(deviceId), expectJson: false);
  }

  /// Modelos publicados: primeiro os treinados com os dados mais recentes, e em cada grupo do
  /// mais recente para o mais antigo.
  Future<List<ServerModel>> listModels() async {
    final response = await _request('GET', '/v1/models');
    if (response is! List) {
      throw const BackendApiException(
        'A API devolveu uma lista de modelos com formato inválido.',
      );
    }
    final models = [
      for (final item in response)
        if (item is Map<String, dynamic>)
          ServerModel.fromJson(item)
        else
          throw const BackendApiException(
            'A API devolveu um modelo com formato inválido.',
          ),
    ];
    final oldest = DateTime.utc(2000);
    int newestFirst(DateTime? a, DateTime? b) =>
        (b ?? oldest).compareTo(a ?? oldest);
    return models..sort((a, b) {
      if (a.current != b.current) return a.current ? -1 : 1;
      final trained = newestFirst(a.trainedAt, b.trainedAt);
      return trained != 0 ? trained : newestFirst(a.createdAt, b.createdAt);
    });
  }

  /// O modelo que a API sugere para esta sala, escolhido pelo tamanho dela. Nulo numa API que
  /// ainda não sugere modelos.
  Future<ModelRecommendation?> recommendModel(RoomDescription room) async {
    final Object? response;
    try {
      response = await _request(
        'POST',
        '/v1/models/recommendation',
        body: room.toJson(),
      );
    } on BackendApiException catch (error) {
      if (error.statusCode == 404 || error.statusCode == 405) return null;
      rethrow;
    }
    return ModelRecommendation.fromJson(response);
  }

  /// Transfere um modelo e confirma que chegou inteiro.
  Future<Uint8List> downloadModel(ServerModel model) async {
    final response = await _send(
      'GET',
      '/v1/models/${Uri.encodeComponent(model.name)}/file',
    );
    final data = response.bodyBytes;
    if (data.length != model.size ||
        sha256.convert(data).toString() != model.sha256) {
      throw const BackendApiException(
        'O modelo chegou danificado. Tente de novo.',
      );
    }
    return data;
  }

  Future<String> registerFcmToken(String token) async {
    final response = await _request(
      'POST',
      '/v1/caregivers/me/fcm-tokens',
      body: {'token': token},
    );
    if (response is! Map<String, dynamic>) {
      throw const BackendApiException(
        'A API devolveu uma resposta de registo FCM com formato inválido.',
      );
    }
    final tokenId = response['token_id'];
    if (tokenId is! String || tokenId.isEmpty) {
      throw const BackendApiException(
        'A API não devolveu o identificador do token FCM.',
      );
    }
    return tokenId;
  }

  Future<void> deleteFcmToken(String tokenId) async {
    await _request(
      'DELETE',
      '/v1/caregivers/me/fcm-tokens/${Uri.encodeComponent(tokenId)}',
      expectJson: false,
    );
  }

  Future<Object?> _request(
    String method,
    String path, {
    Map<String, dynamic>? body,
    bool expectJson = true,
  }) async {
    final response = await _send(method, path, body: body);
    if (!expectJson || response.statusCode == 204) return null;

    try {
      return jsonDecode(response.body);
    } on FormatException {
      throw const BackendApiException(
        'A API devolveu uma resposta que não é JSON válido.',
      );
    }
  }

  Future<http.Response> _send(
    String method,
    String path, {
    Map<String, dynamic>? body,
  }) async {
    final idToken = await _idTokenProvider();
    if (idToken == null || idToken.isEmpty) {
      throw const BackendApiException(
        'A sessão Firebase expirou. Inicie sessão novamente.',
      );
    }

    final basePath = _baseUri.path.endsWith('/')
        ? _baseUri.path
        : '${_baseUri.path}/';
    final relativePath = path.startsWith('/') ? path.substring(1) : path;
    final uri = _baseUri.replace(path: '$basePath$relativePath');
    final headers = {
      'Authorization': 'Bearer $idToken',
      'Accept': 'application/json',
      if (body != null) 'Content-Type': 'application/json',
    };

    late final http.Response response;
    try {
      switch (method) {
        case 'GET':
          response = await _client.get(uri, headers: headers);
        case 'POST':
          response = await _client.post(
            uri,
            headers: headers,
            body: jsonEncode(body),
          );
        case 'PUT':
          response = await _client.put(
            uri,
            headers: headers,
            body: jsonEncode(body),
          );
        case 'PATCH':
          response = await _client.patch(
            uri,
            headers: headers,
            body: jsonEncode(body),
          );
        case 'DELETE':
          response = await _client.delete(uri, headers: headers);
        default:
          throw ArgumentError.value(method, 'method', 'Método não suportado.');
      }
    } on http.ClientException {
      throw const BackendApiException(
        'Não foi possível contactar a API. Verifique a ligação e o endereço do servidor.',
      );
    } on SocketException {
      throw const BackendApiException(
        'Não foi possível contactar a API. Verifique a ligação e o endereço do servidor.',
      );
    } on HandshakeException {
      throw const BackendApiException(
        'Não foi possível estabelecer uma ligação segura à API.',
      );
    }

    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw BackendApiException(
        _errorMessage(response),
        statusCode: response.statusCode,
      );
    }
    return response;
  }

  String _errorMessage(http.Response response) {
    try {
      final decoded = jsonDecode(response.body);
      if (decoded is Map<String, dynamic> && decoded['detail'] is String) {
        return 'Erro da API (${response.statusCode}): ${decoded['detail']}';
      }
    } on FormatException {
      // Respostas sem JSON usam a mensagem genérica abaixo.
    }
    return 'A API respondeu com o erro ${response.statusCode}.';
  }
}
