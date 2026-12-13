-- WiSentry: model and firmware files kept in the database.
-- Source of truth: backend/app/models.py.
-- Prerequisite: 004_device_setup.sql.
-- Run once while the table below does not yet exist. The old column only held the name of a
-- file in a server folder. Files published before this script must be published again.

BEGIN;
SET LOCAL search_path TO public;

CREATE TABLE artifact_contents (
    kind VARCHAR(16) NOT NULL,
    name VARCHAR(64) NOT NULL,
    content BYTEA NOT NULL,
    PRIMARY KEY (kind, name),
    FOREIGN KEY(kind, name) REFERENCES artifacts (kind, name) ON DELETE CASCADE
);

ALTER TABLE artifacts DROP COLUMN path;

COMMIT;
