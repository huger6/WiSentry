import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:wisentry_mobile/models/alert.dart';
import 'package:wisentry_mobile/services/alert_repository.dart';

void main() {
  final date = DateTime.parse('2026-11-18T17:00:00Z');
  final repository = AlertRepository();

  Alert sample({String eventId = 'evento-1', bool acknowledged = false}) =>
      Alert(
        eventId: eventId,
        roomId: 'sala-1',
        roomName: 'Sala',
        occurredAt: date,
        acknowledged: acknowledged,
      );

  test('ignora notificações inválidas', () {
    expect(
      Alert.fromNotificationData({
        'event_id': 'evento-1',
        'room_id': 'sala-1',
        'room_name': 'Sala',
        'occurred_at': 'not-a-date',
        'type': 'possible_fall',
      }),
      isNull,
    );
  });

  test('preserva UTC e reconhecimento ao serializar', () {
    final alert = Alert(
      eventId: 'evento-1',
      roomId: 'sala-1',
      roomName: 'Sala',
      occurredAt: date,
      acknowledged: true,
      isDemo: true,
      severity: 'no_recovery',
    );
    final restored = Alert.fromJson(alert.toJson());
    expect(restored?.occurredAt, date);
    expect(restored?.acknowledged, isTrue);
    expect(restored?.isDemo, isTrue);
    expect(restored?.severity, 'no_recovery');
  });

  test('aceita apenas eventos possible_fall', () {
    expect(
      Alert.fromNotificationData({
        'event_id': 'evento-1',
        'room_id': 'sala-1',
        'room_name': 'Sala',
        'occurred_at': date.toIso8601String(),
        'type': 'heartbeat',
      }),
      isNull,
    );
  });

  test('não duplica a ocorrência e reconhece apenas o ID indicado', () {
    final original = sample();
    final duplicate = repository.merge([original], original);
    expect(duplicate, hasLength(1));

    final other = sample(eventId: 'evento-2');
    final acknowledged = repository.acknowledge([
      original,
      other.copyWith(acknowledged: false),
    ], 'evento-1');
    expect(acknowledged.first.acknowledged, isTrue);
    expect(acknowledged.last.acknowledged, isFalse);
  });

  test('aplica atualização de gravidade à ocorrência existente', () {
    final original = sample();
    final updated = repository.updateSeverity(
      [original],
      'evento-1',
      'recovered',
    );

    expect(updated.single.severity, 'recovered');
    expect(original.severity, isNull);
  });

  test('uma repetição traz a avaliação final mas nunca a apaga', () {
    final pending = sample().copyWith(severity: 'pending');
    final assessed = sample().copyWith(severity: 'no_recovery');

    expect(
      repository.merge([pending], assessed).single.severity,
      'no_recovery',
    );
    expect(
      repository.merge([assessed], pending).single.severity,
      'no_recovery',
    );
  });

  test('alterações seguidas partem da lista guardada mais recente', () async {
    SharedPreferences.setMockInitialValues({});

    await Future.wait([
      repository.update((stored) => repository.merge(stored, sample())),
      repository.update(
        (stored) => repository.merge(stored, sample(eventId: 'evento-2')),
      ),
    ]);

    expect(await repository.load(), hasLength(2));
  });
}
