import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'screens/home_shell.dart';
import 'services/caregiver_auth_gate.dart';
import 'theme.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const WiSentryApp());
}

class WiSentryApp extends StatelessWidget {
  const WiSentryApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'WiSentry',
    debugShowCheckedModeBanner: false,
    locale: const Locale('pt', 'PT'),
    supportedLocales: const [Locale('pt', 'PT')],
    localizationsDelegates: const [
      GlobalMaterialLocalizations.delegate,
      GlobalWidgetsLocalizations.delegate,
      GlobalCupertinoLocalizations.delegate,
    ],
    theme: buildTheme(Brightness.light),
    darkTheme: buildTheme(Brightness.dark),
    home: CaregiverAuthGate(
      dummyPageBuilder: (signOut) => HomeShell(onDummySignOut: signOut),
      authenticatedPageBuilder: (auth) => HomeShell(auth: auth),
    ),
  );
}
