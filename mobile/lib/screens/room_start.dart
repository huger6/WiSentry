// Primeiro ecrã das dimensões da sala: para que servem e como as recolher.

import 'package:flutter/material.dart';

import '../models/room_description.dart';
import '../widgets/common.dart';
import 'room_plan.dart';

/// Porque vale a pena. Usado também na configuração.
const roomBenefit =
    'O sinal Wi-Fi comporta-se de forma diferente em cada sala. As medidas vão '
    'ajudar a escolher a deteção certa para a sua, com mais quedas apanhadas e '
    'menos falsos alarmes.';

final _example = RoomDescription.empty(4.6, 3.6).copyWith(
  receiver: const RoomBoard(x: 4.3, y: 0.5),
  emitter: const RoomBoard(x: 0.3, y: 3.2),
  usualArea: () => const RoomArea(1.6, 1.2, 1.5, 1.2),
  furniture: const [
    RoomFurniture(
      FurnitureKind.sofa,
      RoomArea(1.5, 2.7, 2, 0.8),
      0.8,
      FurnitureMaterial.fabric,
    ),
  ],
);

/// Desenho de exemplo, só para mostrar o que se vai recolher.
class RoomExample extends StatelessWidget {
  const RoomExample({super.key, this.height = 190});

  final double height;

  @override
  Widget build(BuildContext context) => IgnorePointer(
    child: ExcludeSemantics(
      child: SizedBox(
        height: height,
        child: RoomPlan(
          room: _example,
          selected: null,
          onSelect: (_) {},
          onMove: (_, _) {},
        ),
      ),
    ),
  );
}

class RoomBenefits extends StatelessWidget {
  const RoomBenefits({super.key});

  @override
  Widget build(BuildContext context) => const Column(
    children: [
      NoticeBox(
        roomBenefit,
        tone: Tone.ok,
        icon: Icons.trending_up,
        title: 'Ajuda a detetar melhor',
      ),
      SizedBox(height: 10),
      _Point(Icons.timer_outlined, 'Demora cerca de 3 minutos.'),
      _Point(Icons.edit_outlined, 'Pode mudar tudo mais tarde.'),
      _Point(
        Icons.lock_outline,
        'Só os cuidadores desta sala veem as medidas.',
      ),
    ],
  );
}

class _Point extends StatelessWidget {
  const _Point(this.icon, this.text);

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 4, horizontal: 4),
    child: Row(
      children: [
        Icon(
          icon,
          size: 20,
          color: Theme.of(context).colorScheme.onSurfaceVariant,
        ),
        const SizedBox(width: 12),
        Expanded(child: Text(text)),
      ],
    ),
  );
}

class RoomStart extends StatelessWidget {
  const RoomStart({
    super.key,
    required this.cameraSupported,
    required this.onCamera,
    required this.onManual,
    this.error,
  });

  /// Nulo enquanto não se sabe.
  final bool? cameraSupported;
  final VoidCallback onCamera;
  final VoidCallback onManual;
  final String? error;

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
    children: [
      const RoomExample(),
      const SizedBox(height: 12),
      const RoomBenefits(),
      if (error case final message?) ...[
        const SizedBox(height: 12),
        NoticeBox(message, tone: Tone.warning),
      ],
      const SectionTitle('Como quer medir?'),
      ActionTile(
        icon: Icons.view_in_ar,
        tone: Tone.ok,
        title: 'Com a câmara (mais fácil)',
        subtitle: switch (cameraSupported) {
          null => 'A verificar se este telemóvel consegue…',
          false => 'Este telemóvel não consegue medir com a câmara.',
          true =>
            'Aponte para o fundo de cada parede e encoste o telemóvel ao '
                'recetor e ao router. A câmara só mede: nenhuma imagem é '
                'guardada.',
        },
        onTap: cameraSupported == true ? onCamera : null,
      ),
      const SizedBox(height: 10),
      ActionTile(
        icon: Icons.straighten,
        title: 'Escrever as medidas',
        subtitle:
            'Com uma fita métrica, ou a contar passos. Um erro de 10 '
            'centímetros não faz mal.',
        onTap: onManual,
      ),
    ],
  );
}
