import 'dart:convert';
import 'dart:io' show HandshakeException, SocketException;

import 'package:http/http.dart' as http;

typedef IdTokenProvider = Future<String?> Function();

class BackendApiException implements Exception {
  const BackendApiException(this.message, {this.statusCode});

  final String message;
  final int? statusCode;

  @override
  String toString() => message;
}

class CaregiverDevice {
  const CaregiverDevice({
    required this.deviceId,
    required this.roomId,
    required this.roomName,
    required this.lastSeen,
  });

  final String deviceId;
  final String roomId;
  final String roomName;
  final DateTime? lastSeen;

  factory CaregiverDevice.fromJson(Map<String, dynamic> json) {
    final deviceId = json['device_id'];
    final roomId = json['room_id'];
    final roomName = json['room_name'];
    final lastSeenValue = json['last_seen'];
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

  Future<String?> getCaregiverEmail() async {
    final response = await _request('GET', '/v1/caregivers/me');
    if (response is! Map<String, dynamic>) {
      throw const BackendApiException(
        'A API devolveu um perfil de cuidador com formato inválido.',
      );
    }
    final email = response['email'];
    if (email is String) return email;
    if (email == null) return null;
    throw const BackendApiException(
      'A API devolveu um perfil de cuidador com formato inválido.',
    );
  }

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
    if (!expectJson || response.statusCode == 204) return null;

    try {
      return jsonDecode(response.body);
    } on FormatException {
      throw const BackendApiException(
        'A API devolveu uma resposta que não é JSON válido.',
      );
    }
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
