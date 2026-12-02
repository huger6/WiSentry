class Alert {
  const Alert({
    required this.eventId,
    required this.roomId,
    required this.roomName,
    required this.occurredAt,
    this.acknowledged = false,
    this.isDemo = false,
    this.severity,
  });

  final String eventId;
  final String roomId;
  final String roomName;
  final DateTime occurredAt;
  final bool acknowledged;
  final bool isDemo;
  final String? severity;

  Alert copyWith({bool? acknowledged, String? severity}) => Alert(
    eventId: eventId,
    roomId: roomId,
    roomName: roomName,
    occurredAt: occurredAt,
    acknowledged: acknowledged ?? this.acknowledged,
    isDemo: isDemo,
    severity: severity ?? this.severity,
  );

  Map<String, dynamic> toJson() => {
    'event_id': eventId,
    'room_id': roomId,
    'room_name': roomName,
    'occurred_at': occurredAt.toUtc().toIso8601String(),
    'acknowledged': acknowledged,
    'is_demo': isDemo,
    if (severity != null) 'severity': severity,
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
    );
  }

  static Alert? fromNotificationData(Map<String, dynamic> data) {
    if (data['type'] != 'possible_fall') return null;
    return fromJson(data);
  }
}
