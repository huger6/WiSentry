# Backend API (version 1)

This document is the contract between the receiver firmware and the backend. The
backend receives fall alerts and heartbeats from receivers and forwards alerts to the
caregivers' phones as FCM push notifications. The last section lists what a real backend
must implement. `tools/mock_backend.py` implements the device-facing part, for testing
the firmware without a real backend.

```
Receiver --HTTPS POST /v1/events-----> Backend --FCM--> Caregiver app
         --HTTPS POST /v1/heartbeat--> (device status, "detector online")

App --HTTPS /v1/caregivers/me/devices--> Backend   register a receiver, get its token
App --BLE/USB provisioning (provisioning.md)---------> Receiver  Wi-Fi, backend URL, token, room
```

## Transport and authentication

- **HTTPS only.**
  - TLS 1.2 or 1.3, with SNI.
  - The server certificate must chain to a public CA in the ESP-IDF certificate bundle
    (Let's Encrypt, Google Trust Services as used by Firebase/Cloud Run, and so on).
    Self-signed certificates are not supported.
  - Render sends `GTS Root R4` signed by `GlobalSign Root CA`, a root that the ESP-IDF bundle
    no longer has. The detectors therefore set `CONFIG_MBEDTLS_CERTIFICATE_BUNDLE_CROSS_SIGNED_VERIFY`,
    so that the chain can stop at `GTS Root R4`. Without it, setup reports a TLS error.
  - Plain HTTP works only with firmware built with the laboratory option
    `CONFIG_WISENTRY_ALLOW_HTTP`, for the mock backend.
- **Endpoints.** The receiver stores a base URL (`backend_url`, e.g.
  `https://api.example.com` or `https://api.example.com/wisentry`) and appends the paths
  below.
- **Headers.**
  - `Authorization: Bearer <device_token>`. The token is unique per device and issued by
    the backend.
  - `Content-Type: application/json`. The body is UTF-8, without compression, and at
    most 1 KB.
  - `User-Agent: WiSentry/<firmware_version>`.
- **Device timeouts.** 10 s to connect (including TLS) and 15 s for the whole request.

## Identifiers

| Name | Format | Example |
|---|---|---|
| `device_id` | `wisentry-` + 12 lowercase hex digits of the base MAC | `wisentry-a0b1c2d3e4f5` |
| `event_id` | `<device_id>-<boot_count>-<sequence>` | `wisentry-a0b1c2d3e4f5-12-3` |

- `boot_count` is kept in NVS and increases at every boot. `sequence` restarts at 1 on
  every boot.
- When NVS holds no counter (first boot, or after the NVS partition was erased),
  `boot_count` starts at a random value between 1 and 2^31 − 1. Otherwise an erased
  receiver would repeat old event IDs, and the backend would drop new falls as duplicates.
- An `event_id` is therefore unique without a clock, and it stays the same when a message
  is retried or survives a reboot in the persistent queue.

## Time

The receiver does not sync a wall clock. Every message carries `age_ms`: the
milliseconds between the detection and the moment this attempt was sent, measured with
the device's monotonic clock. The backend computes:

```
occurred_at = time the request was received − age_ms
```

The error is the network latency of that request, normally well under a second. The
value stays correct for messages that waited in the queue during an outage.

**Exception: messages kept across a reboot.** The receiver cannot know how long it was
switched off. Their `age_ms` is the age when they were saved plus the time since the new
boot: a lower bound, so `occurred_at` comes out later than the real time by the
off-time. They keep their original `event_id`, whose `boot_count` is older than the one in
the receiver's current heartbeats, so the backend can recognise them.

## `POST /v1/events`

Each fall is reported in two stages, both with the same `event_id`:

| Stage | Sent | `severity` |
|---|---|---|
| `detected` | As soon as the alarm fires | `pending` |
| `assessed` | About 20 s later, after the stillness check | `no_recovery`, `recovered` or `unknown` |

```json
{
  "schema": 1,
  "device_id": "wisentry-a0b1c2d3e4f5",
  "event_id": "wisentry-a0b1c2d3e4f5-12-3",
  "stage": "detected",
  "type": "possible_fall",
  "severity": "pending",
  "age_ms": 840,
  "room_id": "sala-01",
  "room_name": "Sala de estar",
  "probability": 0.91,
  "model_id": "global_v1",
  "model_hash": "3fa2c1d4e5f60718",
  "firmware": "0.4.0"
}
```

| Field | Type | Notes |
|---|---|---|
| `schema` | int | `1`. A backend must accept fields it does not know, and keep them in the event log. |
| `device_id` | string | Must match the device the token belongs to. |
| `event_id` | string | Idempotency key. |
| `stage` | string | `detected` or `assessed`. |
| `type` | string | `possible_fall` (the only type in version 1). |
| `severity` | string | `pending` for `detected`. For `assessed`: `no_recovery` (still after the fall), `recovered` (moving again) or `unknown` (not enough data, e.g. the CSI stream stopped). |
| `age_ms` | int | See [Time](#time). |
| `room_id`, `room_name` | string | From provisioning. |
| `probability` | number | Highest window probability of the alarm, 0–1. Useful for research and false-alarm analysis. |
| `model_id`, `model_hash` | string | The package that raised the alarm ([model_package.md](model_package.md)). |
| `firmware` | string | Firmware version. |

**Idempotency.** The receiver may send the same `(event_id, stage)` more than once,
because a response can be lost after the backend stored the event. The backend must
reply 2xx to duplicates without sending a second push. An `assessed` message can, in
rare cases, arrive for an event the backend never stored (for example, the `detected`
message was dropped after a permanent error). The backend should then create the event
from it.

## `POST /v1/heartbeat`

Sent:
- every `heartbeat_interval_s` (default 60 s; 300 s before 2026-12-05);
- about 22 s after Wi-Fi connects (two detector statistics periods), so that `csi_rate_hz`
  and `state` already describe the connected receiver;
- once during provisioning, to test the token (`COMMIT_CONFIG` in
  [provisioning.md](provisioning.md)).

```json
{
  "schema": 1,
  "device_id": "wisentry-a0b1c2d3e4f5",
  "firmware": "0.4.0",
  "boot_count": 12,
  "uptime_s": 3600,
  "reset_reason": "power_on",
  "state": "detecting",
  "room_id": "sala-01",
  "rssi": -48,
  "wifi_channel": 36,
  "csi_rate_hz": 99.6,
  "model_id": "global_v1",
  "model_hash": "3fa2c1d4e5f60718",
  "model_source": "default",
  "model_status": "ok",
  "warnings": [],
  "pending_events": 0,
  "last_error": "",
  "free_heap": 123456
}
```

| Field | Values |
|---|---|
| `state` | `provisioning` (window open, detection paused), `warming_up` (filling the first window after a start or a gap), `detecting`, `no_model`, `model_incompatible` (CSI frames do not match the package's `csi_len`) |
| `reset_reason` | `power_on`, `software`, `panic`, `watchdog`, `brownout`, `other` |
| `model_source` | `default` (embedded in the firmware), `uploaded`, `none` |
| `model_status` | `ok`, `incompatible`, `none` |
| `warnings` | Any of `channel_mismatch`, `bandwidth_mismatch`, `low_csi_rate`, `queue_full` |
| `last_error` | Short machine-readable text, e.g. `http_503`, `tls`, `auth_401`; empty when the last request succeeded |

The response is any 2xx. A JSON body is optional. Version 1 reads one optional field:

```json
{ "heartbeat_interval_s": 300 }
```

## Responses and retries

| Response | Device behaviour |
|---|---|
| 2xx | Delivered; removed from the queue. |
| 400, 404, 409, 413, 422 | Permanent error; the message is dropped and `last_error` records the status. |
| 401, 403 | Token rejected. The message stays queued and is retried every 15 minutes; `last_error = auth_<status>`. Re-provisioning with a new token clears it. |
| 408, 429, 5xx, DNS, connection, TLS errors, timeouts | Retried with exponential backoff: 2 s doubling up to 300 s, with ±20 % jitter. A `Retry-After` header in seconds is honoured, up to 300 s. |

**Queue.**
- Events wait in a FIFO queue of 16 messages, kept in NVS, so a `detected` event
  survives a reboot or a power cut.
- Messages are sent in order. An `assessed` message is therefore never delivered before
  its `detected` message.
- When the queue is full, the oldest `assessed` message is dropped first, then the
  oldest `detected` message. The heartbeat then carries the `queue_full` warning.
- Heartbeats are not queued: only the latest one is sent.

## Push notifications expected by the app

The app (`mobile/`) already parses an FCM data message with `type = possible_fall` and
the fields below. All FCM data values are strings.

```json
{
  "type": "possible_fall",
  "event_id": "wisentry-a0b1c2d3e4f5-12-3",
  "room_id": "sala-01",
  "room_name": "Sala de estar",
  "occurred_at": "2026-11-24T17:00:00Z",
  "severity": "pending"
}
```

For the `assessed` stage, the backend sends a second data message:

```json
{
  "type": "severity_update",
  "event_id": "wisentry-a0b1c2d3e4f5-12-3",
  "severity": "no_recovery"
}
```

- The app stores a `severity_update` against the existing event and displays it in
  the alert list and details, rather than adding a duplicate event.
- A `no_recovery` update also produces a high-priority notification ("sem
  recuperação").

When a detector goes offline, the backend sends:

```json
{
  "type": "device_offline",
  "device_id": "wisentry-a0b1c2d3e4f5",
  "room_id": "sala-01",
  "room_name": "Sala de estar"
}
```

The app displays an offline notification. Device association and status are
available in the authenticated device list.

## Caregivers of a receiver

Every caregiver linked to a receiver gets its pushes. In the app, the caregiver is the person
holding the phone, so it offers to call the **other** caregivers of the receiver.

| Endpoint | What it does |
|---|---|
| `GET /v1/caregivers/me` | `uid`, `email`, `name` and `phone` of the caregiver |
| `PATCH /v1/caregivers/me` | `{"phone": "+351 912 345 678"}` sets the caregiver's own number; `null` or `""` clears it. 422 when it is not a phone number. |
| `GET /v1/caregivers/me/devices` | Each device also has `other_caregivers`: `[{"name", "phone"}]`, without the caller |

- The phone is optional and written by its owner. Only the caregivers of the same receivers see
  it, together with the name. Emails are never shared.
- A second caregiver joins by setting up the receiver in their own app, with the label code.

## Alert history

`GET /v1/caregivers/me/alerts`, with a Firebase ID token, answers the caregiver's latest
falls, newest first (200 at most). A push can be lost, or the phone can be new: without this
list, those falls would never appear in the app.

```json
[
  {
    "event_id": "wisentry-a0b1c2d3e4f5-12-3",
    "device_id": "wisentry-a0b1c2d3e4f5",
    "room_id": "sala-01",
    "room_name": "Sala de estar",
    "occurred_at": "2026-11-24T17:00:00Z",
    "severity": "no_recovery"
  }
]
```

- `severity` is `pending` until the `assessed` stage arrives.
- The room is the device's current one.
- Falls received before the device was linked to the caregiver are left out: they may belong
  to another family.
- Seeing an alert, and saying whether it was a real fall, stay on the phone.

## Registering a receiver from the app

```
App      -> API       POST /v1/caregivers/me/devices   (with a proof of the label code)
API      -> App       201 {device_token}               pending; the old token still works
App      -> Receiver  SET_CONFIG backend_url + device_token, COMMIT_CONFIG (BLE or USB)
Receiver -> API       first request with the new token
API                   activates the token and links the caregiver
```

All these endpoints need `Authorization: Bearer <firebase_id_token>`.

| Endpoint | What it does |
|---|---|
| `POST /v1/caregivers/me/devices` | Creates a pending claim. 201 with the token, shown **once**. |
| `PATCH /v1/caregivers/me/devices/{device_id}` | Changes `room_name`. 204, or 404 when not linked. |
| `DELETE /v1/caregivers/me/devices/{device_id}` | Removes only this caregiver. 204, or 404. |

```json
{ "device_id": "wisentry-a0b1c2d3e4f5", "room_id": "sala-01", "room_name": "Sala", "label_proof": "5b634e93..." }
```

```json
{ "device_id": "wisentry-a0b1c2d3e4f5", "device_token": "<43 characters>", "expires_at": "2026-12-02T18:30:00Z" }
```

- **`label_proof`** is the SHA-256, in lowercase hex, of
  `wisentry-label-v1:<device_id>:<label code>`. It shows that the user has the label or the
  cable, without sending the code. A `device_id` alone is not secret.
- **`room_id` and `room_name`** follow the receiver's own rules
  ([provisioning.md](provisioning.md#config-fields)).
- **A claim** is valid for 30 minutes. A new one by the same caregiver for the same receiver
  replaces it.

**Who may claim a receiver:**

| Receiver | Allowed |
|---|---|
| Never registered, or freed by an administrator | Anyone |
| Registered with a label proof | Whoever sends the same proof |
| Any other case | Only its single caregiver |

The rule is checked again when the token is first used. Everyone else gets 403; an
administrator can free the receiver with `python -m backend.app.release_device`.

**Limits.** 10 claims per caregiver per hour, refused ones included; then 429 with
`Retry-After`.

## Room description

A caregiver can describe the room of a receiver in the app: size, furniture, and where the
receiver and the router are. Its size chooses a model
([Choosing a model for a room](#choosing-a-model-for-a-room), [rooms.md](rooms.md)).

| Endpoint | What it does |
|---|---|
| `GET /v1/caregivers/me/devices/{device_id}/room` | `description` and `updated_at`, both null when nobody described it |
| `PUT /v1/caregivers/me/devices/{device_id}/room` | Replaces the description. The body is the description. |

- **Format.** [room_description_example.json](room_description_example.json): the fields of a
  room, with `receiver` and `emitter` in the place of `setups`. Both boards must be complete;
  the other fields may be null.
- **Errors.** 422 with every mistake in `detail`; 404 when the receiver is not linked to the
  caregiver.
- **Privacy.** Only linked caregivers see it. It is deleted when the last one leaves, and when
  an administrator frees the receiver.

## Model and firmware files

| Endpoint | Answer |
|---|---|
| `GET /v1/models` | `model_id`, `sha256`, `size`, `rooms`, `notes`, `created_at` of each model, and its details (below) |
| `POST /v1/models/recommendation` | The model for a room, chosen by its size ([below](#choosing-a-model-for-a-room)) |
| `GET /v1/models/{model_id}/file` | The `.wsm` bytes |
| `GET /v1/firmware` | `version`, `sha256`, `size`, `notes`, `created_at` of each `detector_ble` firmware |
| `GET /v1/firmware/{version}/file` | The `.bin` bytes |

The app lists the models only; since 2026-12-05 it no longer installs firmwares, which go through
`tools/provision.py`. The firmware endpoints stay for tools.

They need a Firebase ID token. The app checks the SHA-256 after the download, and the
receiver checks the file again. There is no upload endpoint: an administrator publishes files
with `python -m backend.app.add_artifact`, or the newest training round at once with
`python tools/publish_models.py`, and removes them with `python -m backend.app.remove_artifact`.

**Model details** (since 2026-12-12, added fields; null for a model published without them):

| Field | Meaning |
|---|---|
| `run_id`, `trained_at`, `threshold` | The training run, when it ran, and the package's alarm threshold on p(fall) |
| `code_version` | Git commit of the training code: the models of one training round share it |
| `split` | `capture`: tested on captures it did not see; `room`: on rooms it did not see |
| `distilled`, `captures` | Whether the network is a distilled student; training captures |
| `fall_recall`, `false_alarms_per_hour` | Cross-validation in all its training rooms, at `threshold` |
| `current` | Trained on the newest captures, with the newest training code, in each of its rooms: only these are recommended |
| `training_rooms` | Per room: `room`, `captures`, `fall_captures`, `setups` (captures per board placement), and `fall_recall`, `false_alarms_per_hour` on that room's captures |

### Choosing a model for a room

`POST /v1/models/recommendation` takes a room description, in the format of
[`PUT .../room`](#room-description), and answers with the model to install. Only the size is
used today:

1. The training rooms (`dataset/rooms.json`) are compared with the room by their sides: short
   side with short side, long with long. A room is **similar** when neither side differs by
   more than 25 % (`max_size_difference`, ln 1.25).
2. With a similar room (`basis: "similar_room"`), the current models trained in the most similar
   one are ranked by their cross-validation results on that room's captures: most falls found
   among those with at most 10 false alarms per hour (`max_false_alarms_per_hour`), then fewest
   false alarms.
3. Without one (`basis: "general"`), the same rule ranks, on the results in all rooms, the
   current models trained in the most rooms. `basis: "none"`: no published model has details.

| Field | Meaning |
|---|---|
| `width_m`, `depth_m`, `area_m2` | The described room |
| `basis`, `room` | Why the model was chosen, and the training room whose results decided (null in `general`) |
| `training_rooms` | Every training room from the most similar: `room`, `kind`, `width_m`, `depth_m`, `area_m2`, `size_difference`, `similar` |
| `model` | The recommended model, with the fields of `GET /v1/models` plus `result`: `room`, `fall_recall`, `false_alarms_per_hour` that decided. Null with `basis: "none"` |
| `alternatives` | The other candidates, best first |

A model is **current** when, for each of its rooms, it was trained on the same captures and with
the same training code (`code_version`) as that room's reference model: the one with the most
captures of the room (`training_rooms[].captures`, compared by a fingerprint of the capture
list), and the newest of those. So models of older training rounds are never recommended, even
when they were trained on the same captures; current models were tested on the same captures,
so their results compare. Models of `split: "room"` are never recommended: their
per-room results come from rooms they did not see. A wrong description answers 422, like the
room endpoint.

## What the real backend must implement

1. **Device registry.**
   - Store `device_id`, a hash of the device token (SHA-256, compared in constant time),
     `room_id`, `room_name`, the caregivers linked to the device, `last_seen` and the
     last heartbeat.
2. **Registration for the app.** See
   [Registering a receiver from the app](#registering-a-receiver-from-the-app).
3. **Caregiver FCM tokens.**
   - `POST` and `DELETE /v1/caregivers/me/fcm-tokens`: the app registers and refreshes its
     FCM token, and removes it when the caregiver signs out.
4. **`POST /v1/events`.**
   - Authenticate, then validate the body and check that `device_id` matches the
     token.
   - Upsert by `event_id` and compute `occurred_at`.
   - On the first `detected`, push `possible_fall` to every caregiver of the device.
   - On `assessed`, update the event and push `severity_update`.
   - Answer 2xx quickly. Push failures must not turn into errors for the device, or it
     would retry.
5. **`POST /v1/heartbeat`.** Authenticate, update `last_seen` and the status, and answer
   2xx.
6. **Offline detection.** A periodic job marks a device offline when `last_seen` is
   older than 3 × its heartbeat interval (3 min by default) and notifies its caregivers
   once. This covers a known gap of the app: it cannot yet tell whether the detector is
   running.
7. **Rate limiting.**
   - Cap `possible_fall` pushes per device at 60 per hour. Severity updates and
     `device_offline` do not count; heartbeats never produce a push.
   - A `no_recovery` fall is always pushed, even above the cap.
   - Above the cap, store the events and still answer 2xx, but suppress the other
     pushes.
   - The cap guards against a misbehaving detector, such as a model that is still
     being calibrated. Real falls are not expected to come close to it.
8. **Event log for research.** Keep every payload (`probability`, `model_id`,
   `model_hash`, severity). Ideally, also let the caregiver confirm or reject an alert in
   the app. Those answers become field labels for retraining.
9. **Secrets.** The FCM server credentials and the token-signing material stay on the
   backend. They never go into the firmware, the app or Git.

## Mock backend

`tools/mock_backend.py` implements both endpoints with the Python standard library,
over plain HTTP. It is added together with the firmware uplink.

- Start it with a fixed token.
- Provision the receiver with `http://<pc-ip>:<port>` as its backend URL. This needs
  firmware built with `CONFIG_WISENTRY_ALLOW_HTTP`.
- It prints every event and heartbeat, and computes `occurred_at` as above.
- It can answer with chosen error codes, to exercise the retry rules.

## Future extensions (not in version 1)

- **Model download.** A heartbeat response would carry
  `"desired_model": {"model_id", "sha256", "size", "url"}`. The receiver would download
  the package into its `model` partition, with the same checks as a provisioning
  transfer. The default package would run during the download.
  This would let the backend or the app switch a room's model without a phone near the
  device.
- **Wall-clock time.** Once the receiver syncs time over SNTP, messages could carry
  `occurred_at` directly. `age_ms` would stay as a cross-check.
