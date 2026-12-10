# Guia de teste LoRaWAN

Este guia cobre o rádio Dragino LoRa Bee v1.1 (SX1276, EU868) no FireBeetle 2 ESP32-C5 e
dois modos de utilização:

1. **Teste isolado:** verifica o rádio e a receção do uplink no The Things Network (TTN), sem
   Wi-Fi, CSI ou inferência.
2. **Emissor normal:** mantém o envio atual para a API Wi-Fi e usa LoRa como backup quando a
   estação Wi-Fi está desligada.

## O LoRa funciona sem comandos?

Depois de compilar e gravar o firmware com as credenciais ABP, o arranque do LoRa é automático;
não é preciso escrever um comando no monitor série para cada envio.

- No **emissor normal**, a task do rádio arranca no boot. Um alarme confirmado continua a ser
  enviado para a API e só é colocado na fila LoRa se o Wi-Fi estiver desconectado. Se o Wi-Fi
  reconectar antes da transmissão, a task descarta o alerta pendente ou cancela as cópias
  restantes.
- No **teste isolado**, o firmware envia um heartbeat ao arrancar e simula uma queda
  periodicamente. Este modo não executa o detetor.

É preciso configurar as chaves ABP, compilar e gravar o firmware pelo menos uma vez. Sem essas
chaves, o componente LoRa não inicia. O ficheiro local `firmware/components/lora_comms/lora_secrets.h`
já indica `LORA_ABP_CREDENTIALS_CONFIGURED 1`; confirma também que DevAddr, NwkSKey e AppSKey
correspondem ao dispositivo ABP registado no TTN. Não coloques as chaves neste documento nem
no Git.

## Cablagem

Confirma a alimentação e os oito fios antes de ligar o módulo:

| Dragino LoRa Bee v1.1 | FireBeetle 2 ESP32-C5 |
|---|---|
| 3.3V | 3V3 |
| GND | GND |
| SCK | GPIO 23 |
| MOSI | GPIO 24 |
| MISO | GPIO 25 |
| NSS / CS | GPIO 10 |
| NRESET / RST | GPIO 8 |
| DIO0 | GPIO 26 |
| DIO1 | Sem ligação |

O firmware usa SPI2, ABP e EU868. DIO1 não é necessário para uplinks não confirmados.

## Preparar o ESP-IDF

Abre uma consola ESP-IDF 6.1 configurada para o projeto. No PowerShell:

```powershell
cd C:\Projetos\WiSentry\firmware\detector
idf.py set-target esp32c5   # Só na primeira configuração do diretório de build
idf.py menuconfig
```

No `menuconfig`, as opções estão em **WiSentry alert transports** e **WiSentry LoRaWAN radio**.
O data rate por omissão é DR3. O ficheiro de segredos é local e ignorado pelo Git; não o
substituas por `lora_secrets.h.example` se já tiver as chaves corretas.

## Teste 1: só o rádio

Este é o teste mais simples para confirmar SPI, SX1276, sessão ABP e uplinks TTN:

1. Em `idf.py menuconfig`, ativa **Standalone LoRaWAN test**
   (`WISENTRY_LORA_STANDALONE_TEST`).
2. Deixa **Enable LoRaWAN backup when Wi-Fi is disconnected** desativado ou ativo; o modo
   isolado arranca antes dos serviços normais e não inicia Wi-Fi nem CSI.
3. Compila, grava e abre o monitor:

   ```powershell
   idf.py build
   idf.py -p COM5 flash monitor
   ```

   Troca `COM5` pela porta série da placa. Se já estiveres numa consola ESP-IDF Unix, usa o
   nome de dispositivo serial correspondente.

4. Procura no log `Ready: EU868`, seguido do heartbeat e, ao fim do intervalo de teste, de
   `Simulated fall`. Por omissão, a queda simulada ocorre a cada 120 segundos; podes ajustar
   `WISENTRY_LORA_STANDALONE_INTERVAL_S` no `menuconfig`.
5. Na consola TTN, abre **Live Data** da aplicação e confirma os uplinks. Uma queda simulada
   envia três cópias não confirmadas, separadas por pelo menos 4 segundos e rodadas pelos
   canais 868,1 / 868,3 / 868,5 MHz. O duty cycle pode aumentar esse intervalo.
6. Desativa **Standalone LoRaWAN test** depois do teste e volta a compilar/gravar para usar o
   emissor normal. Não deixes o teste contínuo ativo no TTN.

Exemplos do payload de 3 bytes em FPort 2, com sala 1:

| Payload | Significado |
|---|---|
| `01 00 00` | Heartbeat do teste isolado |
| `01 01 5F` | Queda simulada, confiança 95% |

O formato é `[sala, tipo, confiança]`; tipo `0x00` significa heartbeat e `0x01` significa
queda.

## Teste 2: emissor normal com backup LoRa

1. Desativa **Standalone LoRaWAN test**.
2. Ativa **Enable LoRaWAN backup when Wi-Fi is disconnected** (`WISENTRY_LORA_ENABLE`).
3. Compila e grava o firmware:

   ```powershell
   idf.py build
   idf.py -p COM5 flash monitor
   ```

4. Confirma que o emissor liga ao Wi-Fi, recebe CSI e inicia o detetor. Com Wi-Fi ligado,
   uma queda segue o percurso atual da API; o log deve indicar que o backup LoRa foi
   suprimido.
5. Para validar o backup, usa uma bancada controlada e provoca a perda da ligação Wi-Fi. Se
   o detetor confirmar uma queda enquanto a estação está desconectada, o alerta é colocado na
   fila LoRa sem bloquear a task de inferência. Confirma o uplink em **Live Data** no TTN.
6. Restabelece o Wi-Fi. Alertas LoRa que ainda estejam pendentes são descartados e as cópias
   que ainda não saíram são canceladas.

O evento continua a ser enviado para a fila da API mesmo sem Wi-Fi; essa fila mantém o
comportamento existente e tenta o envio quando a ligação regressar. O payload LoRa é apenas o
resumo sala/tipo/confiança; os detalhes do evento e da avaliação continuam na API.

### Limite importante do backup

O detetor depende de frames CSI do ponto de acesso. Se perder o Wi-Fi também interromper a
chegada de CSI, o firmware pode deixar de receber dados suficientes para confirmar uma nova
queda. Nesse caso, o LoRa não consegue transmitir um alarme que o detetor não produziu. O
teste isolado acima valida o rádio e o caminho até ao TTN, mas não valida deteção de quedas sem
CSI.

## Resolução rápida de problemas

| Mensagem ou sintoma | O que verificar |
|---|---|
| `ABP credentials are not configured` | `lora_secrets.h` existe e a macro está a `1`. |
| `SX1276 start failed: -2` | Alimentação 3V3, GND, SCK, MISO, MOSI, CS e RESET. |
| `Uplink failed (-5)` | DIO0 no GPIO 26 e ligação do rádio. |
| Log `Ready`, sem uplinks no TTN | Cobertura de gateway, EU868, DevAddr/chaves e frame counter do dispositivo. |
| Log de uplink, sem mensagem em Live Data | O rádio transmitiu; isso não prova que um gateway recebeu o pacote. Confirma cobertura e configuração TTN. |
| `Duty cycle: next uplink in ... ms` | Espera normal pelo limite de transmissão EU868 configurado. |

O código preserva o contador de frames ABP em NVS. Se apagares a NVS ou trocares as chaves,
alinha o frame counter no TTN antes de voltar a testar.
