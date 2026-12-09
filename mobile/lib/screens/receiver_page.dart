// Um recetor: estado, dimensões da sala e o que se pode fazer com ele.

import 'dart:convert';

import 'package:flutter/material.dart';

import '../services/app_controller.dart';
import '../services/backend_api.dart';
import '../services/native_tools.dart';
import '../widgets/common.dart';
import 'actions.dart';
import 'receivers_tab.dart';
import 'room_start.dart';

class ReceiverPage extends StatelessWidget {
  const ReceiverPage({
    super.key,
    required this.controller,
    required this.deviceId,
    this.tools = const NativeTools(),
  });

  final AppController controller;
  final String deviceId;
  final NativeTools tools;

  Future<void> _call(BuildContext context, String phone) async {
    final opened = await tools.dial(phone);
    if (!opened && context.mounted) {
      showMessage(context, 'Não foi possível abrir o telefone. Ligue $phone.');
    }
  }

  Future<void> _rename(BuildContext context, Receiver receiver) async {
    final name = await showDialog<String>(
      context: context,
      builder: (context) => _RenameDialog(name: receiver.roomName),
    );
    if (name == null || name == receiver.roomName) return;
    try {
      await controller.rename(receiver, name);
    } on BackendApiException catch (error) {
      if (context.mounted) showMessage(context, error.message);
    }
  }

  Future<void> _remove(BuildContext context, Receiver receiver) async {
    final remove = await confirm(
      context,
      title: 'Remover "${receiver.roomName}"?',
      text: receiver.linked
          ? 'Deixa de receber os alertas desta sala. O recetor continua a '
                'detetar quedas e os outros cuidadores continuam a ser avisados.'
          : 'Sai da lista deste telemóvel. O recetor não muda.',
      yes: 'Remover',
    );
    if (!remove) return;
    try {
      await controller.remove(receiver);
      if (context.mounted) Navigator.of(context).pop();
    } on BackendApiException catch (error) {
      if (context.mounted) showMessage(context, error.message);
    }
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: controller,
    builder: (context, _) {
      final receiver = controller.receivers
          .where((item) => item.deviceId == deviceId)
          .firstOrNull;
      return Scaffold(
        appBar: AppBar(title: Text(receiver?.roomName ?? 'Recetor')),
        body: receiver == null
            ? const Center(child: Text('Este recetor já não está na lista.'))
            : RefreshIndicator(
                onRefresh: controller.resume,
                child: ListView(
                  physics: const AlwaysScrollableScrollPhysics(),
                  padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
                  children: _build(context, receiver),
                ),
              ),
      );
    },
  );

  List<Widget> _build(BuildContext context, Receiver receiver) {
    final (icon, tone, text) = receiverStatus(receiver, controller.now());
    final heartbeat = receiver.device?.heartbeat ?? const <String, dynamic>{};
    final rssi = heartbeat['rssi'];
    return [
      ActionTile(icon: icon, tone: tone, title: 'Estado', subtitle: text),
      if (receiver.linked && rssi is int) ...[
        const SizedBox(height: 10),
        ActionTile(
          icon: Icons.wifi,
          tone: rssi >= -70 ? Tone.ok : Tone.warning,
          title: 'Sinal Wi-Fi',
          subtitle: switch (rssi) {
            >= -55 => 'Muito bom',
            >= -70 => 'Bom',
            >= -80 => 'Fraco: aproxime o recetor do router',
            _ => 'Muito fraco: aproxime o recetor do router',
          },
        ),
      ],
      if (!receiver.linked && !controller.demo) ...[
        const SizedBox(height: 10),
        NoticeBox(
          'Os alertas só chegam quando o recetor estiver na sua conta.',
          tone: Tone.warning,
          icon: Icons.link_off,
          action: 'Configurar outra vez',
          onAction: () => openSetup(context, controller),
        ),
      ],
      const SectionTitle('Dimensões da sala'),
      if (receiver.roomDescribed == true)
        ActionTile(
          icon: Icons.straighten,
          tone: Tone.ok,
          title: 'Guardadas',
          subtitle: 'Toque para ver ou mudar.',
          onTap: () => openRoom(context, controller, receiver),
        )
      else ...[
        const NoticeBox(
          roomBenefit,
          icon: Icons.trending_up,
          title: 'Ajuda a detetar melhor',
        ),
        const SizedBox(height: 10),
        FilledButton.icon(
          onPressed: () => openRoom(context, controller, receiver),
          icon: const Icon(Icons.straighten),
          label: const Text('Medir a sala'),
        ),
      ],
      if (receiver.linked) ..._caregivers(context, receiver),
      const SectionTitle('Opções'),
      ActionTile(
        icon: Icons.edit_outlined,
        title: 'Mudar o nome da sala',
        onTap: () => _rename(context, receiver),
      ),
      const SizedBox(height: 10),
      ActionTile(
        icon: Icons.tune,
        title: 'Configurar outra vez',
        subtitle: 'Wi-Fi, modelo e atualizações.',
        onTap: () => openSetup(context, controller),
      ),
      const SizedBox(height: 10),
      ActionTile(
        icon: Icons.delete_outline,
        title: receiver.linked
            ? 'Remover da minha conta'
            : 'Esquecer neste telemóvel',
        onTap: () => _remove(context, receiver),
      ),
      const SizedBox(height: 24),
      TechnicalInfo({
        'Recetor': receiver.deviceId,
        'Último sinal':
            receiver.device?.lastSeen?.toLocal().toString().split('.').first ??
            '',
        for (final entry in _labels.entries)
          if (heartbeat[entry.key] case final value?) entry.value: '$value',
      }),
    ];
  }

