# LoRaWAN on the detector receiver

The detector receiver can send its alarms, severities and heartbeats over LoRaWAN (EU868,
The Things Network) instead of HTTPS over Wi-Fi. The choice is **WiSentry alert transport**
in menuconfig (`WISENTRY_ALERT_TRANSPORT`):

- **Wi-Fi**: the backend uplink of [`backend_api.md`](backend_api.md);
- **LoRaWAN** (the default for now, for debugging): 5-byte uplinks through TTN; the backend
  uplink does not start.

LoRa is meant to become a fallback for the Wi-Fi uplink; for debugging it replaces it. With
either transport the receiver stays connected to the access point (the emitter), because its
ping replies are the CSI source. Emitter router mode is not needed with LoRa.

The radio code is the `firmware/components/lora_comms` component: RadioLib 8.0.0 on plain
ESP-IDF (no Arduino or PlatformIO). `firmware/detector/main/alert_transport.c` routes the
detector's messages to the chosen transport.

## Wiring

The Dragino LoRa Bee v1.1 (SX1276) is on SPI2 of the FireBeetle 2 ESP32-C5:

| Dragino LoRa Bee v1.1 | FireBeetle 2 ESP32-C5 |
|---|---|
| 3.3V | 3V3 |
| GND | GND |
| SCK | GPIO23 |
| MOSI | GPIO24 |
| MISO | GPIO25 |
| NSS / CS | GPIO10 |
| NRESET / RST | GPIO8 |
| DIO0 | GPIO26 |
| DIO1 | Not connected |

GPIO26 is an ESP32-C5 strapping pin. If the board does not boot normally with the LoRa Bee
connected, read the strapping value in the ROM boot log (`boot:0x…`) and compare it with a
boot without the module.

## Radio behaviour

- **Activation.** ABP, LoRaWAN 1.0.x. RadioLib keeps the session, including the frame
  counters, in NVS (namespace `lora`) and saves it after every uplink, so a restart
  continues the counters. When there is no saved session (first boot, NVS erased, or keys
  changed), the log says `No usable saved session` and then `New ABP session`, and the frame
  counter starts again at 0.
- **Uplinks.** One unconfirmed uplink per message on FPort 2, with no retransmissions. Each
  fall message carries the event number, so the detected and assessed messages of one alarm
  can be matched.
- **Data rate.** Fixed, with ADR off (`WISENTRY_LORA_DATARATE`, default DR3 = SF9 at
  125 kHz, about 185 ms on air per message).
- **Duty cycle.** Enforced (`WISENTRY_LORA_DUTY_CYCLE_MS_PER_HOUR`, default 36000 ms per
  hour). That is the legal 1 % of the 868.0-868.6 MHz sub-band: at DR3, one uplink every
  18 s at most. Messages wait in an 8-slot queue. Heartbeats leave 2 slots free for fall
  messages.
- **TTN fair use.** The Things Network's fair use policy allows about 30 s of airtime per day,
  roughly 160 messages at DR3. A budget of 1250 ms per hour stays within it, but then about
  9 minutes pass between uplinks.
- **RX windows.** Without DIO1, the RX1/RX2 windows close on a software timeout instead of
  the radio's RxTimeout interrupt. Downlinks are not needed for unconfirmed uplinks. At DR0
  and DR1 the RX1 window runs past the start of RX2, and the log shows `RX windows … failed
  (-1105)` although the uplink was sent.
- **Timing on a 100 Hz tick.** RadioLib waits in spin loops. The component's HAL sleeps one
  FreeRTOS tick per loop instead of spinning, so the idle task and the detector keep running.
  The RX windows are widened by 40 ms (`LORA_RX_SCAN_GUARD_MS`) to absorb the resulting
  delay of up to 20 ms.

## Payload (layout v2)

Every message is 5 bytes on FPort 2. FPort 1 carried the earlier 3-byte layout. The
reference is `firmware/components/lora_comms/lora_payload.h`, tested in
`tests/test_firmware_lora_payload.py`.

| Byte | Heartbeat (type 0) | Fall detected (type 1) | Fall assessed (type 2) |
|---|---|---|---|
| 0 | `0x00` | `0x01` | `0x02` |
| 1 | room ID | room ID | room ID |
| 2 | heartbeat counter | event number | event number (same as detected) |
| 3 | CSI frames per second | confidence, % | confidence, % |
| 4 | flags | `0` | severity: 1 unknown, 2 recovered, 3 no_recovery |

Heartbeat flags:

| Bit | Value | Meaning |
|---|---|---|
| 0 | `0x01` | model loaded and running |
| 1 | `0x02` | detecting: a window ran within the last 2 s |
| 2 | `0x04` | most CSI frames had the wrong length |
| 3 | `0x08` | connected to the access point (CSI source) |
| 4 | `0x10` | first heartbeat after a reset |

The room ID is `WISENTRY_LORA_ROOM_ID`. Counters wrap at 256. Heartbeats go out at boot, at
the first Wi-Fi connection, and every `WISENTRY_LORA_HEARTBEAT_INTERVAL_MIN` minutes (30 by
default; 0 turns the periodic ones off).

TTN payload formatter (Applications → your app → Payload formatters → Uplink → Custom
JavaScript):

