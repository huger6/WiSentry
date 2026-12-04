// Os quatro menus da app. Um alerta por ver nota-se em todos.

import 'dart:async';

import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/material.dart';

import '../services/app_controller.dart';
import '../services/backend_api.dart';
import '../theme.dart';
import '../widgets/common.dart';
import 'actions.dart';
import 'alerts_tab.dart';
import 'home_tab.dart';
import 'receivers_tab.dart';
import 'settings_tab.dart';

class HomeShell extends StatefulWidget {
  const HomeShell({super.key, this.auth, this.onDummySignOut, this.controller});

  final FirebaseAuth? auth;

  /// Só na sessão de demonstração.
  final Future<void> Function()? onDummySignOut;

  /// Para testes. Sem ele, cria-se um para a sessão.
  final AppController? controller;

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  late final AppController _controller = widget.controller ?? _create();
  late final AppLifecycleListener _lifecycle;
  int _tab = 0;

  AppController _create() {
    final auth = widget.auth;
    return AppController(
      api: auth == null
          ? null
          : BackendApi(
              idTokenProvider: () async => auth.currentUser?.getIdToken(),
            ),
    );
  }

  @override
  void initState() {
    super.initState();
    _controller.onOpenAlert = (alert) {
      if (mounted) unawaited(openAlert(context, _controller, alert));
    };
    // Mostra os alertas recebidos enquanto a app esteve em segundo plano.
    _lifecycle = AppLifecycleListener(
      onResume: () => unawaited(_controller.resume()),
    );
    unawaited(_controller.start());
  }

  @override
  void dispose() {
    _lifecycle.dispose();
    _controller.dispose();
    super.dispose();
  }

  Future<void> _signOut() async {
    final error = await _controller.removePhoneFromAccount();
    if (error != null && mounted) {
      showMessage(
        context,
        'Não foi possível retirar este telemóvel da conta: $error',
      );
    }
    await widget.auth?.signOut();
    await widget.onDummySignOut?.call();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _controller,
    builder: (context, _) {
      final pending = _controller.pendingAlerts.length;
      final todos = _controller.todos.where((item) => item.serious).length;
      return PopScope(
        // Voltar, noutro menu, vai primeiro para o início.
        canPop: _tab == 0,
        onPopInvokedWithResult: (popped, _) {
          if (!popped) setState(() => _tab = 0);
        },
        child: Scaffold(
          body: Column(
            children: [
              if (pending > 0 && _tab != 0)
                _AlertStrip(
                  count: pending,
                  room: _controller.pendingAlerts.first.roomName,
                  onTap: () => openAlert(
                    context,
                    _controller,
                    _controller.pendingAlerts.first,
                  ),
                ),
              Expanded(
                // A faixa já ocupa o espaço da barra do sistema.
                child: MediaQuery.removePadding(
                  context: context,
                  removeTop: pending > 0 && _tab != 0,
                  child: switch (_tab) {
                    0 => HomeTab(
                      controller: _controller,
                      onShowAlerts: () => setState(() => _tab = 1),
                      onShowReceivers: () => setState(() => _tab = 2),
                    ),
                    1 => AlertsTab(controller: _controller),
                    2 => ReceiversTab(controller: _controller),
                    _ => SettingsTab(
                      controller: _controller,
                      onSignOut:
                          widget.auth != null || widget.onDummySignOut != null
                          ? _signOut
                          : null,
                    ),
                  },
                ),
              ),
            ],
          ),
          bottomNavigationBar: NavigationBar(
            selectedIndex: _tab,
            onDestinationSelected: (value) => setState(() => _tab = value),
            destinations: [
              NavigationDestination(
                icon: Badge(
                  isLabelVisible: todos > 0,
                  smallSize: 10,
                  child: const Icon(Icons.home_outlined),
                ),
                selectedIcon: const Icon(Icons.home),
                label: 'Início',
              ),
              NavigationDestination(
                icon: Badge.count(
                  isLabelVisible: pending > 0,
                  count: pending,
                  child: const Icon(Icons.notifications_outlined),
                ),
                selectedIcon: Badge.count(
                  isLabelVisible: pending > 0,
                  count: pending,
                  child: const Icon(Icons.notifications),
                ),
                label: 'Alertas',
              ),
              const NavigationDestination(
                icon: Icon(Icons.sensors),
                label: 'Recetores',
              ),
              const NavigationDestination(
                icon: Icon(Icons.settings_outlined),
                selectedIcon: Icon(Icons.settings),
                label: 'Definições',
              ),
            ],
          ),
        ),
      );
    },
  );
}

/// Faixa vermelha nos outros menus enquanto houver um alerta por ver.
class _AlertStrip extends StatelessWidget {
  const _AlertStrip({
    required this.count,
    required this.room,
    required this.onTap,
  });

  final int count;
  final String room;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final status = StatusColors.of(context);
    return Material(
      color: status.danger,
      child: InkWell(
        onTap: onTap,
        child: SafeArea(
          bottom: false,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
            child: Row(
              children: [
                Icon(Icons.warning_amber, color: status.onDanger),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    count == 1
                        ? 'Possível queda: $room'
                        : '$count alertas por ver',
                    style: TextStyle(
                      color: status.onDanger,
                      fontSize: 16,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
                Text(
                  'Ver',
                  style: TextStyle(
                    color: status.onDanger,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                Icon(Icons.chevron_right, color: status.onDanger),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
