// Onde fica guardada a descrição da sala: na API, ou no telemóvel na demonstração.

import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import '../models/room_description.dart';
import 'backend_api.dart';

abstract interface class RoomStore {
  /// Descrição guardada, ou nulo se a sala ainda não foi descrita.
  Future<RoomDescription?> load();

  Future<void> save(RoomDescription room);
}

class ApiRoomStore implements RoomStore {
  const ApiRoomStore(this._api, this._deviceId);

  final BackendApi _api;
  final String _deviceId;

  @override
  Future<RoomDescription?> load() => _api.getRoom(_deviceId);

  @override
  Future<void> save(RoomDescription room) => _api.saveRoom(_deviceId, room);
}

/// Sala da sessão de demonstração. Nunca sai do telemóvel.
class LocalRoomStore implements RoomStore {
  const LocalRoomStore();

  static const _storageKey = 'wisentry_demo_room';

  @override
  Future<RoomDescription?> load() async {
    final preferences = await SharedPreferences.getInstance();
    final text = preferences.getString(_storageKey);
    if (text == null) return null;
    try {
      final decoded = jsonDecode(text);
      if (decoded is Map<String, dynamic>) {
        return RoomDescription.fromJson(decoded);
      }
    } on FormatException {
      // Uma descrição estragada não deve impedir de fazer outra.
    }
    return null;
  }

  @override
  Future<void> save(RoomDescription room) async {
    final preferences = await SharedPreferences.getInstance();
    await preferences.setString(_storageKey, jsonEncode(room.toJson()));
  }
}
