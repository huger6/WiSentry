// Onde fica a descrição da sala de um recetor. Guarda-se primeiro no telemóvel e depois na
// API, para não se perder quando o recetor ainda não está na conta ou falta a Internet.

import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import '../models/room_description.dart';
import 'backend_api.dart';

/// Onde ficou a sala depois de guardar.
enum RoomSaved { everywhere, phoneOnly }

abstract interface class RoomStore {
  /// Descrição guardada, ou nulo se a sala ainda não foi descrita.
  Future<RoomDescription?> load();

  Future<RoomSaved> save(RoomDescription room);
}

/// Salas que este telemóvel ainda não conseguiu enviar, e as da demonstração.
class RoomDrafts {
  const RoomDrafts();

  static const _prefix = 'wisentry_room_';

  Future<RoomDescription?> load(String deviceId) async {
    final preferences = await SharedPreferences.getInstance();
    final text = preferences.getString('$_prefix$deviceId');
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

  Future<void> save(String deviceId, RoomDescription room) async {
    final preferences = await SharedPreferences.getInstance();
    await preferences.setString('$_prefix$deviceId', jsonEncode(room.toJson()));
  }

  Future<void> delete(String deviceId) async {
    final preferences = await SharedPreferences.getInstance();
    await preferences.remove('$_prefix$deviceId');
  }
}

class ReceiverRoomStore implements RoomStore {
  const ReceiverRoomStore(
    this.deviceId, {
    BackendApi? api,
    RoomDrafts drafts = const RoomDrafts(),
  }) : _api = api,
       _drafts = drafts;

  /// Sala para experimentar, na sessão de demonstração.
  static const demoId = 'demo';

  final String deviceId;
  final BackendApi? _api;
  final RoomDrafts _drafts;

  @override
  Future<RoomDescription?> load() async {
    // O que ficou por enviar é mais recente do que o que está na API.
    final draft = await _drafts.load(deviceId);
    final api = _api;
    if (draft != null || api == null) return draft;
    try {
      return await api.getRoom(deviceId);
    } on BackendApiException catch (error) {
      // O recetor ainda não está na conta: não há sala guardada.
      if (error.statusCode == 404) return null;
      rethrow;
    }
  }

  @override
  Future<RoomSaved> save(RoomDescription room) async {
    await _drafts.save(deviceId, room);
    return await sendDraft() ? RoomSaved.everywhere : RoomSaved.phoneOnly;
  }

  /// Envia o que ficou por enviar. Devolve se já não falta nada.
  Future<bool> sendDraft() async {
    final api = _api;
    if (api == null) return false;
    final draft = await _drafts.load(deviceId);
    if (draft == null) return true;
    try {
      await api.saveRoom(deviceId, draft);
    } on BackendApiException catch (error) {
      final status = error.statusCode;
      // Um erro nos dados não se resolve a tentar mais tarde.
      if (status == 422) {
        await _drafts.delete(deviceId);
        rethrow;
      }
      return false;
    }
    await _drafts.delete(deviceId);
    return true;
  }
}
