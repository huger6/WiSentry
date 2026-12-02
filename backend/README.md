# WiSentry backend

The backend implements the receiver endpoints, caregiver identity, FCM token
registration and notification queue in
[`docs/backend_api.md`](../docs/backend_api.md) using FastAPI and PostgreSQL.
Device events, heartbeat status, caregivers, associations and notification
delivery state are stored in PostgreSQL. FCM delivery and offline detection run
in a separate worker process.

## Run locally

Create a PostgreSQL database, then from the repository root in PowerShell:

```powershell
python -m pip install -r backend\requirements.txt
$env:WISENTRY_DATABASE_URL = "postgresql+psycopg://<user>:<password>@localhost:5432/<database>"
python -m uvicorn backend.app.main:app --reload
```

The API creates the initial tables on startup. `GET /health` checks both the API
process and its database connection. Interactive endpoint documentation is at
`/docs`.

The app's caregiver endpoints are:

- `GET /v1/caregivers/me`: validates the Firebase ID token and synchronizes the
  caregiver profile.
- `GET /v1/caregivers/me/devices`: lists devices linked to that caregiver.
- `POST /v1/caregivers/me/devices`: registers a receiver and returns its token once.
- `PATCH` and `DELETE /v1/caregivers/me/devices/{device_id}`: rename its room, or leave it.
- `GET /v1/models` and `GET /v1/firmware`, and `/{name}/file` in each: files for the app.
- `POST /v1/caregivers/me/fcm-tokens`: registers or refreshes an FCM token.
- `DELETE /v1/caregivers/me/fcm-tokens/{token_id}`: removes one of the
  caregiver's FCM tokens.

All caregiver endpoints require `Authorization: Bearer <firebase_id_token>`.
Device events are placed in a PostgreSQL outbox so they can be acknowledged
quickly and delivered independently.

- **Rate limit.** A rolling limit of 60 `possible_fall` alerts per device per hour.
  A `no_recovery` fall is always sent, even above the limit. Severity updates of a
  delivered alert and `device_offline` messages do not count and are not capped.
  The `recovered` and `unknown` updates of a suppressed alert are suppressed too.
  Heartbeats never reach the phones. Every event is still kept in the event log.
- **Unknown events.** A phone that has not received the alert of an event (for
  example, only the `assessed` stage arrived, or the first send is still failing)
  gets a full `possible_fall` with the current severity instead of a
  `severity_update`.
- **FCM priority.** Messages are sent with high Android priority, except the
  `recovered` and `unknown` severity updates, which show no notification.
- **Retries.** The worker retries failed sends with a delay that doubles up to 60 s
  and gives up after 24 h. It disables tokens Firebase reports as invalid, and keeps
  running after database or unexpected errors.

The backend authenticates receiver requests using `Authorization: Bearer
<device_token>`. Normally the app registers the receiver, and proves with the label code
that the user has it ([how it works](../docs/backend_api.md#registering-a-receiver-from-the-app)).

An administrator can also do it. This command prints the token once and stores only its
SHA-256 hash in `devices.token_hash`:

```powershell
python -m backend.app.register_device --device-id wisentry-a0b1c2d3e4f5 --room-id sala-01 --room-name "Sala de estar"
```

`--heartbeat-interval-s` accepts 60 to 3600 seconds, the range the receiver uses.
Running the command again for the same `device_id` rotates its token. Save the
printed token securely and configure the receiver with it; never store or commit
the raw token.

A receiver registered this way belongs to no one until a caregiver who has signed in is
linked to it:

```powershell
python -m backend.app.link_caregiver --caregiver-uid <firebase_uid> --device-id wisentry-a0b1c2d3e4f5
```

Use `--unlink` to remove that association. A caregiver's Firebase UID can be
obtained from `GET /v1/caregivers/me`.

When a receiver changes hands, or its label code changed and several caregivers share it,
free it. Its caregivers are removed, its token stops working, and the next person to set it
up in the app gets it:

```powershell
python -m backend.app.release_device --device-id wisentry-a0b1c2d3e4f5
```

## Models and firmwares for the app

Choose a folder that only the server can write to, and publish the files. The command checks
each one, and takes its name from its content:

```powershell
$env:WISENTRY_ARTIFACT_DIR = "C:\secure-path\wisentry-files"
python -m backend.app.add_artifact model sala.wsm --notes "Sala, dezembro"
python -m backend.app.add_artifact firmware firmware\detector_ble\build\wisentry_detector_ble.bin
```

The API needs the same `WISENTRY_ARTIFACT_DIR`. The firmware images are not signed, so
publish only images you built.

## Transport security

Local HTTP is for development only. Deploy behind a TLS 1.2+ reverse proxy and
expose the receiver endpoints over HTTPS, as required by the device contract.

## Caregiver authentication

Caregivers create an account or sign in in the mobile app with Firebase
Authentication using email and password. Enable the **Email/Password** provider
in the Firebase Console under Authentication > Sign-in method. Requests from
the app to caregiver endpoints must send the Firebase ID token as
`Authorization: Bearer <id_token>`; this is separate from the receiver token and
the FCM notification token.

The backend verifies ID tokens with the Firebase Admin SDK. Configure the
project ID and Application Default Credentials in the backend environment; do
not add service-account keys to Git:

```powershell
$env:FIREBASE_PROJECT_ID = "wisentry-81b58"
$env:GOOGLE_APPLICATION_CREDENTIALS = "C:\secure-path\firebase-service-account.json"
```

`GET /v1/caregivers/me` is the initial protected endpoint. It returns the
verified Firebase `uid` and email and can be used to check the app/backend
authentication flow.

## Tests

```powershell
python -m pip install -r backend\requirements-dev.txt
python -m pytest tests\test_backend_api.py tests\test_backend_devices.py
```

The API tests use an in-memory SQLite database so they do not require a running
PostgreSQL server. The backend itself only accepts the configured PostgreSQL
connection for normal operation.

## Run the notification worker

Start this in a second terminal with the same database and Firebase environment
variables as the API:

```powershell
python -m backend.app.worker
```

The worker checks for offline receivers every five seconds and processes
pending FCM deliveries from PostgreSQL. Run one worker process for this
development setup. API event and heartbeat requests can be tested without the
worker; notifications remain queued until it is running.
