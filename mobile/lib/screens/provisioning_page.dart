import 'package:flutter/material.dart';
import 'package:permission_handler/permission_handler.dart';

import '../services/ble_provisioning_service.dart';

class ProvisioningPage extends StatefulWidget {
  const ProvisioningPage({super.key});

  @override
  State<ProvisioningPage> createState() => _ProvisioningPageState();
}

class _ProvisioningPageState extends State<ProvisioningPage> {
  final _service = BleProvisioningService();
  final _pop = TextEditingController();
  final _ssid = TextEditingController();
  final _password = TextEditingController();
  final _room = TextEditingController();
  bool _hidePassword = true;

  @override
  void initState() {
    super.initState();
    _service.addListener(_refresh);
    _service.prepareAndScan();
  }

  @override
  void dispose() {
    _service.removeListener(_refresh);
    _service.dispose();
    _pop.dispose();
    _ssid.dispose();
    _password.dispose();
    _room.dispose();
    super.dispose();
  }

  void _refresh() {
    if (mounted) setState(() {});
  }

  Future<void> _submit() async {
    await _service.provision(
      pop: _pop.text.trim().toLowerCase(),
      ssid: _ssid.text,
      password: _password.text,
      roomName: _room.text,
    );
    if (mounted && _service.phase == BleProvisioningPhase.success) {
      _pop.clear();
      _password.clear();
    }
  }

  bool get _busy => switch (_service.phase) {
    BleProvisioningPhase.checking ||
    BleProvisioningPhase.scanning ||
    BleProvisioningPhase.connecting ||
    BleProvisioningPhase.verifyingIdentity ||
    BleProvisioningPhase.sendingConfiguration ||
    BleProvisioningPhase.connectingToWifi => true,
    _ => false,
  };

