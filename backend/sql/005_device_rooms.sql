-- WiSentry: room descriptions made in the app.
-- Source of truth: backend/app/models.py.
-- Prerequisite: 004_device_setup.sql.
-- Run once while the table below does not yet exist. Existing tables are not changed.

BEGIN;
SET LOCAL search_path TO public;

CREATE TABLE device_rooms (
    device_id VARCHAR(32) NOT NULL,
    description JSON NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (device_id),
    FOREIGN KEY(device_id) REFERENCES devices (device_id) ON DELETE CASCADE
);

COMMIT;
