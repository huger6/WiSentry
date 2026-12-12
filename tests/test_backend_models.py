"""Models published with where they were trained, and the choice of a model by the size of a room."""
import hashlib
import json
import math
import struct

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.app.artifacts import publish, remove_artifact, save_training_rooms
from backend.app.database import Base
from backend.app.main import create_app
from backend.app.model_choice import SIMILAR_SIZE, Size, current_models, load_candidates, size_difference
from backend.app.models import Artifact, ArtifactContent, ModelDetails, ModelRoom, TrainingRoom
from tools import publish_models


def recording_room(width, depth, kind="living_room"):
    return {"kind": kind, "size": [width, depth], "ceiling": 2.5, "walls": None, "openings": None,
            "furniture": None, "fall_area": None,
            "setups": {"main": {"receiver": {"x": 0.1, "y": 0.1, "height": 1.0, "on": "table"},
                                "emitter": {"x": width - 0.1, "y": depth - 0.1, "height": 1.0, "on": "shelf"}}}}


ROOMS = {"schema": 2, "rooms": {"small": recording_room(3, 3, "bedroom"), "room_hugo": recording_room(5, 4.5),
                                "academy_3": recording_room(4.6, 7.5, "classroom")}}


def description(width, depth):
    """A room as the app describes it."""
    return {"schema": 2, "kind": "bedroom", "size": [width, depth], "ceiling": None, "walls": None, "openings": [],
            "furniture": [], "fall_area": None,
            "receiver": {"x": 0.2, "y": 0.2, "height": 1.0, "on": "table"},
            "emitter": {"x": width - 0.2, "y": depth - 0.2, "height": 1.2, "on": "shelf"}}


def catalog(rooms, trained="2026-12-12T02:00:00", split="capture", cv=(0.7, 4.0), threshold=0.8, code="round3"):
    """The catalog block of a package; rooms: name -> (captures, data fingerprint, recall, false alarms/h)."""
    return {
        "version": 1, "trained": trained, "code": code, "split": split, "distilled": False, "seeds": 3,
        "threshold": threshold,
        "captures": sum(item[0] for item in rooms.values()), "fall_captures": 10 * len(rooms),
        "cv": {"fall_events": 90, "fall_detected": 60, "fall_recall": cv[0], "state_hours": 6.0,
               "false_alarms_per_hour": cv[1]},
        "rooms": {name: {"captures": captures, "fall_captures": 10, "setups": {"main": captures}, "data": data,
                         "cv": {"fall_events": 30, "fall_detected": 20, "fall_recall": recall, "state_hours": 2.0,
                                "false_alarms_per_hour": false_alarms}}
                  for name, (captures, data, recall, false_alarms) in rooms.items()},
    }


def package(model_id, rooms=(), metadata=None):
    """A model package with the given METADATA (docs/model_package.md)."""
    def section(kind, body):
        return struct.pack("<HHI", kind, 0, len(body)) + body + bytes(-len(body) % 4)

    metadata = {"run_id": model_id, "arch": "cnn_gru", "rooms": list(rooms), **(metadata or {})}
    sections = [section(1, bytes([len(model_id)]) + model_id.encode()), section(2, json.dumps(metadata).encode()),
                section(3, model_id.encode())]
    size = 32 + sum(map(len, sections)) + 32
    body = struct.pack("<4sHHIHH16x", b"WSMP", 1, 32, size, len(sections), 0) + b"".join(sections)
    return body + hashlib.sha256(body).digest()


def trained(model_id, details):
    """A package whose metadata carries its catalog block, as the exporter writes it."""
    return package(model_id, sorted(details["rooms"]), {"threshold": details["threshold"], "catalog": details})


# Today's data: the general model and the single-room models were trained on the same captures of each room.
GENERAL = catalog({"small": (50, "s2", 0.60, 3.0), "room_hugo": (100, "h2", 0.80, 4.0),
                   "academy_3": (80, "a2", 0.70, 5.0)}, cv=(0.72, 4.5))