  @override
  Widget build(BuildContext context) {
    final selected = _service.selectedDevice;
    return Scaffold(
      appBar: AppBar(title: const Text('Adicionar dispositivo')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (_busy) const LinearProgressIndicator(),
          const SizedBox(height: 12),
          Card(
            child: ListTile(
              leading: Icon(
                _service.phase == BleProvisioningPhase.failure ||
                        _service.phase ==
                            BleProvisioningPhase.permissionsDenied ||
                        _service.phase == BleProvisioningPhase.bluetoothOff
                    ? Icons.info_outline
                    : Icons.bluetooth,
              ),
              title: const Text('Configuração local por Bluetooth'),
              subtitle: Text(_service.message),
            ),
          ),
          if (_service.deviceInfo case final info?) ...[
            const SizedBox(height: 8),
            Card(
              child: ListTile(
                leading: const Icon(Icons.verified_user_outlined),
                title: const Text('Identidade autenticada'),
                subtitle: Text(info.deviceId),
              ),
            ),
          ],
          if (selected == null) ..._buildDiscovery(),
          if (selected != null) ..._buildConfiguration(selected.platformName),
        ],
      ),
    );
  }

  List<Widget> _buildDiscovery() {
    final children = <Widget>[];
    if (_service.devices.isNotEmpty) {
      children.add(
        const Padding(
          padding: EdgeInsets.fromLTRB(4, 16, 4, 8),
          child: Text('Dispositivos WiSentry encontrados'),
        ),
      );
      children.addAll(
        _service.devices.map((result) {
          final advertisedName = result.advertisementData.advName;
          final name = advertisedName.isNotEmpty
              ? advertisedName
              : result.device.platformName;
          return Card(
            child: ListTile(
              leading: const Icon(Icons.sensors),
              title: Text(name),
              subtitle: Text('Sinal Bluetooth: ${result.rssi} dBm'),
              trailing: const Icon(Icons.chevron_right),
              onTap: _busy ? null : () => _service.selectDevice(result),
            ),
          );
        }),
      );
    }

    if (_service.phase == BleProvisioningPhase.scanComplete ||
        _service.phase == BleProvisioningPhase.failure ||
        _service.phase == BleProvisioningPhase.bluetoothOff ||
        _service.phase == BleProvisioningPhase.permissionsDenied) {
      children.add(
        const Padding(
          padding: EdgeInsets.only(top: 12),
          child: Text(
            'Num equipamento já configurado, mantenha BOOT premido durante '
            '3 segundos para abrir a configuração. Na preparação inicial, '
            'mantenha BOOT durante 5 segundos para obter o código da etiqueta.',
          ),
        ),
      );
      if (_service.permissionsPermanentlyDenied) {
        children.add(
          Padding(
            padding: const EdgeInsets.only(top: 12),
            child: OutlinedButton.icon(
              onPressed: openAppSettings,
              icon: const Icon(Icons.settings),
              label: const Text('Abrir definições de permissões'),
            ),
          ),
        );
      }
      children.add(
        Padding(
          padding: const EdgeInsets.only(top: 12),
          child: FilledButton.icon(
            onPressed: _busy ? null : _service.prepareAndScan,
            icon: const Icon(Icons.refresh),
            label: const Text('Pesquisar novamente'),
          ),
        ),
      );
    }
    return children;
  }

  List<Widget> _buildConfiguration(String deviceName) => [
    const SizedBox(height: 12),
    Text(
      deviceName.isEmpty ? 'Dispositivo selecionado' : deviceName,
      style: Theme.of(context).textTheme.titleMedium,
    ),
    const SizedBox(height: 8),
    TextField(
      controller: _pop,
      autocorrect: false,
      enableSuggestions: false,
      textCapitalization: TextCapitalization.none,
      decoration: const InputDecoration(
        labelText: 'Código PoP da etiqueta',
        helperText: '24 caracteres hexadecimais; autentica o dispositivo.',
        border: OutlineInputBorder(),
      ),
    ),
    const SizedBox(height: 12),
    TextField(
      controller: _ssid,
      autocorrect: false,
      decoration: const InputDecoration(
        labelText: 'Nome da rede Wi-Fi (SSID)',
        border: OutlineInputBorder(),
      ),
    ),
    const SizedBox(height: 12),
    TextField(
      controller: _password,
      obscureText: _hidePassword,
      autocorrect: false,
      enableSuggestions: false,
      decoration: InputDecoration(
        labelText: 'Palavra-passe Wi-Fi',
        border: const OutlineInputBorder(),
        suffixIcon: IconButton(
          onPressed: () => setState(() => _hidePassword = !_hidePassword),
          icon: Icon(_hidePassword ? Icons.visibility : Icons.visibility_off),
          tooltip: _hidePassword
              ? 'Mostrar palavra-passe'
              : 'Ocultar palavra-passe',
        ),
      ),
    ),
    const SizedBox(height: 12),
    TextField(
      controller: _room,
      textCapitalization: TextCapitalization.words,
      decoration: const InputDecoration(
        labelText: 'Nome da sala',
        helperText: 'O identificador enviado ao backend é derivado deste nome.',
        border: OutlineInputBorder(),
      ),
    ),
    const SizedBox(height: 16),
    FilledButton.icon(
      onPressed: _busy || _service.phase == BleProvisioningPhase.success
          ? null
          : _submit,
      icon: Icon(
        _service.phase == BleProvisioningPhase.failure
            ? Icons.refresh
            : Icons.bluetooth_connected,
      ),
      label: Text(
        _service.phase == BleProvisioningPhase.failure
            ? 'Tentar novamente'
            : 'Verificar e configurar',
      ),
    ),
    TextButton(
      onPressed: _busy
          ? null
          : () async {
              _password.clear();
              await _service.scan();
            },
      child: const Text('Escolher outro dispositivo'),
    ),
    if (_service.phase == BleProvisioningPhase.success)
      OutlinedButton(
        onPressed: () => Navigator.of(context).pop(),
        child: const Text('Concluir'),
      ),
  ];
}
