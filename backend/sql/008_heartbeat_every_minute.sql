-- WiSentry: receivers send a heartbeat every 60 s instead of every 300 s.
-- Source of truth: backend/app/models.py (DEFAULT_HEARTBEAT_INTERVAL_S).
-- Prerequisite: 007_caregiver_phone.sql.
-- Safe to run again. New receivers already get 60 s from the model default; this moves the
-- receivers registered with the old default. A receiver adopts the new interval from the
-- response to its next heartbeat, and is then reported offline after 3 min instead of 15.

BEGIN;
SET LOCAL search_path TO public;

UPDATE devices SET heartbeat_interval_s = 60 WHERE heartbeat_interval_s = 300;

COMMIT;
