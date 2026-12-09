import 'package:flutter/material.dart';

import '../models/room_description.dart';

/// Um passo normal de um adulto, para quem não tem fita métrica.
const stepLength = 0.7;

/// Campo de metros com botões para subir e descer. Só avisa quando o número é válido; até lá
/// mostra o que está mal.
class MetresField extends StatefulWidget {
  const MetresField({
    super.key,
    required this.label,
    required this.value,
    required this.low,
    required this.high,
    required this.onChanged,
    this.onInvalid,
    this.onCleared,
    this.helper,
    this.inSteps = false,
    this.start,
  });

  final String label;
  final String? helper;
  final double? value;
  final double low;
  final double high;
  final ValueChanged<double> onChanged;
  final VoidCallback? onInvalid;

  /// Num campo opcional, apagar o texto apaga o valor.
  final VoidCallback? onCleared;

  /// Escreve-se em passos em vez de metros.
  final bool inSteps;

  /// Valor de onde os botões começam quando ainda não há nenhum.
  final double? start;

  @override
  State<MetresField> createState() => _MetresFieldState();
}

class _MetresFieldState extends State<MetresField> {
  late final _controller = TextEditingController(text: _text(widget.value));
  final _focus = FocusNode();
  String? _error;

  double get _unit => widget.inSteps ? stepLength : 1;

  String _text(double? value) =>
      value == null ? '' : formatMetres(value / _unit);

  @override
  void initState() {
    super.initState();
    _focus.addListener(_focusChanged);
  }

  /// Ao sair do campo, volta a mostrar o valor que ficou guardado.
  void _focusChanged() {
    if (_focus.hasFocus || widget.onInvalid != null) return;
    setState(() {
      _error = null;
      _controller.text = _text(widget.value);
    });
  }

  @override
  void didUpdateWidget(MetresField old) {
    super.didUpdateWidget(old);
    // Arrastar no desenho, ou mudar de unidade, também muda o que se lê.
    if (old.inSteps != widget.inSteps ||
        (!_focus.hasFocus && old.value != widget.value)) {
      _error = null;
      _controller.text = _text(widget.value);
    }
  }

  @override
  void dispose() {
    _focus.dispose();
    _controller.dispose();
    super.dispose();
  }

  void _changed(String text) {
    if (widget.onCleared case final clear? when text.trim().isEmpty) {
      setState(() => _error = null);
      clear();
      return;
    }
    final written = parseMetres(text);
    final value = written == null ? null : written * _unit;
    final valid = value != null && value >= widget.low && value <= widget.high;
    setState(
      () => _error = valid
          ? null
          : 'Um número entre ${_text(widget.low)} e ${_text(widget.high)}.',
    );
    valid ? widget.onChanged(value) : widget.onInvalid?.call();
  }

  void _move(int direction) {
    final step = widget.inSteps ? stepLength : 0.1;
    final from = widget.value;
    final value = from == null
        ? widget.start ?? widget.low
        : from + direction * step;
    final limited = (value.clamp(widget.low, widget.high) * 100).round() / 100;
    setState(() {
      _error = null;
      _controller.text = _text(limited);
    });
    widget.onChanged(limited);
  }

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 14),
    child: TextField(
      controller: _controller,
      focusNode: _focus,
      textAlign: TextAlign.center,
      style: Theme.of(context).textTheme.titleLarge,
      keyboardType: const TextInputType.numberWithOptions(decimal: true),
      onChanged: _changed,
      decoration: InputDecoration(
        labelText: widget.label,
        floatingLabelBehavior: FloatingLabelBehavior.always,
        helperText: widget.helper,
        helperMaxLines: 3,
        errorText: _error,
        errorMaxLines: 2,
        suffixText: widget.inSteps ? 'passos' : 'm',
        prefixIcon: IconButton(
          tooltip: '${widget.label}: menos',
          onPressed: () => _move(-1),
          icon: const Icon(Icons.remove_circle_outline),
        ),
        suffixIcon: IconButton(
          tooltip: '${widget.label}: mais',
          onPressed: () => _move(1),
          icon: const Icon(Icons.add_circle_outline),
        ),
      ),
    ),
  );
}
