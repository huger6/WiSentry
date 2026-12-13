# LoRaWAN on the detector receiver

The detector receiver sends each alarm to the existing HTTPS API over Wi-Fi. When the API
cannot take it, for example with the router up but the internet down, the alarm also goes out
as a compact LoRaWAN uplink (EU868, The Things Network). The receiver stays connected to the
access point, because its ping replies are the CSI source (see
[Limit of the backup](#limit-of-the-backup)).

The radio code is the `firmware/components/lora_comms` component: RadioLib 8.0.0 on plain
ESP-IDF (no Arduino or PlatformIO). `firmware/components/detector_app/alert_transport.c`
queues outbound LoRa alerts while keeping the backend API task active.

Nothing has to be typed on the serial monitor: once the ABP keys are in `lora_secrets.h`
([TTN ABP credentials](#ttn-abp-credentials)) and the firmware is flashed, the radio task
starts at boot. A missing, unpowered or broken radio only affects LoRa: the task retries it
every 10 s, and the detector, Wi-Fi and API keep working. The first build downloads RadioLib
8.0.0, pinned by
`firmware/detector/dependencies.lock`, into `firmware/detector/managed_components/` (ignored
by git), so it needs internet once. Do not run `idf.py set-target`: the tracked `sdkconfig`
already targets esp32c5, and set-target would rebuild it from `sdkconfig.defaults`.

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
- **Uplinks.** Fall alerts are sent as three unconfirmed copies on FPort 2, with 4 s minimum
  spacing and successive EU868 default channels. A 20 s cooldown prevents repeats of the same
  event. Heartbeats are single uplinks. EU868 duty-cycle waits can extend the spacing.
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

## Payload

Every uplink is 3 bytes on FPort 2. Byte 0 is the room ID (`WISENTRY_LORA_ROOM_ID`), byte 1
is `0x00` for heartbeat or `0x01` for fall, and byte 2 is confidence (0-100). Heartbeats are
used by the isolated radio test only. In normal operation LoRa sends fall alerts only while
the Wi-Fi station is disconnected. The backend API retains its existing detailed detected
and assessed events.

TTN payload formatter (Applications → your app → Payload formatters → Uplink → Custom
JavaScript):

```javascript
function decodeUplink(input) {
  var b = input.bytes;
  if (input.fPort !== 2 || b.length !== 3) {
    return { errors: ["expected 3 bytes on FPort 2"] };
  }
  var data = { room_id: b[0], confidence_percent: b[2] };
  if (b[1] === 0) {
    data.type = "heartbeat";
  } else if (b[1] === 1) {
    data.type = "fall";
  } else {
    return { errors: ["unknown message type " + b[1]] };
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
        alert transports**, enable **Standalone LoRaWAN test** (`WISENTRY_LORA_STANDALONE_TEST`).
`WISENTRY_LORA_ENABLE` does not matter in this mode, which starts before the receiver's
services. Then build, flash and run `idf.py monitor`.

It sends:
- a heartbeat at boot: `01 00 00` (room 1);
- every 120 s (`WISENTRY_LORA_STANDALONE_INTERVAL_S`), a simulated fall: `01 01 5F`, sent
  three times with spacing and channel rotation.

Expected log on the first boot:

```
lora: SX1276 on SPI2: SCK=23 MISO=25 MOSI=24 NSS=10 RST=8 DIO0=26, DIO1 not connected
lora: No usable saved session (-1115): starting a new one
lora: New ABP session: the frame counter starts at 0 (...)
lora: Ready: EU868 DR3, ADR off, airtime budget 36000 ms/h, DevAddr 260ABCDE
lora: Uplink fCnt=0 DR3 868100000 Hz 16 dBm payload 01 00 00
```

Check **Live Data** in the TTN console: a local `Uplink` line only proves that the radio
transmitted, not that a gateway received it. Turn the standalone test off again afterwards:
it is not meant to run for long on TTN.

## Step 2: Wi-Fi API with LoRa backup

Leave the standalone test off and keep **Send fall alarms over LoRaWAN when the backend cannot
take them** enabled (`WISENTRY_LORA_ENABLE`, on by default). Every alarm still goes to the
API. It is also queued for LoRa:

- at once, when the Wi-Fi station is disconnected or the last backend request failed (log:
  `Fall alert queued for LoRa: the backend is unreachable`);
- otherwise when its first delivery attempt fails, at most about 10 s later (log: `Fall alert
  queued for LoRa: the backend did not receive it`).

While the API works, the log shows `LoRa on standby: the API is sending the alarm` and LoRa
stays silent. Once queued, the three copies go out even if the API recovers meanwhile. The API
queue keeps every event and sends it when the backend answers again; the LoRa message only
carries room, type and confidence. The low-priority radio task never blocks the detector or
the API queue.

To try it on a bench, connect the receiver to an access point without internet, such as
`firmware/emitter_offline`. Its first heartbeat fails, so the next alarm goes out over LoRa
at once. Do not use the router-mode emitter without its upstream network: it keeps scanning,
and the CSI rate collapses. Never let the radio transmit without its antenna.

### Limit of the backup

The detector needs the CSI of the access point's ping replies. If the access point itself goes
down, the CSI stops too, so the detector cannot confirm a new fall, and LoRa cannot send an
alarm the detector never raised. LoRa covers the internet or the backend failing while the
access point stays up. The standalone test checks the radio and the path to TTN, not fall
detection.

## Troubleshooting

| Log | Meaning |
|---|---|
| `ABP credentials are not configured` | `lora_secrets.h` is missing or still says `LORA_ABP_CREDENTIALS_CONFIGURED 0`. |
| `SX1276 start failed: -2 (no answer on SPI …)` | No answer from the radio: check SCK, MISO, MOSI, NSS, RST and 3V3. The task retries every 10 s. |
| `Uplink failed (-5)` | TX timeout: the TxDone interrupt never arrived. Check the DIO0 wire (GPIO26). |
| `Duty cycle: next uplink in N ms` | Normal: the airtime budget holds the next uplink. |
| `LoRa on standby: the API is sending the alarm` | Normal: the backend answered the last request; LoRa follows only if this delivery fails. |
| `Fall alert not queued for LoRa (cooldown or queue full)` | Another alarm was queued for LoRa less than 20 s before, or 8 messages already wait for the radio. |
| `RX windows after fCnt=N failed (-1105)` | The uplink was sent; an RX window could not open in time (DR0 and DR1). Harmless for unconfirmed uplinks. |
| `Heartbeat N dropped: LoRa queue full` | Messages are produced faster than the duty cycle allows; falls keep 2 reserved slots. |
| Uplinks in the log but nothing in TTN | No gateway in range, wrong DevAddr or keys, or a frame counter below what TTN expects (see the credentials section). |
