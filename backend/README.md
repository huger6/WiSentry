# WiSentry backend

The first backend milestone implements the receiver endpoints in
[`docs/backend_api.md`](../docs/backend_api.md) using FastAPI and PostgreSQL.
Device events and heartbeat status are stored in PostgreSQL; FCM delivery,
caregiver authentication/registration and offline notifications are not part of
this milestone.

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

The backend authenticates receiver requests using `Authorization: Bearer
<device_token>`. Device registration is not exposed yet because the caregiver
authentication flow has not been chosen. For this milestone, create a device
record locally; the command prints the token once and stores only its SHA-256
hash in `devices.token_hash`:

```powershell
python -m backend.app.register_device --device-id wisentry-a0b1c2d3e4f5 --room-id sala-01 --room-name "Sala de estar"
```

Running the command again for the same `device_id` rotates its token. Save the
printed token securely and configure the receiver with it; never store or commit
the raw token.

Local HTTP is for development only. Deploy behind a TLS 1.2+ reverse proxy and
expose the receiver endpoints over HTTPS, as required by the device contract.

## Tests

```powershell
python -m pip install -r backend\requirements-dev.txt
python -m pytest tests\test_backend_api.py
```

The API tests use an in-memory SQLite database so they do not require a running
PostgreSQL server. The backend itself only accepts the configured PostgreSQL
connection for normal operation.
