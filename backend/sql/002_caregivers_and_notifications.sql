-- WiSentry: caregiver and notification schema additions for PostgreSQL / Neon.
-- Source of truth: backend/app/models.py.
-- Prerequisite: 001_initial_schema.sql, or the equivalent existing v1 tables.
-- Run once while the five tables below do not yet exist.
-- Existing devices and device_events are preserved. No credentials or data
-- are inserted. UUIDs, timestamps and other defaults remain SQLAlchemy
-- client-side defaults, matching the API models rather than SQL DEFAULTs.

BEGIN;
SET LOCAL search_path TO public;

CREATE TABLE caregivers (
    uid VARCHAR(128) NOT NULL,
    email VARCHAR(320),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (uid)
);

CREATE TABLE caregiver_devices (
    caregiver_uid VARCHAR(128) NOT NULL,
    device_id VARCHAR(32) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (caregiver_uid, device_id),
    FOREIGN KEY(caregiver_uid) REFERENCES caregivers (uid) ON DELETE CASCADE,
    FOREIGN KEY(device_id) REFERENCES devices (device_id) ON DELETE CASCADE
);

CREATE TABLE caregiver_fcm_tokens (
    token_id VARCHAR(36) NOT NULL,
    caregiver_uid VARCHAR(128) NOT NULL,
    token VARCHAR(4096) NOT NULL,
    active BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (token_id),
    CONSTRAINT uq_caregiver_fcm_tokens_token UNIQUE (token),
    FOREIGN KEY(caregiver_uid) REFERENCES caregivers (uid) ON DELETE CASCADE
);

CREATE INDEX ix_caregiver_fcm_tokens_caregiver_uid ON caregiver_fcm_tokens (caregiver_uid);

CREATE TABLE notification_outbox (
    notification_id VARCHAR(36) NOT NULL,
    notification_key VARCHAR(256) NOT NULL,
    device_id VARCHAR(32) NOT NULL,
    message_type VARCHAR(32) NOT NULL,
    data JSON NOT NULL,
    status VARCHAR(16) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    completed_at TIMESTAMP WITH TIME ZONE,
    PRIMARY KEY (notification_id),
    UNIQUE (notification_key),
    FOREIGN KEY(device_id) REFERENCES devices (device_id) ON DELETE CASCADE
);

CREATE INDEX ix_notification_outbox_created_at ON notification_outbox (created_at);

CREATE INDEX ix_notification_outbox_device_id ON notification_outbox (device_id);

CREATE TABLE notification_deliveries (
    notification_id VARCHAR(36) NOT NULL,
    token_id VARCHAR(36) NOT NULL,
    status VARCHAR(16) NOT NULL,
    attempts INTEGER NOT NULL,
    next_attempt_at TIMESTAMP WITH TIME ZONE NOT NULL,
    claimed_at TIMESTAMP WITH TIME ZONE,
    sent_at TIMESTAMP WITH TIME ZONE,
    last_error VARCHAR(64),
    PRIMARY KEY (notification_id, token_id),
    FOREIGN KEY(notification_id) REFERENCES notification_outbox (notification_id) ON DELETE CASCADE,
    FOREIGN KEY(token_id) REFERENCES caregiver_fcm_tokens (token_id) ON DELETE CASCADE
);

CREATE INDEX ix_notification_deliveries_next_attempt_at ON notification_deliveries (next_attempt_at);

COMMIT;
