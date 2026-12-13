# WiSentry backend

The backend implements the receiver endpoints, caregiver identity, FCM token
registration and notification queue in
[`docs/backend_api.md`](../docs/backend_api.md) using FastAPI and PostgreSQL.
Device events, heartbeat status, caregivers, associations and notification
delivery state are stored in PostgreSQL. FCM delivery and offline detection run
in a separate worker process.

## SQL schema scripts

The SQL scripts reproduce `backend/app/models.py` for PostgreSQL and Neon:

1. [`sql/001_initial_schema.sql`](sql/001_initial_schema.sql): the original
   `devices` and `device_events` tables.
2. [`sql/002_caregivers_and_notifications.sql`](sql/002_caregivers_and_notifications.sql):
   adds `caregivers`, `caregiver_devices`, `caregiver_fcm_tokens`,
   `notification_outbox` and `notification_deliveries`, including their foreign
   keys, unique constraints and indexes. Existing devices/events are preserved.
3. [`sql/003_caregiver_name.sql`](sql/003_caregiver_name.sql): adds
   `caregivers.name`. Existing caregivers are preserved.
4. [`sql/004_device_setup.sql`](sql/004_device_setup.sql): adds `device_labels`,
   `device_claims`, `device_claim_attempts` and `artifacts`, used to register receivers
   and install files from the app. Existing tables are not changed.
5. [`sql/005_device_rooms.sql`](sql/005_device_rooms.sql): adds `device_rooms`, the room
   descriptions made in the app. Existing tables are not changed.
6. [`sql/006_artifact_contents.sql`](sql/006_artifact_contents.sql): adds
   `artifact_contents`, the model and firmware files, and removes the column of `artifacts`
   that named a file in a server folder.
7. [`sql/007_caregiver_phone.sql`](sql/007_caregiver_phone.sql): adds `caregivers.phone`.
8. [`sql/008_heartbeat_every_minute.sql`](sql/008_heartbeat_every_minute.sql): moves the
   receivers registered with the old 300 s heartbeat interval to 60 s. No table changes.
9. [`sql/009_model_catalog.sql`](sql/009_model_catalog.sql): adds `training_rooms` (the rooms
   of `dataset/rooms.json` with their sizes), `model_details` and `model_rooms` (where each
   model was trained and how it did in each room), used to choose a model by the size of a
   room. Existing tables are not changed; models published before it must be published again.

These scripts are the only way to create or change the tables. The API, the worker
and the administrative commands no longer create them: at startup they check the
tables and columns, and stop with the list of what is missing.

Run each complete script once, in this order, before starting the API:

- **Fresh database:** execute all nine, from `001` to `009`.
- **Existing v1 database with only `devices` and `device_events`:** execute `002` to `009`.
- **Database that already has the seven tables** (from the scripts, or created by an
  older API version): execute `003` to `009`.
- **Database that also has the four tables of `004`** (the API of the BLE branch ran on
  it, and created them at startup): execute `003` and `005` to `009`.
- **Database already at `007`:** execute `008` and `009`.
- **Database already at `008`:** execute `009`.

In pgAdmin, select the target database, open its Query Tool, open the SQL file
and execute it with F5. In Neon, select the target database in the SQL Editor,
paste the whole SQL file and click Run. Each script uses one transaction.

The scripts never drop a table, and contain no credentials, test data or
database/role creation, and do not transfer data between databases. They are
the versioned SQL sequence for the current schema; no Alembic migration
environment is installed yet. Coordinate later schema changes with the API
and database owners.

The SQL matches the current ORM models: heartbeat intervals, boolean/status
defaults, UUID generation and created/updated timestamps are supplied by
SQLAlchemy, not SQL DEFAULT clauses or triggers. Use the backend commands and
endpoints to create records, or provide required values explicitly in raw SQL.
Request validation remains in `backend/app/schemas.py`.

After initialization, configure `WISENTRY_DATABASE_URL` and start the API as
described below. The current API can start against the schema created by these
scripts.

## Run locally

Create a PostgreSQL database, then from the repository root in PowerShell:

```powershell
python -m pip install -r backend\requirements.txt
$env:WISENTRY_DATABASE_URL = "postgresql+psycopg://<user>:<password>@localhost:5432/<database>"
python -m uvicorn backend.app.main:app --reload
```

The API checks the tables on startup but does not create them: run the SQL scripts
first. `GET /health` checks both the API process and its database connection. Interactive endpoint documentation is at
`/docs`.

The app's caregiver endpoints are:

