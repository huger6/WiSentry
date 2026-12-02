# LoRaWAN EU868 test on the detector receiver

The detector project uses ESP-IDF natively and RadioLib 8.0.0 (no PlatformIO or Arduino).
The LoRa Bee is driven by the SX1276 on SPI2. Keep the eight-wire connection unchanged:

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

`lora_comms` configures EU868 and the default 868.1, 868.3 and 868.5 MHz uplink
channels. RadioLib selects from the regional channel pool without reusing an available
channel until the pool is exhausted; the order is randomized rather than a forced
round-robin. This preserves the stack's duty-cycle scheduling. Class-A RX1/RX2 windows
are still observed for unconfirmed uplinks; DIO1 remains disconnected and the stack waits
for those windows in the LoRa task, not in the CSI/inference task.

The `CFG_eu868` and `CFG_sx1276_radio` flags belong to LMIC, not RadioLib. RadioLib selects
the region and radio through its `EU868` band and `SX1276` type, so defining LMIC flags
would not configure this implementation.

## TTN ABP credentials

1. If `firmware\components\lora_comms\lora_secrets.h` does not already exist, copy
   `lora_secrets.h.example` to that path. Do not overwrite an existing local secrets file.
2. In the copy, set `LORA_ABP_CREDENTIALS_CONFIGURED` to `1`, then paste:
   - `LORA_ABP_DEVADDR`: TTN device address as a hexadecimal integer, e.g.
     `0x260ABCDEUL` (replace this example with the full 32-bit TTN value).
   - `LORA_ABP_NWKSKEY`: the 16 network-session-key bytes in the displayed MSB-first order.
   - `LORA_ABP_APPSKEY`: the 16 application-session-key bytes in the displayed MSB-first order.
3. Keep the real `lora_secrets.h` out of version control; `.gitignore` already excludes it.
   The example contains only zero placeholders and will not enable radio startup.
4. Configure the TTN device for ABP, EU868 and a LoRaWAN 1.0.x session matching the keys.
   The application payload is sent on FPort 1. Keep TTN's frame-counter validation enabled;
   the receiver stores RadioLib's session and persistence buffers in NVS so counters survive
   normal restarts. Do not erase NVS or replace the keys while reusing the same TTN session.

## Isolated first transmission test

From an ESP-IDF 6.1 environment, run these commands from the repository root:

```powershell
cd firmware\detector
idf.py reconfigure
idf.py menuconfig
```

In **WiSentry LoRaWAN**, set **Standalone LoRaWAN gateway test** (`TEST_LORA_STANDALONE`)
to `y`. **Enable ABP LoRaWAN fall-alert uplink** is not required for this mode. Then:

```powershell
idf.py build
idf.py flash monitor
```

The standalone mode initializes NVS and the SX1276, then bypasses Wi-Fi, CSI, TinyML and
the backend. It queues `[0x01, 0x00, 0x64]` once at boot, followed by `[0x01, 0x01, 0x5F]`
every 30 seconds. Each simulated fall is sent up to three times, with a 4-second delay
between completed attempts and a 20-second cooldown between distinct fall events. EU868
duty-cycle limits can extend the actual interval.

The serial log reports the SPI pin mapping and `EV_TXSTART` / `EV_TXCOMPLETE` with status,
frame counter and frequency. Check **Live Data** in the TTN console for the uplink; a
successful local TX status alone does not prove gateway reception. The three-byte payload
is raw binary; configure a TTN payload formatter if you want to view its fields as JSON.

For normal detector operation, set **Enable ABP LoRaWAN fall-alert uplink** to `y` and
leave standalone mode disabled. The numeric room ID is configurable in menuconfig. The
inference callback only makes a zero-wait enqueue; transmission and retransmissions run
in the separate LoRa task.
