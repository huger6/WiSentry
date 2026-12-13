// Definições: conta, notificações, testes e informação técnica.

import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/material.dart';
import 'package:permission_handler/permission_handler.dart';

import '../services/app_controller.dart';
import '../services/room_store.dart';
import '../widgets/common.dart';
import 'actions.dart';
import 'room_page.dart';

class SettingsTab extends StatelessWidget {
  const SettingsTab({super.key, required this.controller, this.onSignOut});

  final AppController controller;
  final Future<void> Function()? onSignOut;

  Future<void> _signOut(BuildContext context) async {
    final leave = await confirm(
      context,
      title: 'Terminar sessão?',
      text: 'Este telemóvel deixa de receber alertas.',
      yes: 'Terminar',
    );
    if (leave) await onSignOut?.call();
  }

  Future<void> _testNotification(BuildContext context) async {
    try {
      await controller.notifications.showTest();
    } on Exception catch (error) {
      if (context.mounted) showMessage(context, '$error');
    }
  }

  @override
  Widget build(BuildContext context) {
    final notifications = controller.notifications;
    final phone = controller.profile?.phone;
    return Scaffold(
      appBar: AppBar(title: const Text('Definições')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
        children: [
          const SectionTitle('Conta'),
          ActionTile(
            icon: Icons.person_outline,
            title: controller.demo
                ? 'Demonstração'
                : controller.email ?? 'A verificar…',
            subtitle: controller.demo
                ? 'Sem ligação ao servidor.'
                : controller.error ?? 'Ligado ao servidor.',
          ),
          if (!controller.demo) ...[
            const SizedBox(height: 10),
            ActionTile(
              icon: Icons.phone_outlined,
              title: 'O seu número',
              subtitle:
                  phone ??
                  'Para os outros cuidadores dos seus recetores lhe poderem '
                      'ligar.',
              onTap: controller.profile == null
                  ? null
                  : () => editPhone(context, controller),
            ),
          ],
          if (onSignOut != null) ...[
            const SizedBox(height: 10),
            ActionTile(
              icon: Icons.logout,
              title: 'Terminar sessão',
              onTap: () => _signOut(context),
            ),
          ],
          const SectionTitle('Avisos'),
          ActionTile(
            icon: notifications.blocked
                ? Icons.notifications_off_outlined
                : Icons.notifications_active_outlined,
            tone: notifications.blocked ? Tone.warning : Tone.info,
            title: 'Notificações',
            subtitle: notifications.blocked
                ? 'Desligadas. Toque para as ligar.'
                : 'Som e permissões, nas definições do telemóvel.',
            onTap: openAppSettings,
          ),
          const SizedBox(height: 10),
          ActionTile(
            icon: Icons.campaign_outlined,
            title: 'Testar a notificação',
            subtitle: 'Confirme que a vê e a ouve.',
            onTap: () => _testNotification(context),
          ),
          const SectionTitle('Experimentar'),
          ActionTile(
            icon: Icons.science_outlined,
            title: 'Simular uma queda',
            subtitle: 'Cria um alerta fictício neste telemóvel.',
            onTap: () async {
              await controller.simulate();
              if (context.mounted) {
                showMessage(context, 'Alerta de demonstração criado.');
              }
            },
          ),
          if (controller.alerts.any((alert) => alert.isDemo)) ...[
            const SizedBox(height: 10),
            ActionTile(
              icon: Icons.delete_sweep_outlined,
              title: 'Apagar os alertas de demonstração',
              onTap: controller.deleteDemos,
            ),
          ],
          if (controller.demo) ...[
            const SizedBox(height: 10),
            ActionTile(
              icon: Icons.straighten,
              title: 'Experimentar as dimensões da sala',
              subtitle: 'Fica guardada só neste telemóvel.',
              onTap: () => openRoomPage(
                context,
                controller.roomStore(ReceiverRoomStore.demoId),
              ),
            ),
          ],
          const SizedBox(height: 24),
          TechnicalInfo(title: 'Informação para programadores', {
            'API':
                controller.api?.address ?? 'não usada (sessão de demonstração)',
            'Última resposta da API': switch (controller.refreshedAt) {
              final time? => ago(time, controller.now()),
              null => 'nenhuma',
            },
            'Erro': controller.error ?? 'nenhum',
            'Firebase': switch (controller.firebaseReady) {
              null => 'a verificar',
              true => 'ativo',
              false => 'não configurado',
            },
            'Permissão de notificações': _permission(
              notifications.notificationAuthorizationStatus,
            ),
            'Token FCM': notifications.fcmToken == null
                ? 'indisponível'
                : 'obtido',
            'Erro do FCM': ?notifications.fcmTokenError,
            'Alertas guardados': '${controller.alerts.length}',
          }),
        ],
      ),
    );
  }

  static String _permission(AuthorizationStatus? status) => switch (status) {
    AuthorizationStatus.authorized => 'autorizada',
    AuthorizationStatus.provisional => 'provisória',
    AuthorizationStatus.denied => 'negada',
    AuthorizationStatus.deniedPermanently => 'negada permanentemente',
    AuthorizationStatus.notDetermined => 'não determinada',
    null => 'desconhecida',
  };
}
