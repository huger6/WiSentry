import 'dart:async';

import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../firebase_options.dart';
import '../widgets/common.dart';

// Autenticação dummy para demonstrações: não passa pelo Firebase nem dá acesso à API.
const _dummyUsername = 'root';
const _dummyPassword = 'root';
const _dummySessionKey = 'wisentry_dummy_session';

bool _isDummyLogin(String username, String password) =>
    username == _dummyUsername && password == _dummyPassword;

typedef AuthenticatedPageBuilder = Widget Function(FirebaseAuth auth);
typedef DummyPageBuilder = Widget Function(Future<void> Function() signOut);
typedef _CreateAccount =
    Future<void> Function({
      required String name,
      required String email,
      required String password,
    });

class CaregiverAuthGate extends StatefulWidget {
  const CaregiverAuthGate({
    super.key,
    required this.dummyPageBuilder,
    required this.authenticatedPageBuilder,
  });

  final DummyPageBuilder dummyPageBuilder;
  final AuthenticatedPageBuilder authenticatedPageBuilder;

  @override
  State<CaregiverAuthGate> createState() => _CaregiverAuthGateState();
}

class _CaregiverAuthGateState extends State<CaregiverAuthGate> {
  FirebaseAuth? _auth;
  User? _user;
  StreamSubscription<User?>? _subscription;
  bool _initialized = false;
  bool _dummySession = false;
  bool _creatingAccount = false;

  @override
  void initState() {
    super.initState();
    _initialize();
  }

  Future<void> _initialize() async {
    try {
      final preferences = await SharedPreferences.getInstance();
      _dummySession = preferences.getBool(_dummySessionKey) ?? false;
      if (Firebase.apps.isEmpty) {
        await Firebase.initializeApp(
          options: DefaultFirebaseOptions.currentPlatform,
        );
      }
      final auth = FirebaseAuth.instance;
      _auth = auth;
      _user = await auth.authStateChanges().first;
      // Mantém a página sincronizada com inícios e términos de sessão do Firebase.
      _subscription = auth.authStateChanges().listen((user) {
        if (mounted && !_creatingAccount) setState(() => _user = user);
      });
    } on FirebaseException {
      // Sem Firebase funcional, só a sessão dummy está disponível.
      _auth = null;
    } on UnsupportedError {
      _auth = null;
    } finally {
      if (mounted) setState(() => _initialized = true);
    }
  }

  Future<void> _setDummySession(bool active) async {
    final preferences = await SharedPreferences.getInstance();
    await preferences.setBool(_dummySessionKey, active);
    if (mounted) setState(() => _dummySession = active);
  }

  /// Cria a conta e só abre a página seguinte depois de o nome estar no ID token.
  Future<void> _createAccount({
    required String name,
    required String email,
    required String password,
  }) async {
    final auth = _auth!;
    _creatingAccount = true;
    try {
      final credential = await auth.createUserWithEmailAndPassword(
        email: email,
        password: password,
      );
      try {
        await credential.user?.updateDisplayName(name);
        // O backend lê o nome do ID token, que tem de ser renovado para o incluir.
        await credential.user?.getIdToken(true);
      } on FirebaseException {
        // A conta já existe: a falta do nome não deve impedir a entrada na app.
      }
    } finally {
      _creatingAccount = false;
      if (mounted) setState(() => _user = auth.currentUser);
    }
  }

  @override
  void dispose() {
    _subscription?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!_initialized) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    if (_dummySession) {
      return widget.dummyPageBuilder(() => _setDummySession(false));
    }
    final auth = _auth;
    if (auth == null || _user == null) {
      return _CaregiverSignInPage(
        auth: auth,
        createAccount: _createAccount,
        onDummySignIn: () => _setDummySession(true),
      );
    }
    return widget.authenticatedPageBuilder(auth);
  }
}

class _CaregiverSignInPage extends StatefulWidget {
  const _CaregiverSignInPage({
    required this.auth,
    required this.createAccount,
    required this.onDummySignIn,
  });

  final FirebaseAuth? auth;
  final _CreateAccount createAccount;
  final Future<void> Function() onDummySignIn;

  @override
  State<_CaregiverSignInPage> createState() => _CaregiverSignInPageState();
}