HUGO_ONLY = catalog({"room_hugo": (100, "h2", 0.90, 6.0)}, trained="2026-12-12T03:00:00", cv=(0.90, 6.0))
ACADEMY_ONLY = catalog({"academy_3": (80, "a2", 0.75, 12.0)}, trained="2026-12-12T03:30:00", cv=(0.75, 12.0))
# Older data of room_hugo: better numbers, but measured on other captures.
OLD_HUGO = catalog({"room_hugo": (60, "h1", 0.95, 1.0)}, trained="2026-12-01T10:00:00", cv=(0.95, 1.0),
                   code="round1")
# Today's captures of room_hugo, but trained with the code of an older round: retrained since.
RETRAINED_HUGO = catalog({"room_hugo": (100, "h2", 0.97, 2.0)}, trained="2026-12-03T10:00:00", cv=(0.97, 2.0),
                         code="round2")
# Same captures as GENERAL, but each room's results are from a model that never saw it.
ROOM_SPLIT = catalog({"small": (50, "s2", 0.99, 0.5), "room_hugo": (100, "h2", 0.99, 0.5),
                      "academy_3": (80, "a2", 0.99, 0.5)}, split="room", cv=(0.99, 0.5))


class Backend:
    def __init__(self, client, engine):
        self.client, self.engine = client, engine

    def session(self):
        return Session(self.engine)

    def publish(self, model_id, details, **arguments):
        with self.session() as session:
            return publish(session, "model", trained(model_id, details), **arguments).unknown_rooms

    def publish_all(self):
        for model_id, details in [("general", GENERAL), ("hugo_only", HUGO_ONLY), ("academy_only", ACADEMY_ONLY),
                                  ("old_hugo", OLD_HUGO), ("retrained_hugo", RETRAINED_HUGO),
                                  ("room_split", ROOM_SPLIT)]:
            self.publish(model_id, details)

    def recommend(self, body, who="ana"):
        return self.client.post("/v1/models/recommendation", json=body, headers=caregiver(who))


def caregiver(who):
    return {"Authorization": f"Bearer id-token-{who}"}


@pytest.fixture
def backend():
    engine = create_engine("sqlite+pysqlite:///:memory:", connect_args={"check_same_thread": False},
                           poolclass=StaticPool)

    def verify(token):
        if not token.startswith("id-token-"):
            raise HTTPException(status_code=401, detail="Invalid test identity token.")
        return {"uid": token.removeprefix("id-token-")}

    Base.metadata.create_all(engine)
    with Session(engine) as session:
        save_training_rooms(session, ROOMS)
        session.commit()
    with TestClient(create_app(engine=engine, caregiver_token_verifier=verify)) as client:
        yield Backend(client, engine)


# ------------------------------------------------------------------------------------------
# Training rooms and model details
# ------------------------------------------------------------------------------------------

def test_training_rooms_keep_their_size_and_description(backend):
    with backend.session() as session:
        room = session.get(TrainingRoom, "academy_3")
        assert (room.kind, room.width_m, room.depth_m, room.area_m2) == ("classroom", 4.6, 7.5, pytest.approx(34.5))
        assert room.description == ROOMS["rooms"]["academy_3"]

        # A room that left the file stays: published models may have been trained in it.
        save_training_rooms(session, {"schema": 2, "rooms": {"small": recording_room(3.2, 3)}})
        session.commit()
        assert session.get(TrainingRoom, "small").width_m == 3.2
        assert session.get(TrainingRoom, "academy_3") is not None


def test_a_wrong_room_file_is_refused(backend):
    with backend.session() as session, pytest.raises(ValueError, match="size"):
        save_training_rooms(session, {"schema": 2, "rooms": {"bad": {**recording_room(3, 3), "size": [3]}}})


