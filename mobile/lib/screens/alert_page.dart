// Um alerta: o que aconteceu, o que fazer e, depois, se foi mesmo uma queda.

import 'package:flutter/material.dart';

import '../models/alert.dart';
import '../services/app_controller.dart';
import '../services/native_tools.dart';
import '../theme.dart';
import '../widgets/common.dart';
import 'alerts_tab.dart';

class AlertPage extends StatelessWidget {
  const AlertPage({
    super.key,
    required this.controller,
    required this.eventId,
    required this.opened,
    this.tools = const NativeTools(),
  });

  final AppController controller;
  final String eventId;

  /// O alerta tal como foi aberto, se ainda não estiver na lista.
  final Alert opened;
  final NativeTools tools;

  Future<void> _call(BuildContext context, String phone) async {
    final opened = await tools.dial(phone);
    if (!opened && context.mounted) {
      showMessage(context, 'Não foi possível abrir o telefone. Ligue $phone.');
    }
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: controller,
    builder: (context, _) {
      final alert = controller.alert(eventId) ?? opened;
      final status = StatusColors.of(context);
      final others = controller.otherCaregivers(alert.deviceId);
      final linked = controller.devices.any(
        (device) => device.deviceId == alert.deviceId,
      );
      return Scaffold(
        backgroundColor: alert.pending ? status.dangerContainer : null,
        appBar: AppBar(
          title: const Text('Alerta'),
          backgroundColor: alert.pending ? status.dangerContainer : null,
        ),
        bottomNavigationBar: alert.pending
            ? SafeArea(
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(20, 8, 20, 12),
                  child: FilledButton.icon(
                    onPressed: () => controller.acknowledge(eventId),
                    icon: const Icon(Icons.check),
                    label: const Text('Já vi, vou verificar'),
                  ),
                ),
              )
            : null,
        body: ListView(
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
          children: [
            _Header(controller: controller, alert: alert),
            const SectionTitle('O que fazer'),
            const _Advice(1, 'Ligue ou vá ter com a pessoa.'),
            const _Advice(
              2,
              'Se não responder, estiver ferida ou não se conseguir levantar, '
              'ligue 112.',
            ),
            const _Advice(3, 'Não a levante à força.'),
            const SizedBox(height: 16),
            OutlinedButton.icon(
              onPressed: () => _call(context, '112'),
              icon: const Icon(Icons.emergency_outlined),
              label: const Text('Ligar 112'),
            ),
            if (others.isNotEmpty) ...[
              const SectionTitle('Os outros cuidadores'),
              Text(
                others.length == 1
                    ? '${others.single.displayName} também recebeu este alerta. '
                          'Combinem quem vai ver a pessoa.'
                    : 'Também receberam este alerta: '
                          '${others.map((item) => item.displayName).join(', ')}. '
                          'Combinem quem vai ver a pessoa.',
              ),
              const SizedBox(height: 10),
              for (final other in others)
                if (other.phone case final phone?)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: FilledButton.tonalIcon(
                      onPressed: () => _call(context, phone),
                      icon: const Icon(Icons.call),
                      label: Text('Ligar a ${other.displayName}'),
                    ),
                  ),
            ] else if (linked)
              const Padding(
                padding: EdgeInsets.only(top: 12),
                child: NoticeBox(
                  'É o único cuidador desta sala. Outra pessoa pode juntar-se: '
                  'basta configurar o recetor na app dela, com o código da '
                  'etiqueta.',
                  icon: Icons.group_outlined,
                ),
              ),
            const SectionTitle('Foi mesmo uma queda?'),
            const Text('Responda quando souber. Pode mudar depois.'),
            const SizedBox(height: 10),
            Wrap(
              spacing: 8,
              runSpacing: 4,
              children: [
                for (final outcome in AlertOutcome.values)
                  ChoiceChip(
                    label: Text(outcome.label),
                    selected: alert.outcome == outcome,
                    onSelected: (_) => controller.setOutcome(eventId, outcome),
                  ),
              ],
            ),
            const SizedBox(height: 24),
            TechnicalInfo({
              'Ocorrência': alert.eventId,
              'Recetor': alert.deviceId ?? '',
              'Sala': alert.roomId,
              'Avaliação': alert.severity ?? '',
              'Hora (UTC)': alert.occurredAt.toIso8601String(),
              'Vindo do histórico': alert.fromHistory ? 'sim' : 'não',
            }),
          ],
        ),
      );
    },
  );
}

class _Header extends StatelessWidget {
  const _Header({required this.controller, required this.alert});

  final AppController controller;
  final Alert alert;

  @override
  Widget build(BuildContext context) {
    final (icon, tone, label) = alertStatus(alert);
    final theme = Theme.of(context).textTheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                IconBadge(icon, tone: tone, size: 56),
                const SizedBox(width: 16),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Possível queda',
                        style: theme.headlineSmall?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      Text(label),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            _Line(Icons.meeting_room_outlined, alert.roomName),
            _Line(
              Icons.schedule,
              '${dayLabel(context, alert.occurredAt, controller.now())}, '
              '${timeLabel(alert.occurredAt)} '
              '(${ago(alert.occurredAt, controller.now())})',
            ),
            _Line(Icons.accessibility_new, severityLabel(alert.severity)),
            if (alert.isDemo)
              const _Line(Icons.science_outlined, 'Alerta de demonstração'),
          ],
        ),
      ),
    );
  }
}

class _Line extends StatelessWidget {
  const _Line(this.icon, this.text);

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 4),
    child: Row(
      children: [
        Icon(icon, size: 20),
        const SizedBox(width: 12),
        Expanded(
          child: Text(text, style: Theme.of(context).textTheme.bodyLarge),
        ),
      ],
    ),
  );
}

class _Advice extends StatelessWidget {
  const _Advice(this.number, this.text);

  final int number;
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 4),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          '$number.',
          style: Theme.of(
            context,
          ).textTheme.bodyLarge?.copyWith(fontWeight: FontWeight.w700),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Text(text, style: Theme.of(context).textTheme.bodyLarge),
        ),
      ],
    ),
  );
}
