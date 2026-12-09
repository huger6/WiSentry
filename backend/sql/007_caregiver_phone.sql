-- WiSentry: optional phone number of each caregiver.
-- Source of truth: backend/app/models.py.
-- Prerequisite: 006_artifact_contents.sql.
-- Safe to run again. Only the caregivers of the same receivers see it, so that they can call
-- each other from an alert.

BEGIN;
SET LOCAL search_path TO public;

ALTER TABLE caregivers ADD COLUMN IF NOT EXISTS phone VARCHAR(32);

COMMIT;