def test_a_published_model_keeps_where_it_was_trained_and_its_results(backend):
    assert backend.publish("general", GENERAL) == []
    with backend.session() as session:
        details = session.get(ModelDetails, ("model", "general"))
        assert (details.run_id, details.arch, details.split, details.threshold) == ("general", "cnn_gru", "capture", 0.8)
        assert details.code_version == "round3"
        assert (details.seeds, details.captures, details.cv_fall_recall) == (3, 230, 0.72)
        assert details.trained_at.replace(tzinfo=None).isoformat() == "2026-12-12T02:00:00"
        assert details.details == GENERAL
        rooms = {item.room: item for item in session.scalars(select(ModelRoom))}
        assert sorted(rooms) == ["academy_3", "room_hugo", "small"]
        hugo = rooms["room_hugo"]
        assert (hugo.captures, hugo.setups, hugo.data_fingerprint) == (100, {"main": 100}, "h2")
        assert (hugo.cv_fall_recall, hugo.cv_false_alarms_per_hour, hugo.cv_fall_events) == (0.80, 4.0, 30)


def test_the_model_list_shows_the_details_and_which_models_are_current(backend):
    backend.publish_all()
    models = {item["model_id"]: item for item in backend.client.get("/v1/models", headers=caregiver("ana")).json()}
    assert sorted(name for name, item in models.items() if item["current"]) == [
        "academy_only", "general", "hugo_only", "room_split"]
    general = models["general"]
    assert (general["threshold"], general["fall_recall"], general["false_alarms_per_hour"]) == (0.8, 0.72, 4.5)
    assert general["rooms"] == ["academy_3", "room_hugo", "small"]
    assert general["training_rooms"][1] == {"room": "room_hugo", "captures": 100, "fall_captures": 10,
                                            "setups": {"main": 100}, "fall_recall": 0.8,
                                            "false_alarms_per_hour": 4.0}


def test_rooms_that_are_not_training_rooms_are_reported_and_left_out(backend):
    details = catalog({"room_hugo": (100, "h2", 0.8, 4.0), "garage": (10, "g1", 0.5, 2.0)})
    assert backend.publish("with_garage", details) == ["garage"]
    with backend.session() as session:
        assert [item.room for item in session.scalars(select(ModelRoom))] == ["room_hugo"]
    model = backend.client.get("/v1/models", headers=caregiver("ana")).json()[0]
    assert model["rooms"] == ["garage", "room_hugo"]


def test_details_given_apart_complete_an_old_package(backend):
    old = package("default_v1", ["sala_hugo"], {"threshold": 0.6})  # Exported before the catalog and the new names.
    with backend.session() as session:
        publish(session, "model", old)
        assert session.get(ModelDetails, ("model", "default_v1")).details == {}
        room = session.scalars(select(ModelRoom)).one()  # Linked to its room, without results.
        assert (room.room, room.captures, room.cv_fall_recall, room.data_fingerprint) == ("room_hugo", None, None, None)

        details = catalog({"sala_hugo": (100, "h2", 0.8, 4.0)}, threshold=0.6)
        published = publish(session, "model", old, details=details)
        assert published.artifact.rooms == ["room_hugo"]
        room = session.scalars(select(ModelRoom)).one()
        assert (room.room, room.cv_fall_recall, room.data_fingerprint) == ("room_hugo", 0.8, "h2")
        assert session.get(ModelDetails, ("model", "default_v1")).threshold == 0.6


def test_broken_values_in_the_details_are_stored_as_unknown(backend):
    details = catalog({"room_hugo": (100, "h2", 0.8, 4.0)})
    details.update(trained="yesterday", seeds="three", threshold=float("nan"), cv="none")
    details["rooms"]["room_hugo"]["cv"] = {"fall_recall": True, "false_alarms_per_hour": "4"}
    backend.publish("odd", details)
    with backend.session() as session:
        model = session.get(ModelDetails, ("model", "odd"))
        assert (model.trained_at, model.seeds, model.threshold, model.cv_fall_recall) == (None, None, None, None)
        room = session.scalars(select(ModelRoom)).one()
        assert (room.cv_fall_recall, room.cv_false_alarms_per_hour) == (None, None)


# ------------------------------------------------------------------------------------------
# Choosing a model
# ------------------------------------------------------------------------------------------

