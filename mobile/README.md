# WiSentry Mobile

Aplicação Android Flutter para o cuidador receber alertas de possível queda.
Está em português de Portugal e usa Material 3.

## Executar

Na raiz do repositório:

```powershell
cd mobile
flutter pub get
flutter run
```

Também é possível validar sem telemóvel:

```powershell
dart format .
flutter analyze
flutter test
flutter build apk --debug
```

## Configurar um ESP32-C5 por BLE

Na lista principal, escolha **Adicionar dispositivo**. Conceda as permissões
Bluetooth pedidas, coloque o receiver em modo de configuração e siga o fluxo da
app: selecionar o WiSentry anunciado, introduzir o PoP da etiqueta, SSID,
palavra-passe Wi-Fi e nome da sala. A app valida a identidade com Espressif
Security 1 antes de enviar os dados cifrados. A configuração BLE é local e não
altera a integração Firebase/FCM.

O fluxo requer Android e um BLE MTU de pelo menos 189. Os detalhes do protocolo,
permissões por versão do Android, preparação manual da etiqueta PoP, ações do
botão BOOT e recuperação estão em [provisioning.md](../docs/provisioning.md).

## Modo de demonstração

Sem configuração Firebase funcional, a aplicação arranca em **Modo de demonstração**.
Use **Simular queda** para criar uma ocorrência fictícia. Estes eventos são
identificados como `DEMONSTRAÇÃO` e ficam guardados localmente, incluindo o
reconhecimento, entre reinícios. O reconhecimento é apenas local nesta versão;
não é enviado para nenhum backend.

Depois de configurar Firebase, a aplicação continua a disponibilizar **Simular
queda**. Assim é possível distinguir claramente entre eventos fictícios e
notificações reais recebidas pelo FCM.

## Ativar Firebase/FCM

1. Crie ou selecione um projeto Firebase e adicione uma aplicação Android com
   o application ID que aparece em `android/app/build.gradle.kts`.
2. Confirme que `android/app/google-services.json` corresponde à aplicação
   Android configurada e que `lib/firebase_options.dart` contém
   `DefaultFirebaseOptions.currentPlatform`.
3. Execute `flutter pub get` e `flutter run` no telemóvel Android. O projeto já
   inicializa Firebase antes de solicitar permissões ou obter o token FCM.
4. Para obter o token de teste, veja a saída de depuração do VS Code. Procure
   `WiSentry FCM token:`. Não publique o token no Git e não o coloque no
   firmware. Renovação do token é observada automaticamente.
5. Configure o backend para enviar uma mensagem FCM com estes dados:

```json
{
  "event_id": "evento-123",
  "room_id": "sala-01",
  "room_name": "Sala de estar",
  "occurred_at": "2026-11-18T17:00:00Z",
  "type": "possible_fall"
}
```

As credenciais privadas de envio FCM pertencem exclusivamente ao backend. Não
as coloque nesta aplicação, no firmware ou no Git. O canal Android
`Alertas de possível queda` tem som e respeita as definições do utilizador.
O token é obtido e a renovação é observada, mas ainda falta enviá-lo para um
backend autenticado.

São tratados alertas em primeiro plano, abertura a partir de notificação e
abertura inicial. A entrega não é garantida, especialmente depois de o
utilizador forçar a paragem da aplicação.

## Limitações e próximos passos

- Ainda não há autenticação, vários cuidadores, administração de salas ou
  sincronização do reconhecimento com o backend.
- A aplicação não indica que o detetor está ligado nem que o sistema está
  operacional sem receber essa informação.
- O fluxo real a implementar é `ESP32 -> backend HTTPS -> FCM -> Android`;
  esta app não cria um backend fictício.
