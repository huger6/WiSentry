# Receiver setup over BLE and USB (version 2)

A receiver needs to know its Wi-Fi network, its room and, optionally, the backend. Setup
gives it that configuration. It can also install a new **model** or a whole new
**firmware**, without ESP-IDF.

The firmware is [`firmware/detector_ble`](../firmware/detector_ble/README.md). There are
two ways to reach it, and both carry the same messages:

| Way | Used by | What protects it |
|---|---|---|
| **BLE** | The Android app | The 24-character code on the device label, and encryption |
| **USB cable** | The PC (`tools/provision.py`) and the Android app (USB-C OTG) | Physical access to the board |

The numbers of all messages are in `provisioning_spec.json`. The firmware (C), the PC tool
(Python) and the app (Dart) are tested against it and against
`docs/provisioning_golden_vectors.json`.

## Detecting and setup never run together

The receiver either detects falls or is in setup. It **restarts** to change from one to the
other:

- BLE needs most of the free memory, so it could not share it with the detector.
- A new model or firmware is loaded cleanly at the next start.
- BLE never competes with CSI capture for the radio.

### When setup opens

| Trigger | How it ends |
|---|---|
| There is no Wi-Fi network to join (new board, or after a factory reset), only in builds with an empty `WIFI_SSID`: since 2026-12-10 the tracked `sdkconfig` falls back to the emitter's network | Only when a network is stored |
| BOOT is held for 3 to 5 seconds, then released | `FINISH`, or 10 minutes without requests |
| The PC or the app asks over USB (`ENTER_SETUP`) | Same |
| The stored network has failed for 10 minutes | Same; it also ends when that network works again, tried once a minute |

A crash during setup never brings setup back: the next start detects.

### Button and LED

The FireBeetle 2 ESP32-C5 has its BOOT button on GPIO28 and its LED on GPIO15.

| Hold BOOT for | LED while holding | What happens |
|---|---|---|
| 3 to 5 s, then release | Steady | Opens setup |
| 5 to 10 s, then release | Blinks very fast | Prints the label code on the USB console |
| 10 s | Off again | **Factory reset**: erases Wi-Fi, room and backend, then restarts |

A factory reset keeps the label code and the uploaded model. It deletes the alerts still
waiting to be sent, so that they never reach the next owner.

| LED | Meaning |
|---|---|
| Off | Detecting |
| Blinks once per second | Setup is open |
| Blinks five times per second | Connecting to Wi-Fi |

## The label code

Each receiver creates its own code once: 24 hexadecimal characters (96 random bits), stored
in NVS. Whoever has it can configure the receiver over BLE **and install any
`wisentry_detector_ble` firmware on it**. Keep it on the device and out of Git, logs and
messages.

To prepare a label:

1. Stop `serial_collector.py` and the ESP-IDF monitor.
2. Run `python tools\provision.py --port COM19 label`. Holding BOOT for 5 to 10 s prints it
   too.
3. Write the code on that board's label.

Erasing the NVS partition (for example `idf.py erase-flash`) creates a new code, and the old
label stops working.

### The test code `root`

With `CONFIG_WISENTRY_SETUP_ROOT_CODE` (on in the tracked `sdkconfig`, off by default), the
receiver also accepts the code `root` over BLE. **While setup is open, anyone within Bluetooth
range can then configure it, read its label code and install a firmware on it.** Turn the
option off, and build again, on a receiver that someone depends on.

- It works only when setup was opened at the receiver: BOOT, USB, or a new board. It is refused
  when setup opened by itself because Wi-Fi failed.
- `GET_LABEL` then works over BLE too, so that the app can register the receiver with the real
  label code. The API never accepts `root`.
- The phone appends the bytes of `root_hint` (`provisioning_spec.json`) to its session messages,
  because Security 1 mixes the code into the key in the first message.

## BLE

The app scans for `WiSentry-XXXXXX` (the last three bytes of the MAC). The service comes
from ESP-IDF's `protocomm`, with its **Security 1**: an X25519 key exchange combined with
the label code, then AES-CTR encryption of every message.

| Characteristic | UUID |
|---|---|
| Service | `021a9004-0382-4aea-bff4-6b3f1c5adfb4` |
| `prov-session` (key exchange) | `021aff51-0382-4aea-bff4-6b3f1c5adfb4` |
| `proto-ver` | `021aff53-0382-4aea-bff4-6b3f1c5adfb4` |
| `custom-data` (the messages below) | `021aff54-0382-4aea-bff4-6b3f1c5adfb4` |

- A request is **written** to `custom-data`, and its response is **read** from it.
- A request has at most 512 bytes, and at most the negotiated MTU minus 3. The app needs an
  MTU of 185 or more.
- A lost message leaves the encryption out of step, so a request is never repeated on the
  same connection. The client connects again and continues.
- Wi-Fi uses modem sleep during setup, which ESP-IDF requires while BLE is on.

## USB

