-- WiSentry: caregiver name for PostgreSQL / Neon.
-- Source of truth: backend/app/models.py.
-- Prerequisite: 002_caregivers_and_notifications.sql, or the equivalent tables.
-- Safe to run again. Existing caregivers are preserved, with an empty name until
-- the API receives one from Firebase.

BEGIN;
SET LOCAL search_path TO public;

ALTER TABLE caregivers ADD COLUMN IF NOT EXISTS name VARCHAR(128);

COMMIT;