def test_sizes_compare_the_short_and_the_long_sides():
    hugo = Size(5, 4.5, 22.5)
    assert size_difference(hugo, Size(4.5, 5, 22.5)) == 0
    assert size_difference(hugo, Size(5.6, 6.2, 34.7)) <= SIMILAR_SIZE  # 24 % larger
    assert size_difference(hugo, Size(5.7, 6.3, 35.9)) > SIMILAR_SIZE  # 27 % larger
    # Same area, other shape: a corridor is not like a square room.
    assert size_difference(hugo, Size(2.25, 10, 22.5)) == pytest.approx(math.log(2))


def test_only_models_of_the_newest_captures_and_code_of_each_room_are_current(backend):
    backend.publish_all()
    with backend.session() as session:
        current = current_models(load_candidates(session))
    # Older captures, or the same captures with the code of an older training round.
    assert "old_hugo" not in current and "retrained_hugo" not in current
    # A model that saw newer captures of room_hugo makes the others old there.
    backend.publish("hugo_newer", catalog({"room_hugo": (120, "h3", 0.5, 9.0)}, trained="2026-12-13T00:00:00"))
    with backend.session() as session:
        assert sorted(current_models(load_candidates(session))) == ["academy_only", "hugo_newer"]
    # So does a newer training round on the same captures.
    backend.publish("hugo_round4", catalog({"room_hugo": (120, "h3", 0.4, 9.0)}, trained="2026-12-14T00:00:00",
                                           code="round4"))
    with backend.session() as session:
        assert sorted(current_models(load_candidates(session))) == ["academy_only", "hugo_round4"]


def test_the_code_version_also_comes_from_the_package_metadata(backend):
    details = catalog({"room_hugo": (100, "h2", 0.8, 4.0)})
    del details["code"]
    with backend.session() as session:
        publish(session, "model", package("from_git", ["room_hugo"], {"git": {"commit": "abc123"}, "catalog": details}))
        assert session.get(ModelDetails, ("model", "from_git")).code_version == "abc123"


def test_the_closest_room_decides_and_its_best_model_is_recommended(backend):
    backend.publish_all()
    answer = backend.recommend(description(4.8, 4.4))
    assert answer.status_code == 200, answer.text
    body = answer.json()
    assert (body["basis"], body["room"], body["width_m"], body["depth_m"]) == ("similar_room", "room_hugo", 4.8, 4.4)
    assert body["area_m2"] == pytest.approx(21.12)
    assert [room["room"] for room in body["training_rooms"]] == ["room_hugo", "academy_3", "small"]
    assert body["training_rooms"][0]["similar"] and not body["training_rooms"][1]["similar"]
    assert body["max_size_difference"] == pytest.approx(math.log(1.25))
    # In room_hugo the single-room model found more falls than the general one, both under 10 alarms/h.
    # The old models and the room-split one are not compared, even with better numbers.
    assert body["model"]["model_id"] == "hugo_only"
    assert body["model"]["result"] == {"room": "room_hugo", "fall_recall": 0.9, "false_alarms_per_hour": 6.0}
    assert [item["model_id"] for item in body["alternatives"]] == ["general"]
    assert body["alternatives"][0]["result"]["fall_recall"] == 0.8
    assert body["model"]["sha256"] and body["model"]["size"] > 0 and body["model"]["current"]


def test_a_model_with_too_many_false_alarms_loses_to_one_with_fewer(backend):
    backend.publish_all()
    body = backend.recommend(description(7.0, 4.4)).json()
    assert (body["basis"], body["room"]) == ("similar_room", "academy_3")
    # academy_only finds more falls, but at 12 false alarms per hour.
    assert [body["model"]["model_id"]] + [item["model_id"] for item in body["alternatives"]] == [
        "general", "academy_only"]


def test_over_the_limit_the_fewest_false_alarms_win(backend):
    backend.publish("noisy", catalog({"room_hugo": (100, "h2", 0.95, 30.0)}))
    backend.publish("less_noisy", catalog({"room_hugo": (100, "h2", 0.60, 15.0)}))
    body = backend.recommend(description(5, 4.5)).json()
    assert [body["model"]["model_id"]] + [item["model_id"] for item in body["alternatives"]] == [
        "less_noisy", "noisy"]


