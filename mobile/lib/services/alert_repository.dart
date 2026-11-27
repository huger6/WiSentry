import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import '../models/alert.dart';

class AlertRepository {
  static const _storageKey = 'wisentry_alerts';

  List<Alert> merge(List<Alert> existing, Alert incoming) {
    if (existing.any((alert) => alert.eventId == incoming.eventId)) {
      return [...existing];
    }
    return ([incoming, ...existing]
      ..sort((a, b) => b.occurredAt.compareTo(a.occurredAt)));
  }

  List<Alert> acknowledge(List<Alert> alerts, String eventId) => [
    for (final alert in alerts)
      alert.eventId == eventId ? alert.copyWith(acknowledged: true) : alert,
  ];

  List<Alert> updateSeverity(
    List<Alert> alerts,
    String eventId,
    String severity,
  ) => [
    for (final alert in alerts)
      alert.eventId == eventId ? alert.copyWith(severity: severity) : alert,
  ];

  Future<List<Alert>> load() async {
    final preferences = await SharedPreferences.getInstance();
    final raw = preferences.getStringList(_storageKey) ?? <String>[];
    final alerts = <Alert>[];
    for (final item in raw) {
      try {
        final decoded = jsonDecode(item);
        if (decoded is Map<String, dynamic>) {
          final alert = Alert.fromJson(decoded);
          if (alert != null) alerts.add(alert);
        }
      } on FormatException {
        // Um item inválido não deve impedir o carregamento dos restantes.
      }
    }
    alerts.sort((a, b) => b.occurredAt.compareTo(a.occurredAt));
    return alerts;
  }

  Future<void> save(List<Alert> alerts) async {
    final preferences = await SharedPreferences.getInstance();
    await preferences.setStringList(
      _storageKey,
      alerts.map((alert) => jsonEncode(alert.toJson())).toList(),
    );
  }
}
