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

## Executar com Docker, sem instalar o Flutter

Com o Docker Desktop ligado, na pasta `mobile`:

```powershell
docker compose build                                      # só da primeira vez; demora
docker compose run --rm app flutter test
docker compose run --rm app flutter build apk --debug
```

O ficheiro fica em `build/app/outputs/flutter-apk/app-debug.apk`. Copie-o para o telemóvel e
abra-o. Para usar a API na internet, junte ao comando
`--dart-define=WISENTRY_API_URL=https://api.example.com`.

Para usar o `flutter run`, o telemóvel (Android 11 ou mais recente) liga-se por Wi-Fi, porque o
Docker no Windows não vê o cabo USB. Ative **Depuração sem fios** nas opções de programador,
toque em **Emparelhar com código**, e abra uma linha de comandos:

```powershell
docker compose run --rm app
```

```bash
adb pair IP:PORTA_DE_EMPARELHAR
adb connect IP:PORTA_DE_LIGACAO
flutter run
```

As duas portas são diferentes e mudam de vez em quando. Emparelhar só é preciso uma vez.

## Configurar um recetor

Na lista principal, escolha **Configurar recetor**. A app fala com o firmware
`detector_ble` de duas formas:

- **Bluetooth**: escolha o recetor e escreva o código de 24 caracteres da etiqueta. Em testes,
  também pode escrever `root`, se o firmware o aceitar.
- **Cabo USB-C**: ligue o recetor ao telemóvel (precisa de USB OTG). Não pede código.

Depois pode mudar o Wi-Fi e a sala, associar o recetor à sua conta, instalar um modelo
(`.wsm`) ou um firmware (`.bin`), da API ou do telemóvel, e **Concluir** para o recetor voltar
a detetar quedas.
Só funciona em Android. Os detalhes estão em [provisioning.md](../docs/provisioning.md).

Depois de configurado, o recetor fica na lista **Recetores neste telemóvel**, mesmo sem API. O
código da etiqueta não fica guardado. Quando a API mostra o recetor, ele sai dessa lista.

Com **Associar à minha conta** ligado, a app regista o recetor na API e escreve o token
nele. Se a app usar a API por HTTPS, o recetor usa o mesmo endereço. Para indicar outro:

```powershell
flutter run --dart-define=WISENTRY_DEVICE_API_URL=https://api.example.com
```

## Descrever a sala

No menu de cada recetor, ou depois de o configurar, escolha **Descrever a sala**:

1. Escreva o tamanho da sala.
2. Ponha o recetor e o router no desenho, e diga a altura de cada um.
3. Se quiser, junte móveis, portas, janelas e a zona onde a pessoa passa mais tempo.
4. Guarde. A descrição fica na API, só para os cuidadores desse recetor.

Ainda não escolhe o modelo: isso está planeado em [rooms.md](../docs/rooms.md). Na sessão
de demonstração também se pode experimentar, e a sala fica só no telemóvel.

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

- O reconhecimento de alertas não é sincronizado com o backend.
- As salas descritas na app são sempre retângulos.
- A lista mostra o último sinal recebido, mas ainda não sincroniza continuamente
  o estado dos detetores.
- A app comunica com o backend por HTTPS em produção e recebe os alertas via FCM.