```javascript
function decodeUplink(input) {
  var b = input.bytes;
  if (input.fPort !== 2 || b.length !== 5) {
    return { errors: ["expected 5 bytes on FPort 2"] };
  }
  var severities = ["none", "unknown", "recovered", "no_recovery"];
  var data = { room_id: b[1], sequence: b[2] };
  if (b[0] === 0) {
    data.type = "heartbeat";
    data.csi_rate_hz = b[3];
    data.model_loaded = (b[4] & 1) !== 0;
    data.detecting = (b[4] & 2) !== 0;
    data.incompatible = (b[4] & 4) !== 0;
    data.wifi_connected = (b[4] & 8) !== 0;
    data.boot = (b[4] & 16) !== 0;
  } else if (b[0] === 1 || b[0] === 2) {
    data.type = b[0] === 1 ? "fall_detected" : "fall_assessed";
    data.confidence_percent = b[3];
    data.severity = severities[b[4]] || "unknown";
  } else {
    return { errors: ["unknown message type " + b[0]] };
  }
  return { data: data };
}
```

Messages reach TTN, not the backend. Forwarding them to the backend (a TTN webhook) would
change [`backend_api.md`](backend_api.md) and must be agreed with its implementer.

## TTN ABP credentials

1. If `firmware\components\lora_comms\lora_secrets.h` does not already exist, copy
   `lora_secrets.h.example` to that path. Do not overwrite an existing local secrets file.
2. In the copy, set `LORA_ABP_CREDENTIALS_CONFIGURED` to `1`, then paste:
   - `LORA_ABP_DEVADDR`: the TTN device address as a hexadecimal integer, for example
     `0x260ABCDEUL`.
   - `LORA_ABP_NWKSKEY`: the 16 network session key bytes, in the MSB-first order TTN shows.
   - `LORA_ABP_APPSKEY`: the 16 application session key bytes, MSB first.
3. Keep the real `lora_secrets.h` out of version control: `.gitignore` already excludes it.
   With the example's placeholders the radio does not start, and the log says
   `ABP credentials are not configured`.
4. Register the TTN device for ABP, EU868 and LoRaWAN 1.0.x, with the same keys. Keep
   TTN's frame counter checks on. After an NVS erase or a key change, the device starts
   again at frame counter 0, and TTN drops its uplinks until you reset the device's frame
   counters in the console. While debugging, the ABP option "Resets frame counters" avoids
   doing this by hand.

## Seeing the logs

At boot the receiver lowers every log tag to WARN. The `lora` and `alert` tags stay at INFO.
Where the logs go depends on `WISENTRY_USB_COLLECTOR`:

- **On (the tracked `sdkconfig`).** Once telemetry starts, which happens before the alert
  transport, logs travel as USB LOG frames. `idf.py monitor` then shows no LoRa lines. The
  Python collector writes them to `<capture>.log` during a session.
- **Off (production build).** Logs go to the plain console, so `idf.py monitor` shows them.
  Use this build for LoRa debugging, or start with the standalone test.

## Step 1: standalone test

This mode exercises the radio alone, with no Wi-Fi, CSI, detector or backend. From an
ESP-IDF 6.1 environment, in `firmware\detector`, run `idf.py menuconfig`. Under **WiSentry
alert transport**, enable **Standalone LoRaWAN test** (`WISENTRY_LORA_STANDALONE_TEST`).
Then build, flash and run `idf.py monitor`.

It sends:
- a heartbeat at boot: `00 01 00 00 10`;
- every 120 s (`WISENTRY_LORA_STANDALONE_INTERVAL_S`), a simulated fall: detected
  `01 01 NN 5F 00`, then assessed `02 01 NN 5F 03` 20 s later.

Expected log on the first boot:

```
lora: SX1276 on SPI2: SCK=23 MISO=25 MOSI=24 NSS=10 RST=8 DIO0=26, DIO1 not connected
lora: No usable saved session (-1115): starting a new one
lora: New ABP session: the frame counter starts at 0 (...)
lora: Ready: EU868 DR3, ADR off, airtime budget 36000 ms/h, DevAddr 260ABCDE
lora: Uplink fCnt=0 DR3 868100000 Hz 16 dBm payload 00 01 00 00 10
```

Check **Live Data** in the TTN console: a local `Uplink` line only proves that the radio
transmitted, not that a gateway received it. Turn the standalone test off again afterwards:
it is not meant to run for long on TTN.

## Step 2: LoRa as the alert transport

Leave the standalone test off and choose **LoRaWAN** under **Fall alert transport**. The
tracked `sdkconfig` already does. The receiver then runs as usual (Wi-Fi to the emitter,
CSI, detector). It sends a heartbeat at boot and another at the first Wi-Fi connection,
whose flags show whether the model runs and the CSI link is up. Each alarm sends a
`fall_detected`, and its severity sends a `fall_assessed` about 20 s later. The detector
task only queues the message, without waiting; the LoRa task sends it.

## Troubleshooting

| Log | Meaning |
|---|---|
| `ABP credentials are not configured` | `lora_secrets.h` is missing or still says `LORA_ABP_CREDENTIALS_CONFIGURED 0`. |
| `SX1276 start failed: -2 (no answer on SPI …)` | No answer from the radio: check SCK, MISO, MOSI, NSS, RST and 3V3. The task retries every 10 s. |
| `Uplink failed (-5)` | TX timeout: the TxDone interrupt never arrived. Check the DIO0 wire (GPIO26). |
| `Duty cycle: next uplink in N ms` | Normal: the airtime budget holds the next uplink. |
| `RX windows after fCnt=N failed (-1105)` | The uplink was sent; an RX window could not open in time (DR0 and DR1). Harmless for unconfirmed uplinks. |
| `Heartbeat N dropped: LoRa queue full` | Messages are produced faster than the duty cycle allows; falls keep 2 reserved slots. |
| Uplinks in the log but nothing in TTN | No gateway in range, wrong DevAddr or keys, or a frame counter below what TTN expects (see the credentials section). |
