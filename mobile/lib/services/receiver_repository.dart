// Recetores que este telemóvel já configurou. Sem API, é a única lista que existe.
//
// O código da etiqueta nunca é guardado: quem o tiver pode reconfigurar o recetor.

import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

class KnownReceiver {
  const KnownReceiver({required this.deviceId, required this.roomName});

  final String deviceId;
  final String roomName;

  Map<String, dynamic> toJson() => {
    'device_id': deviceId,
    'room_name': roomName,
  };

  static KnownReceiver? fromJson(Object? json) => switch (json) {
    {'device_id': final String id, 'room_name': final String name} =>
      KnownReceiver(deviceId: id, roomName: name),
    _ => null,
  };
}

class ReceiverRepository {
  const ReceiverRepository();

  static const _storageKey = 'wisentry_receivers';

  Future<List<KnownReceiver>> load() async {
    final preferences = await SharedPreferences.getInstance();
    final receivers = <KnownReceiver>[];
    for (final item in preferences.getStringList(_storageKey) ?? <String>[]) {
      try {
        final receiver = KnownReceiver.fromJson(jsonDecode(item));
        if (receiver != null) receivers.add(receiver);
      } on FormatException {
        // Um item estragado não deve esconder os outros.
      }
    }
    return receivers;
  }

  /// Acrescenta o recetor, ou muda o nome da sala de um que já conhece.
  Future<void> remember(KnownReceiver receiver) async {
    final others = await _without(receiver.deviceId);
    await _save([...others, receiver]);
  }

  Future<void> forget(String deviceId) async => _save(await _without(deviceId));

  Future<List<KnownReceiver>> _without(String deviceId) async => [
    for (final item in await load())
      if (item.deviceId != deviceId) item,
  ];

  Future<void> _save(List<KnownReceiver> receivers) async {
    final preferences = await SharedPreferences.getInstance();
    await preferences.setStringList(_storageKey, [
      for (final item in receivers) jsonEncode(item.toJson()),
    ]);
  }
}
