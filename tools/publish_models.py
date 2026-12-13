"""Publish the newest trained networks for the app, with where they were trained and how they did.

    python tools/publish_models.py [--runs RUN ... | --all] [--remove-old] [--replace] [--export-only]

By default it publishes the newest training round: the runs trained with the same code (git
commit) as the newest cnn_gru run. Older rounds are left out; --remove-old also removes their
models from the database, and --all publishes every run. For each chosen run that the receiver
can run (cnn_gru, no trailing_rms):

1. Its package is ``models/runs/<run>/model.wsm``. A run without one is exported at its trained
   threshold, as ``python -m ml_pipeline.training.export build <run>`` does. The firmware's
   built-in model is copied there for the run it came from, so the database gets the same bytes
   the receivers already run.
2. Its details (rooms, setups, captures, and the cross-validation results in each room at the
   package's threshold) come from the run's model card and training report
   (``catalog_details``), also for packages exported before the details existed.
3. The training rooms of dataset/rooms.json are published first, then each model, under its run
   ID. Publishing the same package again only refreshes its details; a different package with
   the same ID needs --replace.

Baseline runs are skipped: the receiver only runs cnn_gru packages. The API never recommends a
model of an older round anyway (backend/app/model_choice.py). Needs WISENTRY_DATABASE_URL unless
--export-only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml_pipeline.shared.rooms import ROOMS_FILE  # noqa: E402
from ml_pipeline.training.config import RUNS_DIR  # noqa: E402
from ml_pipeline.training.export import build_package, catalog_details, run_dataset  # noqa: E402
from ml_pipeline.training.package import ModelPackage  # noqa: E402
from ml_pipeline.training.registry import SavedRun, load_run  # noqa: E402

DEFAULT_MODEL = ROOT / "firmware" / "components" / "detector_app" / "model" / "default_model.wsm"


def not_exportable(card: dict) -> str | None:
    """Why the receiver cannot run this run's model, or None."""
    if card.get("model") != "cnn_gru":
        return f"{card.get('model')} (the receiver runs only cnn_gru)"
    if (card.get("dataset_config") or {}).get("normalization", "none") != "none":
        return "trailing_rms normalization (not on the receiver)"
    return None


def package_of(run: SavedRun, datasets: dict, log) -> tuple[bytes, str]:
    """The run's package and where it came from: existing, firmware default, or exported now."""
    target = run.path / "model.wsm"
    if target.is_file():
        return target.read_bytes(), "existing"
    default = DEFAULT_MODEL.read_bytes()
    if ModelPackage.from_bytes(default).model_id == run.card["run_id"]:
        target.write_bytes(default)
        return default, "firmware default"
    key = tuple(run.card["subcarriers"])
    if key not in datasets:
        datasets[key] = run_dataset(run, log)
    data = build_package(run, datasets[key], log=log).to_bytes()
    target.write_bytes(data)
    return data, "exported"


def package_threshold(data: bytes) -> float:
    package = ModelPackage.from_bytes(data)
    threshold = package.metadata.get("threshold")
    # The metadata keeps the exact value; POSTPROCESS a 32-bit copy.
    return float(threshold) if isinstance(threshold, (int, float)) else package.postprocess.threshold_probability


def notes_of(details: dict) -> str:
    """Short Portuguese text shown in the app."""
    parts = []
    if details.get("trained"):
        parts.append(f"Treinado a {str(details['trained'])[:10]}")
    if details.get("distilled"):
        parts.append("destilado")
    if details.get("split") == "room":
        parts.append("avaliado em salas que não viu")
    parts.append(f"limiar {details['threshold']:g}".replace(".", ","))
    return " · ".join(parts)


def training_round(card: dict) -> str | None:
    """Git commit of the training code. The runs of one training round share it."""
    return (card.get("git") or {}).get("commit")


def read_runs() -> list[tuple[Path, dict]]:
    """Every run of models/runs with its model card, oldest first."""
    return [(path, json.loads((path / "model_card.json").read_text(encoding="utf-8")))
            for path in sorted(RUNS_DIR.iterdir()) if (path / "model_card.json").is_file()]