- `GET /v1/caregivers/me`: validates the Firebase ID token and synchronizes the
  caregiver profile (email and name). The name comes from the Firebase profile; a token
  without a name never erases the stored one.
- `PATCH /v1/caregivers/me`: sets or clears the caregiver's own `phone`.
- `GET /v1/caregivers/me/devices`: lists devices linked to that caregiver, each with its
  `other_caregivers` (name and phone, never the email).
- `POST /v1/caregivers/me/devices`: registers a receiver and returns its token once.
- `PATCH` and `DELETE /v1/caregivers/me/devices/{device_id}`: rename its room, or leave it.
- `GET` and `PUT /v1/caregivers/me/devices/{device_id}/room`: the room description.
- `GET /v1/models` and `GET /v1/firmware`, and `/{name}/file` in each: files for the app.
- `POST /v1/models/recommendation`: the model for a room, chosen by its size.
- `GET /v1/caregivers/me/alerts`: the caregiver's latest falls, for the app's history.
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
- **Account changes.** Before sending, the worker checks that the phone's current
  account is still linked to the device. If not, the delivery fails with `not_linked`.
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

The files are kept in the database, so they survive a restart of the server. Publish them from
any PC with the database address. The command checks each file, and takes its name from its
content:

```powershell
$env:WISENTRY_DATABASE_URL = "postgresql+psycopg://<user>:<password>@<host>/<database>?sslmode=require"
python tools\publish_models.py --remove-old       # the newest training round, with its details; removes older rounds
python -m backend.app.add_artifact model sala.wsm --notes "Sala, dezembro"
python -m backend.app.add_artifact rooms          # only the training rooms of dataset\rooms.json
python -m backend.app.add_artifact firmware firmware\detector_ble\build\wisentry_detector_ble.bin
python -m backend.app.remove_artifact model <model_id> [...]   # take models off the app
```

The firmware images are not signed, so publish only images you built.

**Choosing a model by the size of the room.** The app sends the room it measured to
`POST /v1/models/recommendation` and shows the answer in the setup's model step. The rule is in
[`backend_api.md`](../docs/backend_api.md#choosing-a-model-for-a-room) and in
`backend/app/model_choice.py`. It reads three tables:

| Table | What it holds | Written by |
|---|---|---|
| `training_rooms` | Each room of `dataset/rooms.json`: kind, `width_m`, `depth_m`, `area_m2`, ceiling, and the whole description with its setups | Every model publication (from the repository's `rooms.json`), or `add_artifact rooms` |
| `model_details` | One row per model: run, training date, training code (`code_version`), threshold, split, captures, cross-validation in all rooms, and the package's `catalog` block | The model's publication |
| `model_rooms` | One row per model and training room: captures, captures per setup, a fingerprint of the capture list, and the cross-validation results on that room's captures | The model's publication |

- `tools/publish_models.py` publishes the newest training round: the runs trained with the same
  code (git commit) as the newest `cnn_gru` run. It exports those without a package at their
  trained threshold (writing `models/runs/<run>/model.wsm`) and computes the details from each
  run's model card and training report, also for packages exported before the details existed.
  `--remove-old` then removes the models of older rounds; `--runs` and `--all` choose other runs.
  Running it again only refreshes the details. Baseline runs are skipped: the receiver runs only
  `cnn_gru` packages.
- Only **current** models are recommended: trained on the newest captures and with the newest
  training code of each of their rooms. A model of an older round is never chosen, even if it
  is still published.
- `add_artifact model` reads the details from the package's metadata. A package exported
  before 2026-12-12 has none: it is listed but never recommended.
- A model room that is not in `training_rooms` is reported and left out of the choice.
- The query below lists every model's results, room by room. The choice compares only the
  current ones (`"current": true` in `GET /v1/models`):

```sql
SELECT r.room, r.width_m, r.depth_m, m.name, d.threshold, m.captures,
       m.cv_fall_recall, m.cv_false_alarms_per_hour
FROM model_rooms m
JOIN model_details d ON d.kind = m.kind AND d.name = m.name
JOIN training_rooms r ON r.room = m.room
ORDER BY r.room, m.cv_fall_recall DESC NULLS LAST;
```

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
verified Firebase `uid`, email and name and can be used to check the app/backend
authentication flow.

## Tests

```powershell
python -m pip install -r backend\requirements-dev.txt
python -m pytest tests\test_backend_api.py tests\test_backend_devices.py tests\test_backend_models.py tests\test_backend_schema.py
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
