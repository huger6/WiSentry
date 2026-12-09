// Peças usadas em vários ecrãs.

import 'package:flutter/material.dart';

import '../theme.dart';

/// Quão grave é uma mensagem.
enum Tone { info, ok, warning, danger }

(Color, Color) toneColors(BuildContext context, Tone tone) {
  final colors = Theme.of(context).colorScheme;
  final status = StatusColors.of(context);
  return switch (tone) {
    Tone.info => (colors.secondaryContainer, colors.onSecondaryContainer),
    Tone.ok => (status.okContainer, status.ok),
    Tone.warning => (status.warningContainer, status.warning),
    Tone.danger => (status.dangerContainer, colors.onSurface),
  };
}

class SectionTitle extends StatelessWidget {
  const SectionTitle(this.text, {super.key, this.action});

  final String text;
  final Widget? action;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: 24, bottom: 10),
    child: Row(
      children: [
        Expanded(
          child: Text(
            text,
            style: Theme.of(
              context,
            ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
          ),
        ),
        ?action,
      ],
    ),
  );
}

/// Ícone dentro de um círculo colorido.
class IconBadge extends StatelessWidget {
  const IconBadge(
    this.icon, {
    super.key,
    this.tone = Tone.info,
    this.size = 44,
  });

  final IconData icon;
  final Tone tone;
  final double size;

  @override
  Widget build(BuildContext context) {
    final (background, foreground) = toneColors(context, tone);
    final danger = StatusColors.of(context).danger;
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(color: background, shape: BoxShape.circle),
      child: Icon(
        icon,
        size: size * 0.5,
        color: tone == Tone.danger ? danger : foreground,
      ),
    );
  }
}

/// Mensagem curta numa caixa, com ícone e, se fizer sentido, um botão.
class NoticeBox extends StatelessWidget {
  const NoticeBox(
    this.text, {
    super.key,
    this.tone = Tone.info,
    this.icon,
    this.title,
    this.action,
    this.onAction,
  });

  final String text;
  final String? title;
  final Tone tone;
  final IconData? icon;
  final String? action;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    final (background, foreground) = toneColors(context, tone);
    final theme = Theme.of(context);
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(18),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(
            icon ??
                switch (tone) {
                  Tone.info => Icons.info_outline,
                  Tone.ok => Icons.check_circle_outline,
                  Tone.warning => Icons.warning_amber,
                  Tone.danger => Icons.error_outline,
                },
            color: foreground,
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (title case final title?)
                  Text(
                    title,
                    style: theme.textTheme.titleSmall?.copyWith(
                      color: foreground,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                Text(text, style: TextStyle(color: foreground)),
                if (action case final action?)
                  TextButton(
                    onPressed: onAction,
                    style: TextButton.styleFrom(
                      padding: EdgeInsets.zero,
                      foregroundColor: foreground,
                    ),
                    child: Text(
                      action,
                      style: const TextStyle(
                        decoration: TextDecoration.underline,
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// Linha grande onde se pode tocar, com ícone, título e descrição.
class ActionTile extends StatelessWidget {
  const ActionTile({
    super.key,
    required this.icon,
    required this.title,
    this.subtitle,
    this.tone = Tone.info,
    this.trailing,
    this.onTap,
  });

  final IconData icon;
  final String title;
  final String? subtitle;
  final Tone tone;
  final Widget? trailing;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) => Card(
    child: ListTile(
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
      leading: IconBadge(icon, tone: tone),
      title: Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
      subtitle: subtitle == null ? null : Text(subtitle!),
      trailing:
          trailing ?? (onTap == null ? null : const Icon(Icons.chevron_right)),
      onTap: onTap,
    ),
  );
}

/// Ecrã sem nada para mostrar.
class EmptyState extends StatelessWidget {
  const EmptyState({
    super.key,
    required this.icon,
    required this.title,
    required this.text,
    this.action,
  });

  final IconData icon;
  final String title;
  final String text;
  final Widget? action;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 48, horizontal: 12),
    child: Column(
      children: [
        IconBadge(icon, size: 88),
        const SizedBox(height: 20),
        Text(
          title,
          textAlign: TextAlign.center,
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const SizedBox(height: 8),
        Text(text, textAlign: TextAlign.center),
        if (action case final action?) ...[const SizedBox(height: 24), action],
      ],
    ),
  );
}

/// Informação técnica, escondida até ser pedida.
class TechnicalInfo extends StatelessWidget {
  const TechnicalInfo(this.values, {super.key, this.title});

  final Map<String, String> values;
  final String? title;

  @override
  Widget build(BuildContext context) => Card(
    child: ExpansionTile(
      shape: const Border(),
      leading: const Icon(Icons.bug_report_outlined),
      title: Text(title ?? 'Informação técnica'),
      childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
      expandedCrossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SelectionArea(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              for (final entry in values.entries)
                Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: Text.rich(
                    TextSpan(
                      children: [
                        TextSpan(
                          text: '${entry.key}: ',
                          style: const TextStyle(fontWeight: FontWeight.w600),
                        ),
                        TextSpan(text: entry.value.isEmpty ? '-' : entry.value),
                      ],
                    ),
                  ),
                ),
            ],
          ),
        ),
      ],
    ),
  );
}

void showMessage(BuildContext context, String text) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(content: Text(text)));
}

Future<bool> confirm(
  BuildContext context, {
  required String title,
  required String text,
  required String yes,
  String no = 'Cancelar',
}) async =>
    await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(title),
        content: Text(text),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: Text(no),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: Text(yes),
          ),
        ],
      ),
    ) ??
    false;

/// "há 5 min", "há 2 h", "há 3 dias".
String ago(DateTime time, DateTime now) {
  final passed = now.difference(time);
  if (passed.inMinutes < 1) return 'agora mesmo';
  if (passed.inMinutes < 60) return 'há ${passed.inMinutes} min';
  if (passed.inHours < 24) return 'há ${passed.inHours} h';
  return passed.inDays == 1 ? 'há 1 dia' : 'há ${passed.inDays} dias';
}

DateTime dayOf(DateTime time) {
  final local = time.toLocal();
  return DateTime(local.year, local.month, local.day);
}

/// "Hoje", "Ontem" ou a data.
String dayLabel(BuildContext context, DateTime time, DateTime now) {
  final day = dayOf(time);
  final today = dayOf(now);
  if (day == today) return 'Hoje';
  if (day == DateTime(today.year, today.month, today.day - 1)) return 'Ontem';
  return MaterialLocalizations.of(context).formatMediumDate(day);
}

String timeLabel(DateTime time) {
  final local = time.toLocal();
  String two(int value) => value.toString().padLeft(2, '0');
  return '${two(local.hour)}:${two(local.minute)}';
}
