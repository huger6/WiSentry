// Histórico de alertas, por dia, com filtros.

import 'package:flutter/material.dart';

import '../models/alert.dart';
import '../services/app_controller.dart';
import '../widgets/common.dart';
import 'actions.dart';

enum _Filter {
  all('Todos'),
  pending('Por ver'),
  falls('Quedas'),
  falseAlarms('Falsos alarmes');

  const _Filter(this.label);

  final String label;

  bool accepts(Alert alert) => switch (this) {
    all => true,
    pending => alert.pending,
    falls => alert.outcome == AlertOutcome.fall,
    falseAlarms => alert.outcome == AlertOutcome.falseAlarm,
  };
}

class AlertsTab extends StatefulWidget {
  const AlertsTab({super.key, required this.controller});

  final AppController controller;

  @override
  State<AlertsTab> createState() => _AlertsTabState();
}

class _AlertsTabState extends State<AlertsTab> {
  _Filter _filter = _Filter.all;

  /// Só esta sala. Nulo para todas.
  String? _room;

  Future<void> _acknowledgeAll() async {
    final accepted = await confirm(
      context,
      title: 'Marcar todos como vistos?',
      text:
          'Faça-o só se já sabe que está tudo bem. Deixam de aparecer como '
          'alertas por ver.',
      yes: 'Marcar',
    );
    if (accepted) await widget.controller.acknowledgeAll();
  }

  @override
  Widget build(BuildContext context) {
    final controller = widget.controller;
    final rooms = {for (final alert in controller.alerts) alert.roomName};
    // A sala escolhida pode já não ter alertas.
    final room = rooms.contains(_room) ? _room : null;
    final shown = [
      for (final alert in controller.alerts)
        if (_filter.accepts(alert) && (room == null || alert.roomName == room))
          alert,
    ];
    // Uma lista só com cabeçalhos de dia e alertas, para não desenhar o que não se vê.
    final rows = <Object>[];
    for (final (index, alert) in shown.indexed) {
      if (index == 0 ||
          dayOf(alert.occurredAt) != dayOf(shown[index - 1].occurredAt)) {
        rows.add(dayLabel(context, alert.occurredAt, controller.now()));
      }
      rows.add(alert);
    }
    return Scaffold(
      appBar: AppBar(
        title: const Text('Alertas'),
        actions: [
          if (controller.pendingAlerts.isNotEmpty)
            IconButton(
              tooltip: 'Marcar todos como vistos',
              onPressed: _acknowledgeAll,
              icon: const Icon(Icons.done_all),
            ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: controller.resume,
        child: CustomScrollView(
          physics: const AlwaysScrollableScrollPhysics(),
          slivers: [
            SliverPadding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              sliver: SliverToBoxAdapter(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (controller.alerts.isNotEmpty) _Summary(controller),
                    const SizedBox(height: 12),
                    Wrap(
                      spacing: 8,
                      runSpacing: 4,
                      children: [
                        for (final filter in _Filter.values)
                          ChoiceChip(
                            label: Text(
                              filter == _Filter.pending &&
                                      controller.pendingAlerts.isNotEmpty
                                  ? '${filter.label} '
                                        '(${controller.pendingAlerts.length})'
                                  : filter.label,
                            ),
                            selected: _filter == filter,
                            onSelected: (_) => setState(() => _filter = filter),
                          ),
                      ],
                    ),
                    if (rooms.length > 1) ...[
                      const SizedBox(height: 4),
                      DropdownButton<String?>(
                        value: room,
                        isExpanded: true,
                        onChanged: (value) => setState(() => _room = value),
                        items: [
                          const DropdownMenuItem(child: Text('Todas as salas')),
                          for (final name in rooms)
                            DropdownMenuItem(value: name, child: Text(name)),
                        ],
                      ),
                    ],
                  ],
                ),
              ),
            ),
            if (rows.isEmpty)
              SliverToBoxAdapter(
                child: EmptyState(
                  icon: Icons.notifications_none,
                  title: controller.alerts.isEmpty
                      ? 'Ainda não houve alertas'
                      : 'Nenhum alerta com este filtro',
                  text: controller.alerts.isEmpty
                      ? 'Quando um recetor detetar uma possível queda, aparece '
                            'aqui.'
                      : 'Escolha outro filtro para ver os restantes.',
                ),
              )
            else
              SliverPadding(
                padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
                sliver: SliverList.builder(
                  itemCount: rows.length,
                  itemBuilder: (context, index) => switch (rows[index]) {
                    final Alert alert => Padding(
                      padding: const EdgeInsets.only(bottom: 10),
                      child: AlertTile(controller: controller, alert: alert),
                    ),
                    final day => SectionTitle('$day'),
                  },
                ),
              ),
          ],
        ),
      ),
    );
  }
}

/// Os últimos 7 dias em três números.
class _Summary extends StatelessWidget {
  const _Summary(this.controller);

  final AppController controller;

  @override
  Widget build(BuildContext context) {
    final start = controller.now().subtract(const Duration(days: 7));
    final recent = [
      for (final alert in controller.alerts)
        if (!alert.isDemo && alert.occurredAt.isAfter(start)) alert,
    ];
    int count(AlertOutcome outcome) =>
        recent.where((alert) => alert.outcome == outcome).length;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Últimos 7 dias',
              style: Theme.of(context).textTheme.labelLarge,
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                _Number(recent.length, 'alertas'),
                _Number(count(AlertOutcome.fall), 'quedas'),
                _Number(count(AlertOutcome.falseAlarm), 'falsos alarmes'),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _Number extends StatelessWidget {
  const _Number(this.value, this.label);

  final int value;
  final String label;

  @override
  Widget build(BuildContext context) => Expanded(
    child: Column(
      children: [
        Text(
          '$value',
          style: Theme.of(
            context,
          ).textTheme.headlineMedium?.copyWith(fontWeight: FontWeight.w700),
        ),
        Text(label, textAlign: TextAlign.center),
      ],
    ),
  );
}

class AlertTile extends StatelessWidget {
  const AlertTile({
    super.key,
    required this.controller,
    required this.alert,
    this.showDay = false,
  });

  final AppController controller;
  final Alert alert;

  /// Escreve também o dia. No histórico já está no cabeçalho.
  final bool showDay;

  @override
  Widget build(BuildContext context) {
    final (icon, tone, label) = alertStatus(alert);
    final time = timeLabel(alert.occurredAt);
    final day = dayLabel(context, alert.occurredAt, controller.now());
    return ActionTile(
      icon: icon,
      tone: tone,
      title: alert.roomName,
      subtitle:
          '${showDay ? '$day, ' : ''}$time · $label'
          '${alert.isDemo ? '\nDemonstração' : ''}',
      onTap: () => openAlert(context, controller, alert),
    );
  }
}

/// Como está um alerta: ícone, cor e texto.
(IconData, Tone, String) alertStatus(Alert alert) => switch (alert) {
  _ when alert.pending => (Icons.warning_amber, Tone.danger, 'Por ver'),
  Alert(outcome: AlertOutcome.fall) => (
    Icons.personal_injury_outlined,
    Tone.warning,
    'Foi uma queda',
  ),
  Alert(outcome: AlertOutcome.falseAlarm) => (
    Icons.thumb_up_outlined,
    Tone.ok,
    'Falso alarme',
  ),
  Alert(acknowledged: true) => (Icons.check, Tone.ok, 'Visto'),
  _ => (Icons.history, Tone.info, 'Não confirmado'),
};
