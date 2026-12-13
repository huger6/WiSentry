import 'package:flutter/material.dart';

/// Cores de estado. Aparecem sempre com um ícone e um texto, nunca sozinhas.
class StatusColors extends ThemeExtension<StatusColors> {
  const StatusColors({
    required this.ok,
    required this.okContainer,
    required this.warning,
    required this.warningContainer,
    required this.danger,
    required this.onDanger,
    required this.dangerContainer,
  });

  static const light = StatusColors(
    ok: Color(0xff1a6b3f),
    okContainer: Color(0xffd9f2e1),
    warning: Color(0xff7a4f00),
    warningContainer: Color(0xffffecc7),
    danger: Color(0xffb3261e),
    onDanger: Colors.white,
    dangerContainer: Color(0xfffde3e1),
  );

  static const dark = StatusColors(
    ok: Color(0xff8ad9a9),
    okContainer: Color(0xff123924),
    warning: Color(0xfff2c46d),
    warningContainer: Color(0xff3d2e0a),
    danger: Color(0xffc9352c),
    onDanger: Colors.white,
    dangerContainer: Color(0xff4a1613),
  );

  final Color ok;
  final Color okContainer;
  final Color warning;
  final Color warningContainer;
  final Color danger;
  final Color onDanger;
  final Color dangerContainer;

  static StatusColors of(BuildContext context) =>
      Theme.of(context).extension<StatusColors>() ?? light;

  @override
  StatusColors copyWith() => this;

  @override
  StatusColors lerp(StatusColors? other, double t) =>
      t < 0.5 ? this : other ?? this;
}

ThemeData buildTheme(Brightness brightness) {
  final colors = ColorScheme.fromSeed(
    seedColor: const Color(0xff176b87),
    brightness: brightness,
  );
  final rounded = RoundedRectangleBorder(
    borderRadius: BorderRadius.circular(16),
  );
  final text = ThemeData(colorScheme: colors).textTheme;
  final buttonText = text.titleMedium?.copyWith(
    fontSize: 16,
    fontWeight: FontWeight.w600,
  );
  return ThemeData(
    colorScheme: colors,
    scaffoldBackgroundColor: colors.surface,
    appBarTheme: AppBarTheme(
      backgroundColor: colors.surface,
      scrolledUnderElevation: 1,
      titleTextStyle: text.titleLarge?.copyWith(
        fontSize: 22,
        fontWeight: FontWeight.w600,
        color: colors.onSurface,
      ),
    ),
    cardTheme: CardThemeData(
      elevation: 0,
      margin: EdgeInsets.zero,
      clipBehavior: Clip.antiAlias,
      color: colors.surfaceContainerLow,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size(64, 54),
        shape: rounded,
        textStyle: buttonText,
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(64, 54),
        shape: rounded,
        textStyle: buttonText,
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        minimumSize: const Size(48, 48),
        textStyle: buttonText,
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: colors.surfaceContainerLow,
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(14)),
    ),
    chipTheme: ChipThemeData(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
    ),
    snackBarTheme: const SnackBarThemeData(behavior: SnackBarBehavior.floating),
    extensions: [
      brightness == Brightness.light ? StatusColors.light : StatusColors.dark,
    ],
  );
}
