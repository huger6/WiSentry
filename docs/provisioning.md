# Receiver provisioning protocol (version 1)

A new receiver has no network: it does not know the Wi-Fi network, the backend or which
room it watches. Provisioning gives it that configuration and, optionally, a model
package for the room.

There are two transports. Both carry the same messages:

| Transport | Use | Access control |
|---|---|---|
| **BLE** (primary) | Normal setup from the mobile app; the phone keeps its own Internet connection | Only while the provisioning window is open; LE Secure Connections pairing |
| **USB** (fallback) | Setup from a PC (`tools/provision.py`) or from a phone over a USB-C OTG cable, for example when BLE fails | Always available: physical access is the credential |

The messages use a small binary TLV format, the same on both transports, so the firmware
needs no JSON parser. Building them in Dart or Python takes a few lines (see
[Encoding examples](#encoding-examples)).

## Device behaviour

### Provisioning window

BLE advertising, and therefore BLE provisioning, is only active while the provisioning
window is open. The window opens when:

| Trigger | Window closes |
|---|---|
| The receiver has no valid configuration (first boot, or after a factory reset) | Only after a successful `FINISH` |
| The BOOT button is held for 3 s | 10 minutes after the last BLE activity, or on `FINISH` |
| Wi-Fi has kept failing for 10 minutes with a stored configuration | Same as above; the receiver keeps retrying Wi-Fi in the meantime |

- **BOOT button held for 10 s:** factory reset. It erases the configuration and the
  uploaded model, then reboots unconfigured with the default model.
- **Detection pauses while the window is open.** BLE and Wi-Fi share the radio and its
  airtime; the BLE stack also takes RAM. On `FINISH` the receiver stops BLE, frees it,
  and starts CSI capture and inference.
- **The LED** (GPIO15 on the FireBeetle 2 ESP32-C5) blinks slowly while the window is
  open and quickly while Wi-Fi is connecting.

USB provisioning works at any time, window or not. A configuration committed over USB
takes effect exactly as one committed over BLE: `COMMIT_CONFIG` reconnects Wi-Fi.

### Typical flow

```
App / tool                                        Receiver
    | connect (BLE: request MTU >= 185, pair)         |
    |-- GET_INFO ------------------------------------>|  device id, firmware, model, limits
    |-- SET_CONFIG (Wi-Fi SSID, password) ----------->|  stored in a pending configuration
    |-- SET_CONFIG (backend URL, token, room) ------->|
    |-- COMMIT_CONFIG ------------------------------->|  validated, saved to NVS
    |<-------------------- STATUS: WIFI_CONNECTING ---|  (notification)
    |<-------------------- STATUS: WIFI_CONNECTED ----|
    |<-------------------- STATUS: BACKEND_CHECKING --|  one heartbeat POST with the token
    |<-------------------- STATUS: ONLINE ------------|
    |-- MODEL_BEGIN / MODEL_CHUNK... / MODEL_COMMIT ->|  optional: room-specific model
    |-- FINISH -------------------------------------->|  window closes, detection starts
```

If Wi-Fi or the backend check fails, the status says why (see [STATUS](#status-tlvs)).
The app can correct the configuration with `SET_CONFIG` and send `COMMIT_CONFIG` again.

## Messages

Request:
```
u8 op | u8 request_id | payload...
```

Response:
```
u8 op | 0x80 | u8 request_id | u8 status | payload...
```

- `request_id` is chosen by the client and echoed back. A client sends one request at a
  time and waits for its response.
- An unsolicited status notification has op `0x82` (the `GET_STATUS` response) and
  `request_id = 0`; clients should therefore not use `request_id` 0.
- TLVs are `u8 type | u8 length | value[length]`. All integers are little-endian.
- Strings are not NUL-terminated.

### Operations

| Op | Name | Request payload | Response payload (status `OK`) |
|---:|---|---|---|
| `0x01` | `GET_INFO` | none | [INFO TLVs](#info-tlvs) |
| `0x02` | `GET_STATUS` | none | [STATUS TLVs](#status-tlvs) |
| `0x03` | `SET_CONFIG` | one or more [CONFIG TLVs](#config-tlvs) | none |
| `0x04` | `COMMIT_CONFIG` | none | none; progress arrives as STATUS notifications |
| `0x05` | `MODEL_BEGIN` | `u32 size`, `u8[32] sha256`, then optionally `u8 id_len`, `char[id_len] model_id` | `u16 max_chunk` |
| `0x06` | `MODEL_CHUNK` | `u32 offset`, `data` | `u32 next_offset` |
| `0x07` | `MODEL_COMMIT` | none | `u8 id_len`, `char[id_len] model_id` |
| `0x08` | `MODEL_USE_DEFAULT` | none | none |
| `0x09` | `FINISH` | none | none; the window closes after the response is sent |
| `0x0A` | `FACTORY_RESET` | the 4 bytes `52 53 45 54` (ASCII `RSET`), as a guard against accidental resets | none; the receiver reboots after the response |

- **`SET_CONFIG`** writes into a pending configuration in RAM. Repeated calls add or
  replace fields; the stored configuration only changes on `COMMIT_CONFIG`. A long URL
  or token can therefore go in its own request, so every message fits a small BLE MTU.
- **`COMMIT_CONFIG`** merges the pending fields with the stored configuration and checks
  that the required fields are present. It saves to NVS, then starts the connection
  test:
  1. Wi-Fi association;
  2. DHCP;
  3. one heartbeat to the backend (`POST /v1/heartbeat`, see [backend_api.md](backend_api.md)).

  A missing or invalid field returns `INVALID_FIELD` with the field's type as a one-byte
  payload.
- **`MODEL_BEGIN` / `MODEL_CHUNK` / `MODEL_COMMIT`** upload a [model package](model_package.md)
  into the `model` partition, replacing any package uploaded before.
  - `MODEL_BEGIN` switches the receiver to the default package and erases the partition.
  - Chunks must arrive in order (`offset` = the previous `next_offset`). A repeated chunk
    with the last offset is acknowledged again, so a lost response can be retried.
  - `MODEL_COMMIT` verifies the size, the SHA-256 announced in `MODEL_BEGIN` and every
    package validation rule. Only then does the uploaded package become the active one.
  - A failed or abandoned transfer leaves the default package active. Detection is
    paused during the provisioning window anyway.
  - A new `MODEL_BEGIN` abandons an unfinished transfer.
- **`MODEL_USE_DEFAULT`** erases the uploaded package and makes the package embedded in
  the firmware active again.

### CONFIG TLVs

| Type | Field | Value | Required |
|---:|---|---|---|
| `0x01` | `wifi_ssid` | 1–32 bytes | yes |
| `0x02` | `wifi_password` | 8–64 bytes (WPA2/WPA3-Personal) | yes |
| `0x03` | `backend_url` | 8–128 bytes, `https://host[:port][/base]`, no trailing `/` | yes |
| `0x04` | `device_token` | 16–128 bytes of printable ASCII without spaces or `"` | yes |
| `0x05` | `room_id` | 1–36 bytes, `[A-Za-z0-9._-]` | yes |
| `0x06` | `room_name` | 1–48 bytes of UTF-8 | no (defaults to `room_id`) |
| `0x07` | `heartbeat_interval_s` | u16, 60–3600 | no (default 300) |

- Plain `http://` URLs are accepted only by firmware built with the laboratory option
  `CONFIG_WISENTRY_ALLOW_HTTP`, for the local mock backend.
- The password and the token are write-only: no message ever returns them.

### INFO TLVs

| Type | Field | Value |
|---:|---|---|
| `0x01` | `protocol_version` | u8, `1` |
| `0x02` | `device_id` | string, `wisentry-` + 12 lowercase hex digits of the base MAC |
| `0x03` | `firmware_version` | string (ESP-IDF app version) |
| `0x04` | `configured` | u8: 0 = no stored configuration, 1 = configured |
| `0x05` | `model_id` | string (empty when no model is loaded) |
| `0x06` | `model_source` | u8: 0 none, 1 default, 2 uploaded |
| `0x07` | `model_hash` | 8 bytes: start of the active package's SHA-256 |
| `0x08` | `max_message` | u16: largest request this transport accepts |
| `0x09` | `max_model_size` | u32: size of the `model` partition in bytes |
| `0x0A` | `room_id` | string (only when configured) |
| `0x0B` | `wifi_ssid` | string (only when configured) |
| `0x0C` | `backend_url` | string (only when configured) |

### STATUS TLVs

| Type | Field | Value |
|---:|---|---|
| `0x01` | `state` | u8, see below |
| `0x02` | `wifi_error` | u8, see below |
| `0x03` | `ipv4` | 4 bytes, network order (only when connected) |
| `0x04` | `rssi` | i8 dBm (only when connected) |
| `0x05` | `wifi_channel` | u8 (only when connected) |
| `0x06` | `backend_http_status` | u16: HTTP status of the last check, 0 if no response |
| `0x07` | `backend_error` | u8: 0 none, 1 DNS, 2 connect, 3 TLS, 4 timeout, 5 HTTP status not 2xx |

| `state` | Name | Meaning |
|---:|---|---|
| 0 | `UNCONFIGURED` | No stored configuration |
| 1 | `CONFIGURED` | Configuration stored; no connection attempt in progress |
| 2 | `WIFI_CONNECTING` | Associating or waiting for DHCP |
| 3 | `WIFI_FAILED` | See `wifi_error`; retries continue with backoff |
| 4 | `WIFI_CONNECTED` | Has an IP address |
| 5 | `BACKEND_CHECKING` | Sending the check heartbeat |
| 6 | `BACKEND_FAILED` | See `backend_error` and `backend_http_status` |
| 7 | `ONLINE` | Wi-Fi and backend both work; ready for `FINISH` |
| 8 | `DETECTING` | Normal operation (window closed); only visible over USB |

| `wifi_error` | Name | Typical cause |
|---:|---|---|
| 0 | `NONE` | |
| 1 | `NOT_FOUND` | No network with this SSID on the model's band (5 GHz for the current models) |
| 2 | `AUTH_FAILED` | Wrong password, or the network's security mode is not supported |
| 3 | `ASSOC_FAILED` | The access point refused the association |
| 4 | `DHCP_TIMEOUT` | Associated, but no IP address |
| 5 | `DISCONNECTED` | Connection lost for another reason |

### Status codes

| Code | Name | Meaning |
|---:|---|---|
| 0 | `OK` | |
| 1 | `UNKNOWN_OP` | Op not supported by this firmware |
| 2 | `BAD_REQUEST` | Malformed message or TLV |
| 3 | `INVALID_FIELD` | A CONFIG field is out of range or missing; payload: `u8 field_type` |
| 4 | `BUSY` | Another request is still being processed |
| 5 | `NOT_ALLOWED` | Wrong order, e.g. `MODEL_CHUNK` without `MODEL_BEGIN` |
| 6 | `STORAGE_ERROR` | NVS or flash write failed |
| 7 | `BAD_OFFSET` | `MODEL_CHUNK` offset is not the expected one; payload: `u32 expected_offset` |
| 8 | `BAD_HASH` | Package SHA-256 differs from `MODEL_BEGIN` or from its own trailer |
| 9 | `BAD_PACKAGE` | Package fails the [validation rules](model_package.md#validation-rules) |
| 10 | `INCOMPATIBLE` | Valid package, but this firmware cannot run it (unknown `arch`, arena too small) |
| 11 | `TOO_LARGE` | Package larger than `max_model_size` |
| 12 | `MTU_TOO_SMALL` | BLE MTU below 185; request a larger MTU and retry |

## BLE transport

**Advertising.** The device name is `WiSentry-XXXX`, where `XXXX` is the last two bytes
of the MAC in uppercase hex. The advertisement includes the 128-bit service UUID, so the
app can filter its scan by it.

**GATT service.** `87a40000-da15-43ef-8ecf-0301cd46324e`

| Characteristic | UUID | Properties | Content |
|---|---|---|---|
| `CONTROL` | `87a40001-da15-43ef-8ecf-0301cd46324e` | write (with response), notify | Requests are written to it; responses are notified on it |
| `STATUS` | `87a40002-da15-43ef-8ecf-0301cd46324e` | read, notify | A `GET_STATUS` response with `request_id = 0`, notified on every state change |

**MTU.**
- A message must fit in one ATT packet: at most `MTU − 3` bytes, capped at 512.
- Clients must negotiate an MTU of at least 185. On Android, call `requestMtu(517)`;
  iOS negotiates a large MTU automatically.
- With a smaller MTU, the device answers every request with `MTU_TOO_SMALL`. That
  response fits in the default 20-byte payload.
- `MODEL_BEGIN` returns `max_chunk`, the largest `MODEL_CHUNK` data size for the current
  MTU.

**Security.**
- Both characteristics require an encrypted link. The first access makes the phone
  pair using LE Secure Connections, with bonding.
- Two Kconfig modes:

  | Mode | Kconfig | Protection |
  |---|---|---|
  | Default | — | "Just Works" pairing: encrypts the link against passive eavesdropping; the short provisioning window limits who can connect |
  | Passkey | `CONFIG_WISENTRY_PROV_PASSKEY` (6-digit value) | The phone asks the user for the passkey (MITM protection); intended to be printed on the device label |

**Flow control.** One request at a time. The response notification arrives after the
write is acknowledged. Model transfers use write-with-response for every chunk.

## USB transport

Provisioning messages travel in two new frame types of the USB protocol
([protocol.md](protocol.md)):

| Frame | Type ID | Direction | Payload |
|---|---:|---|---|
| `PROVISION` | 9 | Host → ESP | One request message (≤ 1024 bytes) |
| `PROVISION_RESULT` | 10 | ESP → Host | One response message, or an unsolicited status (`0x82`, `request_id = 0`) |

- These frames work in both session states, `IDLE` and `RUNNING`, and never renew the
  session watchdog.
- They will be added to `protocol_spec.json`, the C codec, `protocol.py`, `protocol.md`
  and the golden vectors in the same change, as the protocol rules require.
- Over USB, `max_message` is 1024 and `max_chunk` is 1018.

A phone can use this transport through a USB-C OTG cable. The receiver's USB
Serial/JTAG port appears as a standard CDC-ACM serial device, so a generic USB serial
plugin is enough.

## Encoding examples

`SET_CONFIG` with the SSID `Casa` and the password `segredo123`, request id 7:

```
03 07  01 04 43 61 73 61  02 0A 73 65 67 72 65 64 6F 31 32 33
op id  T  L  "Casa"       T  L  "segredo123"
```

Response:
```
83 07 00
```

Dart:

```dart
Uint8List setConfig(int requestId, Map<int, List<int>> fields) {
  final out = BytesBuilder()..addByte(0x03)..addByte(requestId);
  fields.forEach((type, value) {
    out..addByte(type)..addByte(value.length)..add(value);
  });
  return out.toBytes();
}
```

Python:

```python
def set_config(request_id: int, fields: dict[int, bytes]) -> bytes:
    body = b"".join(bytes([t, len(v)]) + v for t, v in fields.items())
    return bytes([0x03, request_id]) + body
```
