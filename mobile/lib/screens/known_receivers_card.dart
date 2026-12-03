import 'package:flutter/material.dart';

import '../services/receiver_repository.dart';

/// Recetores que este telemóvel configurou e que a API não mostra.
class KnownReceiversCard extends StatelessWidget {
  const KnownReceiversCard({
    super.key,
    required this.receivers,
    required this.onForget,
  });

  final List<KnownReceiver> receivers;
  final ValueChanged<KnownReceiver> onForget;

  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text(
            'Recetores neste telemóvel',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 4),
          const Text(
            'Já foram configurados. Os alertas só chegam quando estiverem '
            'associados à sua conta.',
          ),
          for (final receiver in receivers)
            ListTile(
              contentPadding: EdgeInsets.zero,
              leading: const Icon(Icons.sensors),
              title: Text(
                receiver.roomName.isEmpty ? 'Sala sem nome' : receiver.roomName,
              ),
              subtitle: Text(receiver.deviceId),
              trailing: IconButton(
                tooltip: 'Esquecer neste telemóvel',
                onPressed: () => onForget(receiver),
                icon: const Icon(Icons.delete_outline),
              ),
            ),
        ],
      ),
    ),
  );
}
