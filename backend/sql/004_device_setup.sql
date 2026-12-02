-- WiSentry: receiver registration from the app, and model and firmware files.
-- Source of truth: backend/app/models.py.
-- Prerequisite: 003_caregiver_name.sql (branch feat/database-schema).
-- Run once while the four tables below do not yet exist. Existing tables are not changed.

BEGIN;
SET LOCAL search_path TO public;

CREATE TABLE device_labels (
    device_id VARCHAR(32) NOT NULL,
    proof_hash VARCHAR(64),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (device_id),
    FOREIGN KEY(device_id) REFERENCES devices (device_id) ON DELETE CASCADE
);

CREATE TABLE device_claims (
    claim_id VARCHAR(36) NOT NULL,
    device_id VARCHAR(32) NOT NULL,
    caregiver_uid VARCHAR(128) NOT NULL,
    token_hash VARCHAR(64) NOT NULL,
    proof_hash VARCHAR(64) NOT NULL,
    room_id VARCHAR(128) NOT NULL,
    room_name VARCHAR(128) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (claim_id),
    CONSTRAINT uq_device_claims_device_caregiver UNIQUE (device_id, caregiver_uid),
    FOREIGN KEY(caregiver_uid) REFERENCES caregivers (uid) ON DELETE CASCADE,
    UNIQUE (token_hash)
);

CREATE INDEX ix_device_claims_device_id ON device_claims (device_id);

CREATE INDEX ix_device_claims_caregiver_uid ON device_claims (caregiver_uid);

CREATE INDEX ix_device_claims_expires_at ON device_claims (expires_at);

CREATE TABLE device_claim_attempts (
    attempt_id VARCHAR(36) NOT NULL,
    caregiver_uid VARCHAR(128) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (attempt_id),
    FOREIGN KEY(caregiver_uid) REFERENCES caregivers (uid) ON DELETE CASCADE
);

CREATE INDEX ix_device_claim_attempts_caregiver_uid ON device_claim_attempts (caregiver_uid);

CREATE INDEX ix_device_claim_attempts_created_at ON device_claim_attempts (created_at);

CREATE TABLE artifacts (
    kind VARCHAR(16) NOT NULL,
    name VARCHAR(64) NOT NULL,
    sha256 VARCHAR(64) NOT NULL,
    size INTEGER NOT NULL,
    path VARCHAR(128) NOT NULL,
    rooms JSON NOT NULL,
    notes VARCHAR(512) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (kind, name)
);

COMMIT;
