// Lista dos recetores e o estado de cada um.

import 'package:flutter/material.dart';

import '../services/app_controller.dart';
import '../widgets/common.dart';
import 'actions.dart';

class ReceiversTab extends StatelessWidget {
  const ReceiversTab({super.key, required this.controller});

  final AppController controller;

  @override
  Widget build(BuildContext context) {
    final receivers = controller.receivers;
    return Scaffold(
      appBar: AppBar(title: const Text('Recetores')),
      floatingActionButton: receivers.isEmpty
          ? null
          : FloatingActionButton.extended(
              onPressed: () => openSetup(context, controller),
              icon: const Icon(Icons.add),
              label: const Text('Configurar'),
            ),
      body: RefreshIndicator(
        onRefresh: controller.resume,
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
          children: [
            if (receivers.isEmpty)
              EmptyState(
                icon: Icons.sensors,
                title: 'Ainda não há recetores',
                text:
                    'Ligue um recetor à corrente. A app guia-o passo a passo, '
                    'em cerca de 5 minutos.',
                action: FilledButton.icon(
                  onPressed: () => openSetup(context, controller),
                  icon: const Icon(Icons.add),
                  label: const Text('Configurar recetor'),
                ),
              ),
            for (final receiver in receivers) ...[
              ReceiverTile(controller: controller, receiver: receiver),
              if (receiver.roomDescribed == false)
                Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: NoticeBox(
                    'Ajudam a detetar melhor. Demora 3 minutos.',
                    icon: Icons.straighten,
                    title: 'Faltam as dimensões da sala',
                    action: 'Medir agora',
                    onAction: () => openRoom(context, controller, receiver),
                  ),
                ),
              const SizedBox(height: 12),
            ],
          ],
        ),
      ),
    );
  }
}

class ReceiverTile extends StatelessWidget {
  const ReceiverTile({
    super.key,
    required this.controller,
    required this.receiver,
  });

  final AppController controller;
  final Receiver receiver;

  @override
  Widget build(BuildContext context) {
    final (icon, tone, text) = receiverStatus(receiver, controller.now());
    return ActionTile(
      icon: icon,
      tone: tone,
      title: receiver.roomName,
      subtitle: text,
      onTap: () => openReceiver(context, controller, receiver),
    );
  }
}

/// Como está um recetor: ícone, cor e texto.
(IconData, Tone, String) receiverStatus(Receiver receiver, DateTime now) {
  final device = receiver.device;
  if (device == null) {
    return (Icons.link_off, Tone.info, 'Configurado neste telemóvel');
  }
  final seen = device.lastSeen;
  if (seen == null) {
    return (Icons.sensors_off, Tone.warning, 'Ainda sem sinal');
  }
  if (!device.isOnline(now)) {
    return (Icons.sensors_off, Tone.warning, 'Sem sinal ${ago(seen, now)}');
  }
  if (device.problem case final problem?) {
    return (Icons.warning_amber, Tone.warning, problem);
  }
  if (device.heartbeat['state'] == 'warming_up') {
    return (Icons.sensors, Tone.ok, 'A preparar a deteção');
  }
  return (Icons.sensors, Tone.ok, 'A vigiar · sinal ${ago(seen, now)}');
}
