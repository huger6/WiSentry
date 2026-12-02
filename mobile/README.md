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

No ecrã de início de sessão, introduza `root` no email e `root` na palavra-passe
para entrar sem Firebase. É uma autenticação fictícia, apenas para
demonstrações: não dá acesso à API nem regista o token FCM, e a sessão mantém-se
até **Terminar sessão**. Sem configuração Firebase funcional, é a única forma de
entrar.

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
2. Na Firebase Console, ative **Authentication > Sign-in method >
   Email/Password** para permitir que os cuidadores criem conta e iniciem sessão.
3. Confirme que `android/app/google-services.json` corresponde à aplicação
   Android configurada e que `lib/firebase_options.dart` contém
   `DefaultFirebaseOptions.currentPlatform`.
4. Execute `flutter pub get` e `flutter run` no telemóvel Android. O projeto já
   inicializa Firebase antes de solicitar permissões ou obter o token FCM.
5. A app pede permissão para notificações e obtém o token FCM. O diagnóstico
   apresenta apenas se o token foi obtido; o valor não é registado nem mostrado
   na interface.
6. Configure o backend Firebase Admin com as credenciais do projeto, inicie a
   API e o worker, e execute a app. A app autentica os pedidos com o ID token
   Firebase, consulta `/v1/caregivers/me` e `/v1/caregivers/me/devices`, e
   regista o token FCM em `/v1/caregivers/me/fcm-tokens`. Ao terminar sessão,
   tenta remover o token registado.
7. Para testar com o emulador Android e a API no mesmo PC, o endereço predefinido
   é `http://10.0.2.2:8000`. Pode ser substituído ao iniciar a app:

```powershell
flutter run --dart-define=WISENTRY_API_URL=http://10.0.2.2:8000
```

Num telemóvel ligado à mesma rede Wi-Fi do PC, use o IP local do PC como URL e
inicie o Uvicorn com `--host 0.0.0.0`. Autorize a porta na firewall do Windows.
HTTP está permitido apenas em builds de desenvolvimento; produção deve usar
HTTPS.

As credenciais privadas de envio FCM pertencem exclusivamente ao backend. Não
as coloque nesta aplicação, no firmware ou no Git. O canal Android
`Alertas de possível queda` tem som e respeita as definições do utilizador.
O ID token Firebase identifica o cuidador perante o backend e não é o mesmo que
o token FCM usado para receber notificações. O endereço HTTP predefinido serve
apenas para desenvolvimento; em produção, use HTTPS.

São tratados alertas em primeiro plano, abertura a partir de notificação e
abertura inicial. A entrega não é garantida, especialmente depois de o
utilizador forçar a paragem da aplicação.

## Limitações e próximos passos

- Ainda não há um fluxo de associação disponível na app nem administração de
  salas ou sincronização do reconhecimento de alertas com o backend. A
  associação atual é feita apenas por um comando administrativo no backend.
- A lista mostra o último sinal recebido, mas ainda não sincroniza continuamente
  o estado dos detetores.
- A app comunica com o backend por HTTPS em produção e recebe os alertas via
  FCM; o emparelhamento seguro entre cuidador e dispositivo ainda tem de ser
  definido.