def test_without_a_similar_room_the_model_trained_in_most_rooms_is_recommended(backend):
    backend.publish_all()
    body = backend.recommend(description(9, 9)).json()
    assert (body["basis"], body["room"]) == ("general", None)
    assert not any(room["similar"] for room in body["training_rooms"])
    assert body["model"]["model_id"] == "general"
    assert body["model"]["result"] == {"room": None, "fall_recall": 0.72, "false_alarms_per_hour": 4.5}
    assert body["alternatives"] == []


def test_without_models_there_is_no_recommendation(backend):
    body = backend.recommend(description(5, 4.5)).json()
    assert (body["basis"], body["model"], body["alternatives"]) == ("none", None, [])
    assert body["training_rooms"][0]["room"] == "room_hugo"


def test_models_without_details_are_never_recommended(backend):
    with backend.session() as session:
        publish(session, "model", package("plain", ["room_hugo"]))
    body = backend.recommend(description(5, 4.5)).json()
    assert (body["basis"], body["model"]) == ("none", None)


def test_the_recommendation_needs_a_caregiver_and_a_room(backend):
    assert backend.client.post("/v1/models/recommendation", json=description(5, 4.5)).status_code == 401
    answer = backend.recommend({**description(5, 4.5), "size": [5]})
    assert answer.status_code == 422 and "size" in answer.json()["detail"]
    assert backend.recommend([1, 2]).status_code == 422
    room = description(5, 4.5)
    del room["receiver"]
    assert backend.recommend(room).status_code == 422


# ------------------------------------------------------------------------------------------
# Removing models
# ------------------------------------------------------------------------------------------

def test_a_removed_model_leaves_nothing_behind(backend):
    backend.publish_all()
    with backend.session() as session:
        assert remove_artifact(session, "model", "hugo_only")
        assert not remove_artifact(session, "model", "hugo_only")
        for table in (Artifact, ArtifactContent, ModelDetails, ModelRoom):
            assert session.scalars(select(table).where(table.name == "hugo_only")).first() is None
    models = [item["model_id"] for item in backend.client.get("/v1/models", headers=caregiver("ana")).json()]
    assert "hugo_only" not in models and "general" in models
    assert backend.recommend(description(5, 4.5)).json()["model"]["model_id"] == "general"


def test_publishing_with_remove_old_keeps_only_the_newest_round(backend):
    backend.publish_all()
    with backend.session() as session:
        publish(session, "model", package("plain", ["room_hugo"]))  # Published without details: kept.
        assert publish_models.remove_old_models(session, "round3") == ["old_hugo", "retrained_hugo"]
        assert sorted(item.name for item in session.scalars(select(Artifact))) == [
            "academy_only", "general", "hugo_only", "plain", "room_split"]


def test_the_newest_training_round_is_the_code_of_the_newest_network(tmp_path):
    def run(name, model, commit, created):
        return tmp_path / name, {"model": model, "git": {"commit": commit}, "created": created,
                                 "dataset_config": {"normalization": "none"}}

    runs = [run("r1", "cnn_gru", "aaa", "2026-12-03T10:00:00"), run("r2", "cnn_gru", "bbb", "2026-12-11T19:00:00"),
            run("r3", "cnn_gru", "bbb", "2026-12-12T02:00:00"), run("r4", "baseline", "ccc", "2026-12-12T03:00:00")]
    assert publish_models.newest_round(runs) == "bbb"  # The newer baseline cannot run on the receiver.
    chosen = publish_models.selected_runs(runs, None, False, "bbb")
    assert [path.name for path, _ in chosen] == ["r2", "r3"]
    assert len(publish_models.selected_runs(runs, None, True, "bbb")) == 4
    assert [path.name for path, _ in publish_models.selected_runs(runs, ["r1"], False, "bbb")] == ["r1"]
    with pytest.raises(SystemExit, match="no run starts with: r9"):
        publish_models.selected_runs(runs, ["r9"], False, "bbb")