  /// Quem recebe os alertas deste recetor. Quem tem a app não liga a si mesmo.
  List<Widget> _caregivers(BuildContext context, Receiver receiver) {
    final others = receiver.device?.otherCaregivers ?? const [];
    final phone = controller.profile?.phone;
    return [
      const SectionTitle('Quem recebe os alertas'),
      ActionTile(
        icon: Icons.person,
        tone: Tone.ok,
        title: 'Você',
        subtitle: phone ?? 'Sem número: toque para o juntar.',
        onTap: others.isEmpty || controller.profile == null
            ? null
            : () => editPhone(context, controller),
      ),
      for (final other in others) ...[
        const SizedBox(height: 10),
        ActionTile(
          icon: Icons.person_outline,
          title: other.displayName,
          subtitle: other.phone ?? 'Não deixou o número.',
          trailing: switch (other.phone) {
            final number? => IconButton(
              tooltip: 'Ligar a ${other.displayName}',
              onPressed: () => _call(context, number),
              icon: const Icon(Icons.call),
            ),
            null => null,
          },
        ),
      ],
      const SizedBox(height: 10),
      Text(
        'Para juntar outra pessoa, ela configura este recetor na app dela, com o '
        'código da etiqueta e "Associar à minha conta". Os alertas chegam a '
        'todos.',
        style: Theme.of(context).textTheme.bodySmall,
      ),
    ];
  }

  static const _labels = {
    'state': 'Estado',
    'firmware': 'Firmware',
    'model_id': 'Modelo',
    'model_source': 'Origem do modelo',
    'rssi': 'Sinal (dBm)',
    'wifi_channel': 'Canal Wi-Fi',
    'csi_rate_hz': 'Amostras por segundo',
    'uptime_s': 'Ligado há (s)',
    'reset_reason': 'Último arranque',
    'warnings': 'Avisos',
    'pending_events': 'Alertas por enviar',
    'last_error': 'Último erro',
    'free_heap': 'Memória livre',
  };
}

class _RenameDialog extends StatefulWidget {
  const _RenameDialog({required this.name});

  final String name;

  @override
  State<_RenameDialog> createState() => _RenameDialogState();
}

class _RenameDialogState extends State<_RenameDialog> {
  late final _name = TextEditingController(text: widget.name);
  String? _error;

  @override
  void dispose() {
    _name.dispose();
    super.dispose();
  }

  void _submit() {
    final name = _name.text.trim();
    // O mesmo limite do recetor e da API.
    if (name.isEmpty || utf8.encode(name).length > 48) {
      setState(() => _error = 'Escreva um nome mais curto, até 48 letras.');
    } else {
      Navigator.of(context).pop(name);
    }
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: const Text('Nome da sala'),
    content: TextField(
      controller: _name,
      autofocus: true,
      onSubmitted: (_) => _submit(),
      decoration: InputDecoration(
        helperText: 'Aparece nos alertas.',
        errorText: _error,
      ),
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.of(context).pop(),
        child: const Text('Cancelar'),
      ),
      FilledButton(onPressed: _submit, child: const Text('Guardar')),
    ],
  );
}
