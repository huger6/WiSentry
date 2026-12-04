// Pessoas a quem ligar com um toque, a partir de um alerta.

import 'package:flutter/material.dart';

import '../services/app_controller.dart';
import '../services/contact_repository.dart';
import '../widgets/common.dart';

class ContactsPage extends StatelessWidget {
  const ContactsPage({super.key, required this.controller});

  final AppController controller;

  Future<void> _add(BuildContext context) async {
    final contact = await showDialog<Contact>(
      context: context,
      builder: (context) => const _ContactDialog(),
    );
    if (contact == null) return;
    await controller.saveContacts([...controller.contacts, contact]);
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: controller,
    builder: (context, _) => Scaffold(
      appBar: AppBar(title: const Text('Contactos de emergência')),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _add(context),
        icon: const Icon(Icons.person_add_alt),
        label: const Text('Juntar'),
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
        children: [
          const NoticeBox(
            'Aparecem nos alertas, para ligar com um toque. Ficam só neste '
            'telemóvel.',
          ),
          const SizedBox(height: 16),
          if (controller.contacts.isEmpty)
            const EmptyState(
              icon: Icons.contact_phone_outlined,
              title: 'Sem contactos',
              text:
                  'Junte a própria pessoa, um vizinho ou um familiar que esteja '
                  'perto.',
            ),
          for (final (index, contact) in controller.contacts.indexed)
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: ActionTile(
                icon: Icons.person_outline,
                title: contact.name,
                subtitle: contact.phone,
                trailing: IconButton(
                  tooltip: 'Remover ${contact.name}',
                  onPressed: () => controller.saveContacts([
                    for (final (i, item) in controller.contacts.indexed)
                      if (i != index) item,
                  ]),
                  icon: const Icon(Icons.delete_outline),
                ),
              ),
            ),
        ],
      ),
    ),
  );
}

class _ContactDialog extends StatefulWidget {
  const _ContactDialog();

  @override
  State<_ContactDialog> createState() => _ContactDialogState();
}

class _ContactDialogState extends State<_ContactDialog> {
  final _name = TextEditingController();
  final _phone = TextEditingController();
  String? _nameError;
  String? _phoneError;

  @override
  void dispose() {
    _name.dispose();
    _phone.dispose();
    super.dispose();
  }

  void _submit() {
    final name = _name.text.trim();
    final phone = _phone.text.trim();
    setState(() {
      _nameError = name.isEmpty ? 'Escreva um nome.' : null;
      _phoneError = Contact.isPhone(phone) ? null : 'Escreva um número válido.';
    });
    if (_nameError != null || _phoneError != null) return;
    Navigator.of(context).pop(Contact(name: name, phone: phone));
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: const Text('Novo contacto'),
    content: SingleChildScrollView(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          TextField(
            controller: _name,
            autofocus: true,
            textCapitalization: TextCapitalization.words,
            decoration: InputDecoration(
              labelText: 'Nome',
              errorText: _nameError,
            ),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _phone,
            keyboardType: TextInputType.phone,
            onSubmitted: (_) => _submit(),
            decoration: InputDecoration(
              labelText: 'Telefone',
              errorText: _phoneError,
            ),
          ),
        ],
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
