import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../services/provisioning_protocol.dart';

/// Escreve o código da etiqueta em grupos de quatro, como se lê melhor.
class LabelCodeFormatter extends TextInputFormatter {
  const LabelCodeFormatter();

  static String clean(String text) =>
      text.toLowerCase().replaceAll(RegExp('[^0-9a-z]'), '');

  static String group(String text) {
    final code = clean(text);
    final groups = <String>[];
    for (var start = 0; start < code.length; start += 4) {
      final end = start + 4 < code.length ? start + 4 : code.length;
      groups.add(code.substring(start, end));
    }
    return groups.join(' ');
  }

  @override
  TextEditingValue formatEditUpdate(
    TextEditingValue oldValue,
    TextEditingValue newValue,
  ) {
    var code = clean(newValue.text);
    if (code.length > ProvisioningProtocol.labelCodeLength) {
      code = code.substring(0, ProvisioningProtocol.labelCodeLength);
    }
    final text = group(code);
    // O cursor fica depois da mesma letra, mesmo que os espaços mudem.
    final end = newValue.selection.baseOffset.clamp(0, newValue.text.length);
    final before = clean(newValue.text.substring(0, end)).length;
    var cursor = before + (before == 0 ? 0 : (before - 1) ~/ 4);
    if (cursor > text.length) cursor = text.length;
    return TextEditingValue(
      text: text,
      selection: TextSelection.collapsed(offset: cursor),
    );
  }
}

class LabelCodeField extends StatelessWidget {
  const LabelCodeField({
    super.key,
    required this.controller,
    required this.onSubmitted,
  });

  final TextEditingController controller;
  final VoidCallback onSubmitted;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: controller,
    builder: (context, _) {
      final length = LabelCodeFormatter.clean(controller.text).length;
      return TextField(
        controller: controller,
        autofocus: true,
        autocorrect: false,
        enableSuggestions: false,
        keyboardType: TextInputType.visiblePassword,
        inputFormatters: const [LabelCodeFormatter()],
        onSubmitted: (_) => onSubmitted(),
        minLines: 1,
        maxLines: 2,
        style: const TextStyle(
          fontFamily: 'monospace',
          fontSize: 20,
          letterSpacing: 1,
        ),
        decoration: InputDecoration(
          labelText: 'Código da etiqueta',
          hintText: '0a1b 2c3d …',
          helperText:
              '$length de ${ProvisioningProtocol.labelCodeLength} caracteres. '
              'Em testes, pode escrever root.',
          helperMaxLines: 2,
        ),
      );
    },
  );
}
