# Plan: receiver setup through the backend API

**Status: proposal, nothing is implemented.** The receiver and the app work today without
any of it. Each step below removes one manual task.

## What is missing

| Today | Manual task it causes |
|---|---|
| No endpoint registers a receiver | An administrator runs `register_device` and sends the token to the user |
| No endpoint links a receiver to a caregiver | An administrator runs `link_caregiver` |
| The API does not store models or firmwares | The user copies `.wsm` and `.bin` files to the phone |
| The API never asks a receiver to update | Someone must be next to the receiver |

Everything here is additive. `POST /v1/events`, `POST /v1/heartbeat` and the existing
caregiver endpoints keep their current behaviour.

## Step 1: register a receiver from the app

**The problem to solve.** A `device_id` is not secret: it is in the Bluetooth name and in
every alert. Knowing it must not be enough to take over someone's receiver.

**The idea.** The token is useless until the receiver itself uses it. Writing it into the
receiver needs the label code or the cable, so a token that comes back from the receiver
proves physical access.

```
App      -> API       POST /v1/caregivers/me/devices {device_id, room_id, room_name}
API      -> App       201 {device_token}          (pending; the old token still works)
App      -> Receiver  SET_CONFIG backend_url + device_token, COMMIT_CONFIG (BLE or USB)
Receiver -> API       POST /v1/heartbeat with the new token, state "provisioning"
API                   activates the token and links the caregiver
App      -> API       GET /v1/caregivers/me/devices -> the receiver is there
```

The firmware and the app need no protocol change: `COMMIT_CONFIG` already sends that
heartbeat.

### Endpoints

| Endpoint | Behaviour |
|---|---|
| `POST /v1/caregivers/me/devices` | Creates a pending claim and returns its token **once**. 201. A new claim by the same caregiver for the same receiver replaces the previous one. |
| `DELETE /v1/caregivers/me/devices/{device_id}` | Removes only this caregiver's link. 204, or 404 when there is none. |
| `PATCH /v1/caregivers/me/devices/{device_id}` | Changes `room_name`. Optional. |

Request of the first one:

```json
{ "device_id": "wisentry-a0b1c2d3e4f5", "room_id": "sala-01", "room_name": "Sala" }
```

Response:

```json
{ "device_id": "wisentry-a0b1c2d3e4f5", "device_token": "<43 characters>", "expires_at": "2026-12-02T18:00:00Z" }
```

### Database

New table `device_claims`:

| Column | Type | Notes |
|---|---|---|
| `claim_id` | string, primary key | UUID |
| `device_id` | string(32), indexed | Not a foreign key: the receiver may not exist yet |
| `caregiver_uid` | foreign key to `caregivers` | Who asked |
| `token_hash` | string(64), unique | SHA-256 of the token, as in `devices` |
| `room_id`, `room_name` | string(128) | Copied to `devices` on activation |
| `created_at`, `expires_at` | datetime | Valid for 30 minutes |

`UNIQUE (device_id, caregiver_uid)`.

### Changes to existing code

1. **`authenticate_device`** (used by events and heartbeats). When the presented hash is not
   the device's, look for a claim with that `device_id`, that hash and
   `expires_at > now`. If there is one, activate it in the same transaction:
   - create or update the `devices` row: `token_hash`, `room_id`, `room_name`;
   - insert the `caregiver_devices` link, if it is new;
   - delete the claim.

   Keep the constant-time comparison and the same 401 for every failure.
2. **Ownership rule, to be decided by the team.** When the receiver already had caregivers,
   activation should either keep them (several caregivers, as the table allows today) or
   remove them (the receiver changed hands). Suggested: keep them, and let each one unlink.
3. **`worker.py`** deletes expired claims.
4. **Rate limit.** At most 10 claims per caregiver per hour. Answer 429.

### Tests

- A claim returns a token, and the old token still works.
- The first heartbeat with the new token activates it; from then on the old token gets 401.
- An expired claim, a claim for another `device_id` and a reused token get 401.
- Two caregivers with pending claims: only the one whose token the receiver uses is linked.
- A claim alone never shows the receiver in `GET /v1/caregivers/me/devices`.
- Unlinking one caregiver keeps the others.

### App change after this step (small)

`BackendApi.claimDevice(...)`. The setup screen calls it and fills in the token by itself;
the two API fields become hidden details.

## Step 2: model and firmware files

| Endpoint | Behaviour |
|---|---|
| `GET /v1/models` | Models the caregiver may install: `model_id`, `sha256`, `size`, `rooms`, `created_at` |
| `GET /v1/models/{model_id}/file` | The `.wsm` bytes |
| `GET /v1/firmware` | Versions for `wisentry_detector_ble`: `version`, `sha256`, `size`, `notes` |
| `GET /v1/firmware/{version}/file` | The `.bin` bytes |

- Firebase ID token required, as in the other caregiver endpoints.
- Files are added by an administrator command, `python -m backend.app.add_artifact`. There
  is no upload endpoint: whoever could publish a firmware could control every receiver.
- The command checks the file as `tools/provision.py` does (`check_model`,
  `check_firmware`).
- New table `artifacts`: `kind`, `name`, `sha256`, `size`, `path`, `notes`, `created_at`.
  The files stay on disk or in object storage, not in PostgreSQL.
- **App change:** choose from a list instead of a file on the phone, and check the SHA-256
  after the download.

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

## Order and effort

| Step | Depends on | Size | Gain |
|---|---|---|---|
| 1. Register from the app | — | Medium: 2 endpoints, 1 table, 1 change in authentication | No administrator needed to add a receiver |
| 2. Files | — | Small | No copying files to the phone |
| 3. Remote updates | 2, signed images, firmware work | Large | Receivers update alone |

Suggested order: 1, 2, 3.

## Questions for the team

1. When a receiver that already has caregivers is claimed again, do the old ones stay?
2. May a caregiver install a firmware, or only an administrator?
3. Where do the files live: the server's disk or object storage?
