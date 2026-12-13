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

## Os menus

| Menu | O que tem |
|---|---|
| **Início** | Se está tudo bem, um alerta por ver (o ecrã fica vermelho) e o que falta fazer |
| **Alertas** | O histórico, por dia, com filtros. Em cada alerta: o que fazer, ligar ao 112 ou aos outros cuidadores, e dizer se foi mesmo uma queda |
| **Recetores** | O estado de cada um, as dimensões da sala e a configuração |
| **Definições** | Conta e o seu número, notificações, testes e informação para programadores |

Um alerta por ver aparece em todos os menus, numa faixa vermelha. O histórico vem da API
(`GET /v1/caregivers/me/alerts`) e junta-se ao que está no telemóvel. Ficam só no telemóvel: se o
alerta foi visto e se foi mesmo uma queda. Num telemóvel novo, os alertas com mais
de 24 horas aparecem no histórico, mas não ficam por ver.

**Cuidadores.** Quem tem a app é o cuidador, por isso a app nunca lhe propõe ligar a si mesmo.
Os alertas de um recetor chegam a todos os seus cuidadores. Se houver outros, o alerta diz quem
mais foi avisado e permite ligar aos que deixaram o número (**Definições > O seu número**). Outra
pessoa junta-se configurando o recetor na app dela, com o código da etiqueta.

## Configurar um recetor

Em **Início** ou **Recetores**, escolha **Configurar**. São 8 passos, um por página. O botão da
lista, em cima, mostra todos; os dois opcionais podem saltar-se.

1. **Encontrar o recetor**, por Bluetooth ou cabo USB-C (precisa de USB OTG).
2. **Código da etiqueta**, de 24 caracteres. Por cabo não é pedido. Em testes, também pode
   escrever `root`, se o firmware o aceitar.
3. **Rede Wi-Fi**.
4. **Nome da sala**, e associar o recetor à conta.
5. **Testar a ligação**.
6. **Dimensões da sala** (opcional).
7. **Modelo** (opcional): com a sala medida, a API sugere um modelo pelo tamanho dela (o que se
   portou melhor na sala de treino mais parecida, ou o modelo geral se nenhuma for parecida) e a
   app diz porquê e com que resultados nos testes. Por baixo, todos os modelos publicados, com o
   que está em uso marcado e primeiro os treinados com os dados mais recentes. Os firmwares
   instalam-se por cabo, com `tools/provision.py`.
8. **Começar a detetar**.

Enquanto mede a sala, a app mantém a ligação ao recetor. Se ela cair, oferece ligar de novo. Só
funciona em Android. Os detalhes estão em [provisioning.md](../docs/provisioning.md).

Um recetor configurado fica guardado no telemóvel, mesmo sem API. O código da etiqueta não.

Com **Associar à minha conta** ligado, a app regista o recetor na API e escreve o token
nele. Se a app usar a API por HTTPS, o recetor usa o mesmo endereço. Para indicar outro:

```powershell
flutter run --dart-define=WISENTRY_DEVICE_API_URL=https://api.example.com
```

## Dimensões da sala

| Forma | Como |
|---|---|
| **Com a câmara** | Aponta-se, de perto, para onde cada parede toca no chão (dois pontos na parede da porta, um em cada outra), e encosta-se o telemóvel ao recetor e ao router. A porta, as placas, a zona habitual e o teto são opcionais. Precisa de um telemóvel com ARCore (Serviços Google Play para RA). |
| **Escrever as medidas** | Em metros, ou em passos (1 passo = 0,7 m). Depois toca-se no desenho para pôr o recetor e o router. |

Nos dois casos, escolhe-se em que está cada placa (mesa, parede…), o que propõe logo a altura. No
fim aparece a planta, onde se podem juntar móveis, portas e janelas.

- **Contas:** a câmara dá pontos do chão, o sítio do próprio telemóvel e uma linha de visão para o
  teto (`MeasureActivity.kt`). O retângulo da sala e as posições calculam-se em
  `lib/services/room_scan.dart`: a parede da porta dá a direção, e as outras três a largura e a
  profundidade.
- **Porque não os cantos:** ficam muitas vezes tapados por móveis, e um ponto do chão apontado de
  longe, rasante, erra cerca de 30 cm por cada grau de inclinação. Por isso a câmara só aceita
  pontos do chão a pelo menos 20° abaixo do horizonte (a menos de ~3,8 m com o telemóvel a 1,4 m).
- **O chão:** o ARCore encontra planos horizontais, desenhados a verde. Um plano a menos de 0,9 m
  do telemóvel, ou acima de outro mais baixo, é um móvel e não é aceite.
- **Privacidade:** nenhuma imagem é guardada nem enviada.
- **Sem Internet, ou antes de o recetor estar na conta:** a sala fica no telemóvel e segue sozinha
  mais tarde.

As medidas escolhem o modelo sugerido no passo **Modelo** (`POST /v1/models/recommendation`,
[backend_api.md](../docs/backend_api.md#choosing-a-model-for-a-room)). Por agora só conta o
tamanho; o resto da descrição fica guardado para regras melhores ([rooms.md](../docs/rooms.md)).
Uma API que ainda não sugere modelos responde 404, e a app mostra só a lista.

## Modo de demonstração

No ecrã de início de sessão, introduza `root` no email e `root` na palavra-passe
para entrar sem Firebase. É uma autenticação fictícia, apenas para
demonstrações: não dá acesso à API nem regista o token FCM, e a sessão mantém-se
até **Terminar sessão**. Sem configuração Firebase funcional, é a única forma de
entrar.

Em **Definições**, **Simular uma queda** cria uma ocorrência fictícia, com a palavra
*Demonstração*, e **Testar a notificação** mostra como é um aviso. Com uma conta real também
funcionam.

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

- Dizer que um alerta foi visto, ou se foi uma queda, não é sincronizado com o backend.
- As salas descritas na app são sempre retângulos, sem móveis rodados.
- A medição com a câmara ainda não foi experimentada num telemóvel.