Messages travel in two frame types of the [USB protocol](protocol.md): `PROVISION` (9, to
the receiver) and `PROVISION_RESULT` (10, back). A request has at most 1024 bytes.

While detecting, only `GET_INFO`, `GET_STATUS`, `GET_LABEL` and `ENTER_SETUP` work. Clients
send `ENTER_SETUP`, wait for the restart and continue. The PC tool and the app do this on
their own.

## Messages

```
Request    u8 op | u8 request_id | payload
Response   u8 op + 0x80 | u8 request_id | u8 status | payload
```

- The client sends one request at a time and waits for its response.
- Fields are `u8 type | u8 length | value`. Integers are little-endian. Strings are UTF-8
  with no terminator.

| Op | Name | Request payload | Response payload |
|---:|---|---|---|
| 1 | `GET_INFO` | — | [Info fields](#info-fields) |
| 2 | `GET_STATUS` | — | [Status fields](#status-fields) |
| 3 | `SET_CONFIG` | [Config fields](#config-fields) | — |
| 4 | `COMMIT_CONFIG` | Optional `u8 flags` (1 = save without testing) | — |
| 5 | `UPLOAD_BEGIN` | `u8 kind`, `u32 size`, `u8[32] sha256` | `u16 max_chunk`, `u32 next_offset` |
| 6 | `UPLOAD_CHUNK` | `u32 offset`, data | `u32 next_offset` |
| 7 | `UPLOAD_COMMIT` | — | `u8 length`, model ID or firmware version |
| 8 | `UPLOAD_ABORT` | — | — |
| 9 | `USE_DEFAULT_MODEL` | — | — |
| 10 | `FINISH` | — | —; restarts 1.5 s later and detects |
| 11 | `FACTORY_RESET` | The 4 bytes `RSET`, against accidents | —; restarts |
| 12 | `ENTER_SETUP` (USB only) | — | —; restarts into setup |
| 13 | `GET_LABEL` (USB, or BLE with the test code) | — | 24 ASCII characters |

### Configuration

1. `SET_CONFIG` stores fields in RAM. If one field is wrong, none of that message is kept.
2. `COMMIT_CONFIG` combines them with the configuration in use, then tests the Wi-Fi.
3. **Nothing is saved unless the Wi-Fi works.** A wrong password never replaces a good one.
4. After saving, the receiver sends one heartbeat to the backend, if there is one. A backend
   failure does not undo the save.
5. `GET_STATUS` shows the progress.

After an accepted commit the pending fields are forgotten, so a client that retries sends
all of them again.

### Config fields

| Type | Field | Value |
|---:|---|---|
| 1 | `wifi_ssid` | 1–32 bytes |
| 2 | `wifi_password` | 8–64 bytes (WPA2/WPA3-Personal) |
| 3 | `backend_url` | 8–128 bytes: `https://host[:port][/base]`, no final `/`; empty removes it |
| 4 | `device_token` | 16–128 printable ASCII characters, no space or `"`; empty removes it |
| 5 | `room_id` | 1–36 of `[A-Za-z0-9._-]` |
| 6 | `room_name` | 1–48 bytes; a new `room_id` without a name uses the ID |
| 7 | `heartbeat_interval_s` | u16, 60–3600 |

- The backend needs both its URL and its token, or neither. With neither, alarms stay on
  the receiver.
- `http://` works only with the laboratory option `WISENTRY_ALLOW_HTTP`.
- No message ever returns the password or the token.

### Uploads (model and firmware)

`kind` is 1 for a [model package](model_package.md) and 2 for a firmware image (`.bin`).

1. `UPLOAD_BEGIN` announces the size and the SHA-256. Beginning the **same file** again
   continues where it stopped, for example after a lost connection.
2. `UPLOAD_CHUNK` sends the bytes in order. A repeated last chunk is acknowledged again; any
   other wrong offset returns `BAD_OFFSET` with the expected one.
3. `UPLOAD_COMMIT` checks everything and selects the file for the next start.
4. `FINISH` restarts.

| | Model | Firmware |
|---|---|---|
| Written to | `model` partition (256 KB) | The application slot not running (1792 KB) |
| Checked | SHA-256, every [package rule](model_package.md#validation-rules), memory needed | SHA-256, chip, image checksum, project name `wisentry_detector_ble` |
| If the upload fails | The built-in model runs | The current firmware stays |
| If the new one is bad | Refused at `UPLOAD_COMMIT` | The bootloader goes back to the previous firmware if the new one resets within 30 s |

The firmware image is **not signed**: the label code (BLE) or the cable (USB) is the only
protection. This is enough for a research project. A product would add signed images.

### Info fields

| Type | Field | Value |
|---:|---|---|
| 1 | `protocol_version` | u8, `2` |
| 2 | `device_id` | `wisentry-` + 12 hex digits |
| 3 | `firmware_version` | string |
| 4 | `configured` | u8: a Wi-Fi network is stored |
| 5 | `model_id` | string, empty without a model |
| 6 | `model_source` | u8: 0 none, 1 built in, 2 uploaded |
| 7 | `model_hash` | First 8 bytes of the package's SHA-256 |
| 8 | `max_message` | u16 |
| 9 | `max_model_size` | u32 |
| 10, 16, 11, 12 | `room_id`, `room_name`, `wifi_ssid`, `backend_url` | Only when configured |
| 13 | `project_name` | string |
| 14 | `max_firmware_size` | u32 |
| 15 | `setup_mode` | u8: 1 in setup, 0 while detecting |

### Status fields

| Type | Field | Value |
|---:|---|---|
| 1 | `state` | u8, see below |
| 2 | `wifi_error` | u8: 0 none, 1 not found, 2 wrong password or security, 3 refused, 4 no IP address, 5 other |
| 3, 4, 5 | `ipv4`, `rssi`, `wifi_channel` | Only when connected |
| 6 | `backend_http_status` | u16, 0 without a response |
| 7 | `backend_error` | u8: 0 none, 1 DNS, 2 connect, 3 TLS, 4 timeout, 5 HTTP status, 6 other |
| 8, 9, 10 | `upload_kind`, `upload_offset`, `upload_size` | Only during an upload |

| `state` | Name | Meaning |
|---:|---|---|
| 0 | `UNCONFIGURED` | Nothing stored |
| 1 | `CONFIGURED` | Stored, nothing in progress |
| 2 | `WIFI_CONNECTING` | Testing |
| 3 | `WIFI_FAILED` | Nothing was saved; see `wifi_error` |
| 4 | `WIFI_CONNECTED` | Saving |
| 5 | `BACKEND_CHECKING` | Saved; sending the check heartbeat |
| 6 | `BACKEND_FAILED` | Saved; see `backend_error` |
| 7 | `ONLINE` | Saved; Wi-Fi and backend work |
| 8 | `DETECTING` | Normal operation (USB only) |
| 9 | `SAVE_FAILED` | Wi-Fi worked, the flash write did not |
| 10 | `LOCAL_ONLY` | Saved; Wi-Fi works, no backend configured |

### Status codes

| Code | Name | Meaning |
|---:|---|---|
| 0 | `OK` | |
| 1 | `UNKNOWN_OP` | This firmware does not know the request |
| 2 | `BAD_REQUEST` | Malformed |
| 3 | `INVALID_FIELD` | Payload: the field's type |
| 4 | `BUSY` | Testing a network; ask again |
| 5 | `NOT_ALLOWED` | Wrong order, or wrong transport |
| 6 | `STORAGE_ERROR` | A flash write failed |
| 7 | `BAD_OFFSET` | Payload: `u32` expected offset |
| 8 | `BAD_HASH` | The bytes do not match the announced SHA-256 |
| 9 | `BAD_PACKAGE` | Not a valid model or firmware |
| 10 | `INCOMPATIBLE` | Valid, but not for this receiver |
| 11 | `TOO_LARGE` | |
| 12 | `SETUP_REQUIRED` | Send `ENTER_SETUP` first |

## Using it

**App.** Open **Configurar recetor**, choose Bluetooth or cable, fill in the form and press
**Guardar e testar**. Models and firmwares come from the backend or from files on the phone.
The app's user interface supports Android only.

**PC.**

```powershell
python tools\provision.py --port COM19 info
python tools\provision.py --port COM19 config --ssid Casa --room-id sala-01 --room-name "Sala de estar"
python tools\provision.py --port COM19 config --backend-url https://api.example.com
python tools\provision.py --port COM19 model sala.wsm
python tools\provision.py --port COM19 model --default
python tools\provision.py --port COM19 firmware firmware\detector_ble\build\wisentry_detector_ble.bin
python tools\provision.py --port COM19 factory-reset --yes
```

Passwords and tokens are asked for, so they stay out of the shell history. `--stay` keeps
setup open afterwards.

**Backend.** With **Associar à minha conta** on, the app registers the receiver and writes
its token by itself
([backend_api.md](backend_api.md#registering-a-receiver-from-the-app)). The administrator
commands in [`backend/README.md`](../backend/README.md) still work; their token goes into
**Opções avançadas**.

Erasing the NVS partition changes the label code. The receiver's single caregiver can still
register it again; with several caregivers, an administrator must free it first.

## Troubleshooting

| Problem | What to check |
|---|---|
| The app finds no receiver | The LED must blink once per second. Hold BOOT for 3 s. |
| The code is refused | It belongs to that board? After an NVS erase, the label is out of date. |
| Wi-Fi not found | Current models need a 5 GHz network. |
| The app never opens the cable | Use a data cable and a phone with USB OTG, and accept Android's permission. |
| The PC tool gets no answer | Close `serial_collector.py` and the monitor. Is it the `detector_ble` firmware? |
| An upload stops | Choose the same file again: it continues. |
| The old firmware is back after an update | The new one reset within 30 s. Read its boot log with the monitor. |
