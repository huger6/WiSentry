// Início: diz num relance se está tudo bem, se há um alerta, ou o que falta fazer.

import 'package:flutter/material.dart';

import '../models/alert.dart';
import '../services/app_controller.dart';
import '../theme.dart';
import '../widgets/common.dart';
import 'actions.dart';
import 'alerts_tab.dart';
import 'receivers_tab.dart';

class HomeTab extends StatelessWidget {
  const HomeTab({
    super.key,
    required this.controller,
    required this.onShowAlerts,
    required this.onShowReceivers,
  });

  final AppController controller;
  final VoidCallback onShowAlerts;
  final VoidCallback onShowReceivers;

  @override
  Widget build(BuildContext context) {
    final pending = controller.pendingAlerts;
    final todos = controller.todos;
    final receivers = controller.receivers;
    final status = StatusColors.of(context);
    final alarm = pending.isNotEmpty;
    return Scaffold(
      // Com um alerta por ver, todo o ecrã muda de cor.
      backgroundColor: alarm ? status.dangerContainer : null,
      appBar: AppBar(
        title: const Text('WiSentry'),
        backgroundColor: alarm ? status.dangerContainer : null,
        actions: [
          if (controller.demo)
            const Padding(
              padding: EdgeInsets.only(right: 16),
              child: Chip(
                avatar: Icon(Icons.science_outlined, size: 18),
                label: Text('Demonstração'),
              ),
            ),
        ],
      ),
      body: controller.loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: controller.resume,
              child: ListView(
                physics: const AlwaysScrollableScrollPhysics(),
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
                children: [
                  if (alarm)
                    _AlarmCard(
                      controller: controller,
                      pending: pending,
                      onShowAlerts: onShowAlerts,
                    )
                  else
                    _StatusCard(controller: controller, todos: todos),
                  if (todos.isNotEmpty) ...[
                    const SectionTitle('Por fazer'),
                    for (final todo in todos)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 10),
                        child: ActionTile(
                          icon: todoIcon(todo.kind),
                          tone: todo.serious ? Tone.warning : Tone.info,
                          title: todo.title,
                          subtitle: todo.text,
                          onTap: () => openTodo(context, controller, todo),
                        ),
                      ),
                  ],
                  if (receivers.isNotEmpty) ...[
                    SectionTitle(
                      'Recetores',
                      action: TextButton(
                        onPressed: onShowReceivers,
                        child: const Text('Ver todos'),
                      ),
                    ),
                    for (final receiver in receivers.take(3))
                      Padding(
                        padding: const EdgeInsets.only(bottom: 10),
                        child: ReceiverTile(
                          controller: controller,
                          receiver: receiver,
                        ),
                      ),
                  ],
                  if (controller.alerts.isNotEmpty) ...[
                    SectionTitle(
                      'Últimos alertas',
                      action: TextButton(
                        onPressed: onShowAlerts,
                        child: const Text('Histórico'),
                      ),
                    ),
                    for (final alert in controller.alerts.take(3))
                      Padding(
                        padding: const EdgeInsets.only(bottom: 10),
                        child: AlertTile(
                          controller: controller,
                          alert: alert,
                          showDay: true,
                        ),
                      ),
                  ],
                ],
              ),
            ),
    );
  }
}

/// Um alerta por ver: ocupa o topo do ecrã até alguém o abrir.
class _AlarmCard extends StatelessWidget {
  const _AlarmCard({
    required this.controller,
    required this.pending,
    required this.onShowAlerts,
  });

  final AppController controller;
  final List<Alert> pending;
  final VoidCallback onShowAlerts;

  @override
  Widget build(BuildContext context) {
    final alert = pending.first;
    final status = StatusColors.of(context);
    final text = Theme.of(context).textTheme;
    final white = status.onDanger;
    return Card(
      color: status.danger,
      child: Padding(
        padding: const EdgeInsets.all(22),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Icon(Icons.warning_amber, color: white, size: 44),
                const SizedBox(width: 14),
                Expanded(
                  child: Text(
                    'Possível queda',
                    style: text.headlineMedium?.copyWith(
                      color: white,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            Text(
              alert.roomName,
              style: text.titleLarge?.copyWith(color: white),
            ),
            Text(
              '${ago(alert.occurredAt, controller.now())} '
              '(${timeLabel(alert.occurredAt)})'
              '${alert.isDemo ? ' · demonstração' : ''}',
              style: text.bodyLarge?.copyWith(color: white),
            ),
            const SizedBox(height: 4),
            Text(
              severityLabel(alert.severity),
              style: text.bodyLarge?.copyWith(
                color: white,
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: 18),
            FilledButton(
              style: FilledButton.styleFrom(
                backgroundColor: white,
                foregroundColor: status.danger,
              ),
              onPressed: () => openAlert(context, controller, alert),
              child: const Text('Ver o que fazer'),
            ),
            if (pending.length > 1)
              TextButton(
                style: TextButton.styleFrom(foregroundColor: white),
                onPressed: onShowAlerts,
                child: Text('E mais ${pending.length - 1} por ver'),
              ),
          ],
        ),
      ),
    );
  }
}

class _StatusCard extends StatelessWidget {
  const _StatusCard({required this.controller, required this.todos});

  final AppController controller;
  final List<Todo> todos;

  @override
  Widget build(BuildContext context) {
    final serious = todos.where((item) => item.serious).length;
    final receivers = controller.receivers;
    final (tone, icon, title, text) = switch (null) {
      _ when receivers.isEmpty && !_waiting => (
        Tone.info,
        Icons.waving_hand_outlined,
        'Bem-vindo ao WiSentry',
        'Deteta quedas pelo sinal Wi-Fi, sem câmaras e sem nada no corpo.',
      ),
      _ when serious > 0 => (
        Tone.warning,
        Icons.error_outline,
        'Precisa da sua atenção',
        serious == 1
            ? 'Há 1 coisa a resolver.'
            : 'Há $serious coisas a resolver.',
      ),
      _ when _waiting => (
        Tone.info,
        Icons.hourglass_empty,
        'A verificar…',
        'A contactar o servidor.',
      ),
      _ when controller.demo => (
        Tone.info,
        Icons.science_outlined,
        'Sessão de demonstração',
        'Sem ligação ao servidor: os recetores não enviam alertas.',
      ),
      _ => (
        Tone.ok,
        Icons.verified_user_outlined,
        'Está tudo bem',
        controller.working == 1
            ? '1 recetor a vigiar.'
            : '${controller.working} recetores a vigiar.',
      ),
    };
    final (background, foreground) = toneColors(context, tone);
    final theme = Theme.of(context).textTheme;
    return Card(
      color: background,
      child: Padding(
        padding: const EdgeInsets.all(22),
        child: Row(
          children: [
            Icon(icon, size: 52, color: foreground),
            const SizedBox(width: 18),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: theme.headlineSmall?.copyWith(
                      color: foreground,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    text,
                    style: theme.bodyLarge?.copyWith(color: foreground),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  /// A API ainda não respondeu desde que a app abriu.
  bool get _waiting => !controller.demo && controller.refreshedAt == null;
}
