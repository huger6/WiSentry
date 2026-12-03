# Receiver setup through the backend API

| Step | Status |
|---|---|
| 1. Register a receiver from the app | Implemented on 2026-12-02 |
| 2. Model and firmware files | Implemented on 2026-12-02 |
| 3. Updates without a phone | Not started: needs signed firmware images first |

Steps 1 and 2 are described in [backend_api.md](backend_api.md#registering-a-receiver-from-the-app).
Nothing has run against a real receiver, PostgreSQL or phone yet.

## What changed from the first version of this plan

**The first version could not protect a receiver.** It gave the new token to anyone who knew
a `device_id`, and counted the first use of that token as proof of physical access. But the
person who asked for the token could use it too, without touching the receiver. The real
receiver would then get 401 and its fall alerts would stop.

The app now also proves that it knows the **label code**. It typed that code to connect over
BLE, or reads it over the cable. The backend keeps a hash of that proof and asks for it
again the next time.

Other differences:

- The limit of 10 claims per hour also counts the refused ones, in a table of their own.
- `python -m backend.app.release_device` frees a receiver whose label was lost or changed.
- The new tables are in `backend/sql/004_device_setup.sql`. Run it after `003`: the API does
  not create tables, and does not start without them.

## Every request of the app

Checked on 2026-12-03: the app's API client (Dart) ran against the real API, on SQLite tables
made from `backend/sql`. Not checked: PostgreSQL, Firebase, a phone, a receiver.

| What the app does | Request |
|---|---|
| Reads the account | `GET /v1/caregivers/me` |
| Lists, registers, renames and leaves a receiver | `GET`, `POST`, `PATCH`, `DELETE /v1/caregivers/me/devices` |
| Reads and saves the room | `GET`, `PUT /v1/caregivers/me/devices/{device_id}/room` |
| Lists and downloads models and firmwares | `GET /v1/models`, `GET /v1/firmware`, and their files |
| Receives notifications | `POST`, `DELETE /v1/caregivers/me/fcm-tokens` |

The app does not read past alerts from the API, and an acknowledged alert stays on that
phone: the API has no endpoint for either.

## Decisions

| Question | Answer |
|---|---|
| A receiver with caregivers is claimed again: do they stay? | Yes. Each one can leave. Decided on 2026-12-02. |
| May a caregiver install a firmware? | Yes, if an administrator published it. Decided on 2026-12-02. |
| Where do the files live? | In the database, because the free server loses its folders on every restart. Decided on 2026-12-03. |

## Step 3: updates without a phone

The heartbeat response may carry what the receiver should run. Older receivers ignore it,
as the contract already says.

```json
{
  "heartbeat_interval_s": 300,
  "desired_model": { "model_id": "sala-01_v3", "sha256": "...", "size": 27000, "url": "/v1/device/models/sala-01_v3" },
  "desired_firmware": { "version": "v1.4.0", "sha256": "...", "size": 1500000, "url": "/v1/device/firmware/v1.4.0" }
}
```

- The two file endpoints take the **device token**.
- **Receiver change:** download to the same partitions, with the same checks as a setup
  upload, and restart when no fall is being assessed. The detector keeps its 256-byte
  response buffer limit in mind: `uplink.c` must read a larger response.
- **Before this step, sign the firmware images.** Setup needs the label code or the cable;
  a remote update would make the backend the only thing protecting every receiver.
- New columns `devices.desired_model` and `devices.desired_firmware`, set by an
  administrator command.