def newest_round(runs: list[tuple[Path, dict]]) -> str | None:
    """The training round of the newest run the receiver can run."""
    usable = [(card.get("created") or "", path.name, card) for path, card in runs if not not_exportable(card)]
    return training_round(max(usable, key=lambda item: item[:2])[2]) if usable else None


def selected_runs(runs: list[tuple[Path, dict]], names: list[str] | None, everything: bool,
                  round_: str | None) -> list[tuple[Path, dict]]:
    if names:
        missing = [name for name in names if not any(path.name.startswith(name) for path, _ in runs)]
        if missing:
            raise SystemExit(f"no run starts with: {', '.join(missing)}")
        return [(path, card) for path, card in runs if any(path.name.startswith(name) for name in names)]
    if everything:
        return runs
    return [(path, card) for path, card in runs if training_round(card) == round_]


def remove_old_models(session, round_: str) -> list[str]:
    """Remove the published models of other training rounds. Models without details stay."""
    from sqlalchemy import select

    from backend.app.artifacts import remove_artifact
    from backend.app.models import ModelDetails

    old = [item.name for item in session.scalars(select(ModelDetails).where(ModelDetails.kind == "model"))
           if (item.details or {}).get("rooms") and item.code_version != round_]
    for name in old:
        remove_artifact(session, "model", name)
    return sorted(old)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export and publish the newest cnn_gru runs for the app.")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--runs", nargs="+", metavar="RUN",
                        help="Run IDs, or their beginning (default: the newest training round)")
    choice.add_argument("--all", action="store_true", help="Every run, old training rounds included")
    parser.add_argument("--remove-old", action="store_true",
                        help="Remove from the database the models of older training rounds (default choice only)")
    parser.add_argument("--replace", action="store_true",
                        help="Replace a published package that has the same ID and other content")
    parser.add_argument("--export-only", action="store_true",
                        help="Write the missing packages and show their details, without publishing")
    args = parser.parse_args(argv)
    if args.remove_old and (args.runs or args.all or args.export_only):
        parser.error("--remove-old works only with the default choice, the newest training round")

    runs = read_runs()
    round_ = newest_round(runs)
    chosen = selected_runs(runs, args.runs, args.all, round_)
    if not (args.runs or args.all):
        print(f"Newest training round: code {round_}, {len(chosen)} runs")

    session = None
    if not args.export_only:
        from sqlalchemy.orm import Session

        from backend.app.artifacts import save_training_rooms
        from backend.app.database import check_schema, create_database_engine

        engine = create_database_engine()
        check_schema(engine)
        session = Session(engine)
        rooms = save_training_rooms(session, json.loads(ROOMS_FILE.read_text(encoding="utf-8-sig")))
        session.commit()
        print(f"Training rooms: {', '.join(room.room for room in rooms)}")

    datasets: dict = {}
    failures = 0
    published = 0
    for path, card in chosen:
        reason = not_exportable(card)
        if reason:
            print(f"{path.name}: skipped, {reason}")
            continue
        try:
            run = load_run(path)
            data, source = package_of(run, datasets, lambda line: print(f"    {line}"))
            details = catalog_details(run, package_threshold(data))
            line = (f"{path.name}: {source}, threshold {details['threshold']:g}, "
                    f"rooms {', '.join(sorted(details['rooms']))}")
            if session is not None:
                from backend.app.artifacts import publish

                result = publish(session, "model", data, notes_of(details), args.replace, details)
                published += 1
                line += f", published ({result.artifact.size} bytes)"
                if result.unknown_rooms:
                    line += f"; not training rooms: {', '.join(result.unknown_rooms)}"
            print(line)
        except Exception as error:  # One bad run must not stop the others.
            failures += 1
            if session is not None:
                session.rollback()
            print(f"{path.name}: FAILED, {error}")

    if session is not None and args.remove_old:
        if failures:
            print("\nNot removing older models: some runs failed to publish.")
        else:
            removed = remove_old_models(session, round_)
            print(f"\nRemoved {len(removed)} models of older training rounds")
            for name in removed:
                print(f"  {name}")

    if session is not None:
        from backend.app.model_choice import current_models, load_candidates

        current = sorted(current_models(load_candidates(session)))
        print(f"\nPublished {published} models. Current (used in recommendations): {len(current)}")
        for name in current:
            print(f"  {name}")
        session.close()
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