class _CaregiverSignInPageState extends State<_CaregiverSignInPage> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  bool _creatingAccount = false;
  bool _submitting = false;
  String? _errorMessage;

  @override
  void dispose() {
    _nameController.dispose();
    _emailController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() {
      _submitting = true;
      _errorMessage = null;
    });

    try {
      final email = _emailController.text.trim();
      final password = _passwordController.text;
      final auth = widget.auth;
      if (!_creatingAccount && _isDummyLogin(email, password)) {
        await widget.onDummySignIn();
      } else if (auth == null) {
        setState(
          () => _errorMessage =
              'Firebase indisponível. Use a conta de demonstração.',
        );
      } else if (_creatingAccount) {
        // As credenciais são geridas pelo Firebase; a API recebe apenas o respetivo ID token.
        await widget.createAccount(
          name: _nameController.text.trim(),
          email: email,
          password: password,
        );
      } else {
        await auth.signInWithEmailAndPassword(email: email, password: password);
      }
    } on FirebaseAuthException catch (error) {
      if (mounted) setState(() => _errorMessage = _messageFor(error.code));
    } on PlatformException {
      if (mounted) {
        setState(
          () => _errorMessage = 'Não foi possível contactar o Firebase.',
        );
      }
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  String _messageFor(String code) => switch (code) {
    'email-already-in-use' => 'Este email já tem uma conta.',
    'invalid-email' => 'Introduza um endereço de email válido.',
    'weak-password' => 'A palavra-passe deve ter pelo menos 6 caracteres.',
    'user-not-found' ||
    'wrong-password' ||
    'invalid-credential' => 'Email ou palavra-passe incorretos.',
    'too-many-requests' => 'Demasiadas tentativas. Tente novamente mais tarde.',
    'operation-not-allowed' =>
      'Ative o método email/palavra-passe nas definições do Firebase.',
    'network-request-failed' => 'Verifique a ligação à Internet.',
    _ => 'Não foi possível autenticar a conta. Tente novamente.',
  };

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 420),
            child: Form(
              key: _formKey,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Center(
                    child: IconBadge(
                      Icons.health_and_safety_outlined,
                      size: 96,
                    ),
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'WiSentry',
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 4),
                  const Text(
                    'Deteta quedas pelo sinal Wi-Fi, sem câmaras.',
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 28),
                  Text(
                    _creatingAccount
                        ? 'Criar conta de cuidador'
                        : 'Iniciar sessão',
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                  const SizedBox(height: 24),
                  if (_creatingAccount) ...[
                    TextFormField(
                      controller: _nameController,
                      textCapitalization: TextCapitalization.words,
                      autofillHints: const [AutofillHints.name],
                      maxLength: 128,
                      decoration: const InputDecoration(
                        labelText: 'Nome',
                        counterText: '',
                        prefixIcon: Icon(Icons.person_outline),
                      ),
                      validator: (value) =>
                          value == null || value.trim().isEmpty
                          ? 'Introduza o seu nome.'
                          : null,
                    ),
                    const SizedBox(height: 16),
                  ],
                  TextFormField(
                    controller: _emailController,
                    keyboardType: TextInputType.emailAddress,
                    autofillHints: const [AutofillHints.email],
                    decoration: const InputDecoration(
                      labelText: 'Email',
                      prefixIcon: Icon(Icons.mail_outline),
                    ),
                    validator: (value) {
                      final text = value?.trim() ?? '';
                      if (!_creatingAccount && text == _dummyUsername) {
                        return null;
                      }
                      return text.contains('@')
                          ? null
                          : 'Introduza um endereço de email válido.';
                    },
                  ),
                  const SizedBox(height: 16),
                  TextFormField(
                    controller: _passwordController,
                    obscureText: true,
                    autofillHints: _creatingAccount
                        ? const [AutofillHints.newPassword]
                        : const [AutofillHints.password],
                    decoration: const InputDecoration(
                      labelText: 'Palavra-passe',
                      prefixIcon: Icon(Icons.lock_outline),
                    ),
                    validator: (value) {
                      final password = value ?? '';
                      if (!_creatingAccount &&
                          _isDummyLogin(
                            _emailController.text.trim(),
                            password,
                          )) {
                        return null;
                      }
                      return password.length < 6
                          ? 'A palavra-passe deve ter pelo menos 6 caracteres.'
                          : null;
                    },
                    onFieldSubmitted: (_) => _submit(),
                  ),
                  if (_errorMessage case final message?) ...[
                    const SizedBox(height: 12),
                    Text(
                      message,
                      style: TextStyle(
                        color: Theme.of(context).colorScheme.error,
                      ),
                    ),
                  ],
                  const SizedBox(height: 20),
                  FilledButton(
                    onPressed: _submitting ? null : _submit,
                    child: _submitting
                        ? const SizedBox(
                            width: 20,
                            height: 20,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : Text(
                            _creatingAccount ? 'Criar conta' : 'Iniciar sessão',
                          ),
                  ),
                  TextButton(
                    onPressed: _submitting
                        ? null
                        : () => setState(() {
                            _creatingAccount = !_creatingAccount;
                            _errorMessage = null;
                          }),
                    child: Text(
                      _creatingAccount
                          ? 'Já tem conta? Inicie sessão'
                          : 'Ainda não tem conta? Criar conta',
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    ),
  );
}
