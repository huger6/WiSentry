-- WiSentry: initial PostgreSQL / Neon schema.
-- Source of truth: backend/app/models.py.
-- Run once in an existing database where these tables do not exist.
-- This script contains schema only; device registration is handled by
-- backend.app.register_device. No credentials or test records are included.
-- heartbeat_interval_s (300) and offline_notified (false) are defaults
-- supplied by SQLAlchemy, not database DEFAULT clauses, matching the models.

BEGIN;
SET LOCAL search_path TO public;

CREATE TABLE devices (
    device_id VARCHAR(32) NOT NULL,
    token_hash VARCHAR(64) NOT NULL,
    room_id VARCHAR(128) NOT NULL,
    room_name VARCHAR(128) NOT NULL,
    heartbeat_interval_s INTEGER NOT NULL,
    last_seen TIMESTAMP WITH TIME ZONE,
    last_heartbeat JSON,
    offline_notified BOOLEAN NOT NULL,
    PRIMARY KEY (device_id),
    UNIQUE (token_hash)
);

CREATE TABLE device_events (
    event_id VARCHAR(128) NOT NULL,
    stage VARCHAR(16) NOT NULL,
    device_id VARCHAR(32) NOT NULL,
    occurred_at TIMESTAMP WITH TIME ZONE NOT NULL,
    received_at TIMESTAMP WITH TIME ZONE NOT NULL,
    payload JSON NOT NULL,
    PRIMARY KEY (event_id, stage),
    FOREIGN KEY(device_id) REFERENCES devices (device_id)
);

CREATE INDEX ix_device_events_device_id ON device_events (device_id);

COMMIT;
