import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import '../models/alert.dart';

class AlertRepository {
  static const _storageKey = 'wisentry_alerts';

  /// Os mais antigos saem do telemóvel.
  static const maxAlerts = 500;

  /// Idade a partir da qual um alerta novo, vindo do histórico, já não fica pendente.
  static const historyAge = Duration(hours: 24);

  // Serializa as alterações para que duas notificações seguidas não se sobreponham.
  static Future<void>? _pending;

  List<Alert> merge(List<Alert> existing, Alert incoming) {
    if (existing.any((alert) => alert.eventId == incoming.eventId)) {
      // Uma repetição pode trazer a avaliação final; "pending" nunca a substitui.
      final severity = incoming.severity;
      return severity == null || severity == 'pending'
          ? [...existing]
          : updateSeverity(existing, incoming.eventId, severity);
    }
    return ([incoming, ...existing]
      ..sort((a, b) => b.occurredAt.compareTo(a.occurredAt)));
  }

  /// Junta o histórico da API ao que está no telemóvel, sem perder o que já foi visto.
  /// Numa instalação nova, os alertas antigos não aparecem todos como pendentes.
  List<Alert> mergeHistory(
    List<Alert> existing,
    List<Alert> history, {
    DateTime? now,
  }) {
    final time = now ?? DateTime.now();
    var merged = [...existing];
    for (final alert in history) {
      final old = time.difference(alert.occurredAt) > historyAge;
      merged = merge(merged, old ? alert.asHistory() : alert);
      // A sala pode ter mudado de nome entretanto.
      merged = [
        for (final item in merged)
          item.eventId == alert.eventId
              ? item.copyWith(roomName: alert.roomName)
              : item,
      ];
    }
    return merged;
  }

  List<Alert> acknowledge(List<Alert> alerts, String eventId) => [
    for (final alert in alerts)
      alert.eventId == eventId ? alert.copyWith(acknowledged: true) : alert,
  ];

  List<Alert> acknowledgeAll(List<Alert> alerts) => [
    for (final alert in alerts)
      alert.pending ? alert.copyWith(acknowledged: true) : alert,
  ];

  /// Dizer o que aconteceu também conta como ter visto.
  List<Alert> setOutcome(
    List<Alert> alerts,
    String eventId,
    AlertOutcome outcome,
  ) => [
    for (final alert in alerts)
      alert.eventId == eventId
          ? alert.copyWith(acknowledged: true, outcome: outcome)
          : alert,
  ];

  List<Alert> withoutDemos(List<Alert> alerts) => [
    for (final alert in alerts)
      if (!alert.isDemo) alert,
  ];

  List<Alert> updateSeverity(
    List<Alert> alerts,
    String eventId,
    String severity,
  ) => [
    for (final alert in alerts)
      alert.eventId == eventId ? alert.copyWith(severity: severity) : alert,
  ];

  /// Aplica uma alteração à lista guardada mais recente e devolve o resultado.
  Future<List<Alert>> update(List<Alert> Function(List<Alert> alerts) change) {
    Future<List<Alert>> apply() async {
      final updated = change(await load());
      await save(updated);
      return updated;
    }

    final result = _pending?.then((_) => apply()) ?? apply();
    // Uma falha não pode bloquear as alterações seguintes.
    late final Future<void> settled;
    settled = result.then<void>((_) {}, onError: (Object _) {}).whenComplete(
      () {
        if (identical(_pending, settled)) _pending = null;
      },
    );
    _pending = settled;
    return result;
  }

  Future<List<Alert>> load() async {
    final preferences = await SharedPreferences.getInstance();
    // As notificações em segundo plano gravam noutro isolate: renova a cache local.
    await preferences.reload();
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
    await preferences.setStringList(_storageKey, [
      for (final alert in alerts.take(maxAlerts)) jsonEncode(alert.toJson()),
    ]);
  }
}
