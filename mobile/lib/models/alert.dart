/// O que o cuidador disse sobre um alerta, depois de ver o que aconteceu.
enum AlertOutcome {
  fall('fall', 'Foi uma queda'),
  falseAlarm('false_alarm', 'Falso alarme'),
  unsure('unsure', 'Não sei');

  const AlertOutcome(this.code, this.label);

  final String code;
  final String label;

  static AlertOutcome? fromCode(Object? code) {
    for (final item in values) {
      if (item.code == code) return item;
    }
    return null;
  }
}

class Alert {
  const Alert({
    required this.eventId,
    required this.roomId,
    required this.roomName,
    required this.occurredAt,
    this.acknowledged = false,
    this.isDemo = false,
    this.severity,
    this.outcome,
    this.fromHistory = false,
  });

  final String eventId;
  final String roomId;
  final String roomName;
  final DateTime occurredAt;

  /// O cuidador já o viu, neste telemóvel.
  final bool acknowledged;
  final bool isDemo;
  final String? severity;
  final AlertOutcome? outcome;

  /// Veio do histórico da API quando já era antigo: não fica à espera de ser visto.
  final bool fromHistory;

  /// Ainda ninguém o viu neste telemóvel.
  bool get pending => !acknowledged && !fromHistory;

  /// Recetor que o enviou, se o ID o disser (docs/backend_api.md).
  String? get deviceId =>
      RegExp(r'^(wisentry-[0-9a-f]{12})-').firstMatch(eventId)?.group(1);

  Alert copyWith({
    bool? acknowledged,
    String? severity,
    String? roomName,
    AlertOutcome? outcome,
  }) => Alert(
    eventId: eventId,
    roomId: roomId,
    roomName: roomName ?? this.roomName,
    occurredAt: occurredAt,
    acknowledged: acknowledged ?? this.acknowledged,
    isDemo: isDemo,
    severity: severity ?? this.severity,
    outcome: outcome ?? this.outcome,
    fromHistory: fromHistory,
  );

  Alert asHistory() => Alert(
    eventId: eventId,
    roomId: roomId,
    roomName: roomName,
    occurredAt: occurredAt,
    acknowledged: acknowledged,
    isDemo: isDemo,
    severity: severity,
    outcome: outcome,
    fromHistory: true,
  );

  Map<String, dynamic> toJson() => {
    'event_id': eventId,
    'room_id': roomId,
    'room_name': roomName,
    'occurred_at': occurredAt.toUtc().toIso8601String(),
    'acknowledged': acknowledged,
    'is_demo': isDemo,
    if (severity != null) 'severity': severity,
    if (outcome case final value?) 'outcome': value.code,
    if (fromHistory) 'from_history': true,
  };

  static Alert? fromJson(Map<String, dynamic> json) {
    final eventId = json['event_id'];
    final roomId = json['room_id'];
    final roomName = json['room_name'];
    final occurredAt = json['occurred_at'];
    final severity = json['severity'];
    if (eventId is! String ||
        eventId.isEmpty ||
        roomId is! String ||
        roomId.isEmpty ||
        roomName is! String ||
        roomName.isEmpty ||
        occurredAt is! String) {
      return null;
    }
    final parsedDate = DateTime.tryParse(occurredAt);
    if (parsedDate == null) return null;
    return Alert(
      eventId: eventId,
      roomId: roomId,
      roomName: roomName,
      occurredAt: parsedDate.toUtc(),
      acknowledged: json['acknowledged'] == true,
      isDemo: json['is_demo'] == true,
      severity: severity is String ? severity : null,
      outcome: AlertOutcome.fromCode(json['outcome']),
      fromHistory: json['from_history'] == true,
    );
  }

  static Alert? fromNotificationData(Map<String, dynamic> data) {
    if (data['type'] != 'possible_fall') return null;
    return fromJson(data);
  }
}

/// Avaliação que o recetor faz uns segundos depois da queda, em palavras.
String severityLabel(String? severity) => switch (severity) {
  'pending' => 'A avaliar se a pessoa se levantou',
  'no_recovery' => 'A pessoa não se levantou',
  'recovered' => 'A pessoa voltou a mexer-se',
  _ => 'Sem avaliação',
};
