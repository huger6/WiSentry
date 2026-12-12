-- WiSentry: training rooms and model details, to choose a model by the size of a room.
-- Source of truth: backend/app/models.py.
-- Prerequisite: 008_heartbeat_every_minute.sql.
-- Run once while the three tables below do not yet exist. Existing tables are not changed.
-- Models published before this script have no details: publish them again
-- (python tools/publish_models.py, or python -m backend.app.add_artifact model <file> --replace).

BEGIN;
SET LOCAL search_path TO public;

CREATE TABLE training_rooms (
    room VARCHAR(64) NOT NULL,
    kind VARCHAR(32),
    width_m FLOAT NOT NULL,
    depth_m FLOAT NOT NULL,
    area_m2 FLOAT NOT NULL,
    ceiling_m FLOAT,
    description JSON NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (room)
);

CREATE TABLE model_details (
    kind VARCHAR(16) NOT NULL,
    name VARCHAR(64) NOT NULL,
    run_id VARCHAR(64),
    arch VARCHAR(32),
    split VARCHAR(16),
    trained_at TIMESTAMP WITH TIME ZONE,
    code_version VARCHAR(40),
    threshold FLOAT,
    distilled BOOLEAN,
    seeds INTEGER,
    captures INTEGER,
    fall_captures INTEGER,
    cv_fall_recall FLOAT,
    cv_false_alarms_per_hour FLOAT,
    details JSON NOT NULL,
    PRIMARY KEY (kind, name),
    FOREIGN KEY(kind, name) REFERENCES artifacts (kind, name) ON DELETE CASCADE
);

CREATE TABLE model_rooms (
    kind VARCHAR(16) NOT NULL,
    name VARCHAR(64) NOT NULL,
    room VARCHAR(64) NOT NULL,
    captures INTEGER,
    fall_captures INTEGER,
    setups JSON NOT NULL,
    data_fingerprint VARCHAR(64),
    cv_fall_events INTEGER,
    cv_fall_recall FLOAT,
    cv_state_hours FLOAT,
    cv_false_alarms_per_hour FLOAT,
    PRIMARY KEY (kind, name, room),
    FOREIGN KEY(kind, name) REFERENCES model_details (kind, name) ON DELETE CASCADE,
    FOREIGN KEY(room) REFERENCES training_rooms (room)
);

CREATE INDEX ix_model_rooms_room ON model_rooms (room);

COMMIT;
