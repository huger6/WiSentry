// O número de quem tem a app. Só os outros cuidadores dos mesmos recetores o veem.

import 'package:flutter/material.dart';

import '../services/app_controller.dart';
import '../services/backend_api.dart';

class PhoneDialog extends StatefulWidget {
  const PhoneDialog({super.key, required this.controller});

  final AppController controller;

  @override
  State<PhoneDialog> createState() => _PhoneDialogState();
}

class _PhoneDialogState extends State<PhoneDialog> {
  late final _phone = TextEditingController(
    text: widget.controller.profile?.phone ?? '',
  );
  String? _error;
  bool _saving = false;

  @override
  void dispose() {
    _phone.dispose();
    super.dispose();
  }

  Future<void> _save(String phone) async {
    if (phone.trim().isNotEmpty && !isPhoneNumber(phone)) {
      setState(() => _error = 'Escreva um número válido.');
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await widget.controller.savePhone(phone);
      if (mounted) Navigator.of(context).pop();
    } on BackendApiException catch (error) {
      if (mounted) {
        setState(() {
          _saving = false;
          _error = error.message;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: const Text('O seu número'),
    content: SingleChildScrollView(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text(
            'Os alertas chegam a todos os cuidadores de um recetor. Com o seu '
            'número, os outros podem ligar-lhe a partir de um alerta, para '
            'combinarem quem vai ver a pessoa.',
          ),
          const SizedBox(height: 16),
          TextField(
            controller: _phone,
            autofocus: true,
            keyboardType: TextInputType.phone,
            onSubmitted: _saving ? null : _save,
            decoration: InputDecoration(
              labelText: 'Telefone',
              hintText: '912 345 678',
              helperText: 'Só o veem os cuidadores dos mesmos recetores.',
              helperMaxLines: 2,
              errorText: _error,
              errorMaxLines: 3,
            ),
          ),
        ],
      ),
    ),
    actions: [
      if (widget.controller.profile?.phone != null)
        TextButton(
          onPressed: _saving ? null : () => _save(''),
          child: const Text('Apagar'),
        ),
      TextButton(
        onPressed: _saving ? null : () => Navigator.of(context).pop(),
        child: const Text('Cancelar'),
      ),
      FilledButton(
        onPressed: _saving ? null : () => _save(_phone.text),
        child: Text(_saving ? 'A guardar…' : 'Guardar'),
      ),
    ],
  );
}
