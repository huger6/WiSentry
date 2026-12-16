import numpy as np
import pytest

from ml_pipeline.training.config import PostprocessConfig
from ml_pipeline.training.dataset import WindowIndex, build_windows
from ml_pipeline.training.evaluate import (average_precision, capture_alarms, choose_threshold, evaluate,
                                           false_alarm_captures, hard_negative_captures, match_capture,
                                           operating_points,
                                           operating_points_by_room, pool, pool_by_room, pool_operating_points,
                                           seed_spread, summarize_reports, write_report)


def test_seed_spread_averages_the_disagreement_within_each_fold():
    def record(fold, recall, fa, ap):
        return {"fold": fold, "result": {"fall_recall": recall, "false_alarms_per_hour": fa, "window_ap": ap}}

    records = [record("f1", 0.4, 10.0, 0.5), record("f1", 0.6, 30.0, 0.7),     # std 0.1, 10, 0.1
               record("f2", 0.8, 5.0, 0.6), record("f2", 0.8, 5.0, None),      # std 0, 0; AP from one seed only
               record("f3", 0.1, 99.0, 0.1)]                                     # One seed: left out.
    spread = seed_spread(records)
    assert spread["folds"] == 2
    assert spread["fall_recall"] == pytest.approx(0.05) and spread["false_alarms_per_hour"] == pytest.approx(5.0)
    assert spread["window_ap"] == pytest.approx(0.1)
    assert seed_spread(records[-1:]) is None


def _windows(times_s, segments=None):
    n = len(times_s)
    return WindowIndex(np.zeros(n, np.int32), np.asarray(segments or [0] * n, np.int32), np.arange(n, dtype=np.int64),
                       np.zeros(n, np.int8), np.zeros(n, bool), np.asarray(times_s, float) * 1e6, 11, 400, 24, 4)


def test_average_precision_known_values():
    assert average_precision(np.array([1, 0, 1, 0]), np.array([0.9, 0.8, 0.7, 0.1])) == pytest.approx((1 + 2 / 3) / 2)
    assert average_precision(np.array([0, 0]), np.array([0.1, 0.2])) is None


def test_votes_and_refractory():
    cfg = PostprocessConfig(votes_needed=2, votes_window=3, refractory_s=10.0)
    times = np.arange(0, 30, 0.25)
    probs = np.zeros(times.size)
    probs[[4, 6]] = 0.9          # 2 of 3 hops -> alarm at t = 1.5 s.
    probs[[8, 9]] = 0.9          # Inside the refractory period: no second alarm.
    probs[[60, 61]] = 0.9        # 15 s: new alarm.
    probs[[100]] = 0.9           # Single hop: no alarm.
    alarms = capture_alarms(_windows(times), probs, 0.5, cfg)[0] / 1e6
    assert alarms.tolist() == [1.5, 15.25]


def test_votes_do_not_span_segment_gaps():
    cfg = PostprocessConfig(votes_needed=2, votes_window=3)
    times = [0.0, 0.25, 100.0, 100.25]
    alarms = capture_alarms(_windows(times, [0, 0, 1, 1]), np.array([0, 0.9, 0.9, 0]), 0.5, cfg)
    assert alarms[0].size == 0


def test_match_capture_and_metrics(small_dataset):
    cfg = PostprocessConfig()
    capture = small_dataset.captures[0]
    event_us = capture.events[0].time_us
    matches, false = match_capture(np.array([event_us + 2e6, event_us + 30e6]), capture, 4.0, cfg)
    assert matches[0][1] == pytest.approx(2.0) and false.size == 1

    # An alarm during the descent, up to match_before_s before the impact peak, is a detection.
    matches, false = match_capture(np.array([event_us - 1.2e6]), capture, 4.0, cfg)
    assert matches[0][1] == pytest.approx(-1.2) and false.size == 0
    matches, false = match_capture(np.array([event_us - 2.0e6]), capture, 4.0, cfg)
    assert matches[0][1] is None and false.size == 1


def test_evaluate_with_oracle_scores_detects_every_fall(small_dataset):
    windows = build_windows(small_dataset)
    probs = (windows.label == 1).astype(float)
    cfg = PostprocessConfig()
    threshold = choose_threshold(small_dataset, windows, probs, cfg, 4.0)
    result = evaluate(small_dataset, windows, probs, threshold, cfg, 4.0, stillness=None)
    assert result["fall_recall"] == 1.0 and result["fall_events"] == 6
    assert result["false_alarms_total"] == 0 and result["false_alarms_per_hour"] == 0
    assert result["window_ap"] == pytest.approx(1.0)
    assert result["false_alarms_per_event"] == {"sit_abrupt": 0.0}
    assert result["events_by_label"] == {"sit_abrupt": 2}
    assert 0.5 <= result["latency_s"]["median"] <= 5.0
    pooled = pool([result, result])
    assert pooled["fall_events"] == 12 and pooled["fall_recall"] == 1.0


def test_false_alarms_per_hour_counts_state_captures(small_dataset):
    windows = build_windows(small_dataset)
    probs = np.zeros(len(windows))
    walking = [i for i, c in enumerate(small_dataset.captures) if c.label == "walking"][0]
    rows = np.flatnonzero(windows.capture == walking)[:3]
    probs[rows] = 1.0
    result = evaluate(small_dataset, windows, probs, 0.5, PostprocessConfig(), 4.0)
    assert result["false_alarms_by_label"]["walking"] == 1
    assert result["false_alarms_per_hour"] == pytest.approx(1 / result["state_hours"])
    assert result["fall_recall"] == 0.0


def test_fixed_threshold_skips_the_search(small_dataset):
    windows = build_windows(small_dataset)
    probs = (windows.label == 1).astype(float)
    assert choose_threshold(small_dataset, windows, probs, PostprocessConfig(fixed_threshold=0.8), 4.0) == 0.8


def test_false_alarms_are_listed_per_capture_with_their_times(small_dataset):
    windows = build_windows(small_dataset)
    probs = (windows.label == 1).astype(float)
    walking = next(i for i, c in enumerate(small_dataset.captures) if c.label == "walking")
    rows = np.flatnonzero(windows.capture == walking)
    early = rows[np.argsort(windows.end_time_us[rows])][:3]
    probs[early] = 0.9                    # One false alarm at the third window's end.

    result = evaluate(small_dataset, windows, probs, 0.5, PostprocessConfig(), 4.0)
    (entry,) = result["false_alarms_by_capture"]
    capture = small_dataset.captures[walking]
    alarm_s = (np.sort(windows.end_time_us[early])[1] - capture.seg_t0_us[0]) / 1e6 + 1.0   # 2 of 3 votes.
    assert entry["capture"] == capture.stem and entry["label"] == "walking"
    assert entry["times_s"] == [pytest.approx(alarm_s, abs=0.01)]

    # Three seeds: two fire at almost the same moment, one fires later; the table merges the first two.
    shifted = {**entry, "times_s": [alarm_s + 0.4]}
    later = {**entry, "times_s": [alarm_s + 20]}
    folds = [{"test_captures": [capture.stem], "result": {"false_alarms_by_capture": [e]}}
             for e in (entry, shifted, later)]
    (row,) = false_alarm_captures(folds)
    assert row["false_alarms"] == 3 and row["models_fired"] == 3 and row["models_tested"] == 3
    assert [m["alarms"] for m in row["moments"]] == [2, 1]


def test_operating_points_count_events_and_pool(small_dataset):
    windows = build_windows(small_dataset)
    probs = (windows.label == 1).astype(float)
    walking = [i for i, c in enumerate(small_dataset.captures) if c.label == "walking"][0]
    probs[np.flatnonzero(windows.capture == walking)[:3]] = 0.6     # One false alarm below 0.6 only.

    low, high = operating_points(small_dataset, windows, probs, PostprocessConfig(), 4.0, thresholds=(0.5, 0.7))
    assert low["fall_detected"] == low["fall_events"] == 6 and high["fall_detected"] == 6
    assert low["state_false_alarms"] == 1 and high["state_false_alarms"] == 0
    assert low["confounder_events"] == 2 and low["confounder_false_alarms"] == 0
    assert low["fall_capture_false_alarms"] == 0

    pooled = pool_operating_points([[low, high], [low, high]])
    assert pooled[0]["fall_events"] == 12 and pooled[0]["fall_recall"] == 1.0
    assert pooled[0]["false_alarms_per_hour"] == pytest.approx(1 / low["state_hours"])
    assert pooled[1]["false_alarms_per_hour"] == 0 and pooled[0]["false_alarms_per_confounder"] == 0
    assert pooled[0]["alarms"] == 14 and pooled[0]["alarm_precision"] == pytest.approx(12 / 14)
    assert pooled[1]["alarm_precision"] == 1.0


def test_false_alarms_inside_fall_captures_lower_alarm_precision(small_dataset):
    windows = build_windows(small_dataset)
    probs = (windows.label == 1).astype(float)
    fall = next(i for i, c in enumerate(small_dataset.captures) if any(e.is_fall for e in c.events))
    rows = np.flatnonzero(windows.capture == fall)
    early = rows[np.argsort(windows.end_time_us[rows])][:3]
    assert not windows.label[early].any()     # The capture starts well before its fall.
    probs[early] = 0.9

    (point,) = pool_operating_points([operating_points(small_dataset, windows, probs, PostprocessConfig(), 4.0,
                                                       thresholds=(0.5,))])
    assert point["fall_capture_false_alarms"] == 1 and point["state_false_alarms"] == 0
    assert point["alarm_precision"] == pytest.approx(point["fall_detected"] / (point["fall_detected"] + 1))


def test_operating_points_by_room_split_the_pooled_counts(small_dataset):
    windows = build_windows(small_dataset)
    probs = (windows.label == 1).astype(float)
    cfg = PostprocessConfig()

    (overall,) = operating_points(small_dataset, windows, probs, cfg, 4.0, thresholds=(0.5,))
    by_room = operating_points_by_room(small_dataset, windows, probs, cfg, 4.0)
    assert sorted(by_room) == ["bedroom", "kitchen"]
    for key in ("fall_events", "fall_detected", "state_hours", "confounder_events"):
        assert sum(points[6][key] for points in by_room.values()) == pytest.approx(overall[key])

    pooled = pool_by_room([by_room, by_room])
    assert pooled["kitchen"][6]["fall_events"] == 2 * by_room["kitchen"][6]["fall_events"]


def test_train_threshold_options():
    from ml_pipeline.training.train import parse_args

    defaults = parse_args([])
    assert defaults.target_recall == PostprocessConfig.target_recall and defaults.threshold is None
    assert parse_args(["--threshold", "0.8"]).threshold == 0.8
    for bad in (["--threshold", "0.8", "--target-recall", "0.9"], ["--threshold", "1.5"], ["--target-recall", "0"]):
        with pytest.raises(SystemExit):
            parse_args(bad)


def test_train_distill_options():
    from ml_pipeline.training.train import parse_args

    defaults = parse_args([])
    assert not defaults.distill and defaults.distill_weight == 0.7
    assert parse_args(["--distill", "--distill-weight", "1"]).distill_weight == 1.0
    for bad in (["--model", "baseline", "--distill"], ["--distill-weight", "0"], ["--distill-weight", "1.5"]):
        with pytest.raises(SystemExit):
            parse_args(bad)


def test_train_augmentation_options():
    from ml_pipeline.training.config import AugmentConfig
    from ml_pipeline.training.train import _resolve_configs, parse_args

    defaults = parse_args([])
    assert defaults.gain_sigma == AugmentConfig.global_gain_sigma
    assert defaults.noise_fraction == AugmentConfig.noise_fraction
    augment = _resolve_configs(defaults, None)[3].augment_config
    assert augment == AugmentConfig()                              # Defaults leave the augmentation unchanged.

    args = parse_args(["--gain-sigma", "0.7", "--noise-fraction", "0.2", "--time-stretch", "0.2"])
    augment = _resolve_configs(args, None)[3].augment_config
    assert (augment.global_gain_sigma, augment.noise_fraction, augment.time_stretch) == (0.7, 0.2, 0.2)
    assert augment.subcarrier_gain_sigma == AugmentConfig.subcarrier_gain_sigma
    for bad in (["--gain-sigma", "-0.1"], ["--noise-fraction", "-1"], ["--time-stretch", "-0.2"]):
        with pytest.raises(SystemExit):
            parse_args(bad)


def test_distilled_students_get_a_report_section_and_a_summary_row(tmp_path, small_dataset):
    windows = build_windows(small_dataset)
    result = evaluate(small_dataset, windows, (windows.label == 1).astype(float), 0.5, PostprocessConfig(), 4.0)
    curve = pool_operating_points([operating_points(small_dataset, windows, (windows.label == 1).astype(float),
                                                    PostprocessConfig(), 4.0)])
    teachers = [{"fold": "fold 1/2", "seed": s, "test_captures": [], "result": result} for s in (0, 1)]
    weaker = {**result, "fall_detected": 0, "fall_recall": 0.0}
    students = [{"fold": "fold 1/2", "seed": 1000 + s, "test_captures": [], "result": weaker, "distilled": True}
                for s in (0, 1)]
    payload = {"run_id": "d1", "model": "cnn_gru", "split": "capture", "seeds": [0, 1],
               "dataset": {"key": "k", "config": {"band": "movement", "normalization": "none"}, "captures": 10,
                           "fall_events": 6},
               "window": {"window_s": 4.0, "hop_s": 0.25}, "gate": False,
               "postprocess": {"fixed_threshold": 0.8, "match_before_s": 1.5},
               "train_config": {"mining_every": 2, "mining_fall_captures": False, "ema_epochs": 2.0,
                                "distill": True, "distill_weight": 0.7},
               "folds": teachers, "pooled": pool([result]), "operating_points": curve,
               "distilled": {"weight": 0.7, "teachers": 2, "pooled": pool([weaker]), "operating_points": curve,
                             "operating_points_by_room": None, "folds": students},
               "final": {"threshold": 0.8}, "cost": {}}

    text = write_report("d1", payload, tmp_path).read_text(encoding="utf-8")
    assert "- Distillation: each fold also trains one student per seed" in text
    assert "## Distilled students" in text and "0.7 × the mean probability of the fold's 2 seed models" in text
    assert "| fold 1/2 | 1000 (student) |" in text and "| fold 1/2 | 0 |" in text

    rows = [line.split(" | ") for line in summarize_reports(tmp_path).read_text(encoding="utf-8").splitlines()
            if line.startswith("| `d1`")]
    assert [row[1] for row in rows] == ["cnn_gru", "cnn_gru (distilled)"]
    assert rows[0][12] == "1" and rows[1][12] == "0"                                # Each row's own results.


def test_report_and_summary_files(tmp_path, small_dataset):
    windows = build_windows(small_dataset)
    probs = (windows.label == 1).astype(float)
    result = evaluate(small_dataset, windows, probs, 0.5, PostprocessConfig(), 4.0)
    curve = operating_points(small_dataset, windows, probs, PostprocessConfig(), 4.0)
    payload = {"run_id": "r1", "model": "baseline", "split": "capture", "seeds": [0],
               "dataset": {"key": "k", "config": {"band": "movement", "normalization": "none"}, "captures": 10,
                           "fall_events": 6},
               "window": {"window_s": 4.0, "hop_s": 0.25}, "gate": False,
               "postprocess": {"target_recall": 0.9, "fixed_threshold": None, "refractory_s": 10.0},
               "folds": [{"fold": "fold 1/2", "seed": 0, "result": result}], "pooled": pool([result]),
               "operating_points": pool_operating_points([curve]), "final": {"threshold": 0.4},
               "cost": {}, "warnings": ["w"]}
    text = write_report("r1", payload, tmp_path).read_text(encoding="utf-8")
    assert "Pooled results" in text and "Operating points" in text and "recall 0.9" in text
    assert "Alarms that were falls" in text and "Seed ensemble" not in text
    assert "Captures with the most false alarms" not in text      # Oracle scores: no false alarm.
    assert "- Augmentation:" not in text                          # The baseline is not augmented.
    network = {**payload, "run_id": "r2", "model": "cnn_gru",
               "train_config": {"augment": True, "augment_config": {"time_stretch": 0.2}}}
    write_report("r2", network, tmp_path)
    wide = {**network, "run_id": "r6",
            "train_config": {"augment": True, "augment_config": {"time_stretch": 0.2, "global_gain_sigma": 0.7,
                                                                 "noise_fraction": 0.2}}}
    wide_text = write_report("r6", wide, tmp_path).read_text(encoding="utf-8")
    assert "- Augmentation: time stretch 0.2; gain sigma / noise 0.7 / 0.2" in wide_text
    summary = summarize_reports(tmp_path).read_text(encoding="utf-8")
    assert "`r1`" in summary and "recall 0.9 (0.4)" in summary
    rows = {line.split(" | ")[0]: line.split(" | ") for line in summary.splitlines() if line.startswith("| `r")}
    assert rows["| `r1`"][6] == "-" and rows["| `r2`"][6] == "0.2"      # Time-stretch column.
    assert rows["| `r1`"][7] == "-" and rows["| `r2`"][7] == "n/a"      # Gain / noise: baseline / not recorded.
    assert rows["| `r6`"][7] == "0.7 / 0.2"
    assert rows["| `r1`"][8] == "-" and rows["| `r2`"][8] == "off"      # Mining: baseline / older network run.
    assert rows["| `r1`"][9] == "-" and rows["| `r2`"][9] == "off"      # EMA: baseline / older network run.
    assert rows["| `r1`"][10] == "0.5"                                  # Match margin of runs before 2026-11-28.
    assert rows["| `r1`"][15] == "-"                                    # Seed spread: one seed only.
    assert summarize_reports(tmp_path / "no_runs_yet").is_file()

    # Newer network runs: mining without fall captures, a weight average, and two seeds per fold.
    seeds = [{"fold": "fold 1/2", "seed": s, "result": {**result, "fall_recall": r, "false_alarms_per_hour": fa}}
             for s, r, fa in ((0, 0.5, 10.0), (1, 0.7, 30.0))]
    newer = {**network, "run_id": "r4", "folds": seeds,
             "train_config": {**network["train_config"], "mining_every": 2, "mining_fall_captures": False,
                              "ema_epochs": 2.0}}
    write_report("r4", newer, tmp_path)
    older_mining = {**network, "run_id": "r5", "train_config": {**network["train_config"], "mining_every": 5}}
    write_report("r5", older_mining, tmp_path)
    rows = {line.split(" | ")[0]: line.split(" | ")
            for line in summarize_reports(tmp_path).read_text(encoding="utf-8").splitlines() if line.startswith("| `r")}
    assert rows["| `r4`"][8] == "2 (no falls)" and rows["| `r5`"][8] == "5 (all)"
    assert rows["| `r4`"][9] == "2"
    assert rows["| `r4`"][15] == "0.1 / 10"                             # Computed from the folds of older reports.

    noisy = {**result, "false_alarms_by_capture": [{"capture": "test9_synthetic", "label": "walking",
                                                    "room": "kitchen", "times_s": [12.3]}]}
    folds = [{"fold": "fold 1/2", "seed": 0, "test_captures": ["test9_synthetic"], "result": noisy}]
    text = write_report("r3", {**payload, "run_id": "r3", "folds": folds}, tmp_path).read_text(encoding="utf-8")
    assert "## Captures with the most false alarms" in text
    assert "| `test9_synthetic` | walking | kitchen | 1 | 1/1 | 12.3 |" in text
    assert "## Hardest training negatives" not in text                 # No fold mined anything.


def test_hard_negatives_are_merged_across_models_in_the_report(tmp_path, small_dataset):
    mined = {"capture": "test4_cat", "label": "walking", "room": "sala", "times_s": [46.9, 86.1],
             "probabilities": [0.97, 0.9]}
    folds = [{"fold": "fold 1/2", "seed": seed, "test_captures": [],
              "result": {"false_alarms_by_capture": []},
              "training": {"hard_negatives": [{**mined, "times_s": [t + 0.3 * seed for t in mined["times_s"]]}]}}
             for seed in range(3)]
    folds.append({"fold": "fold 2/2", "seed": 0, "test_captures": [], "result": {}, "training": {}})

    (row,) = hard_negative_captures(folds)
    assert row["models"] == 3 and [m["count"] for m in row["moments"]] == [3, 3]

    windows = build_windows(small_dataset)
    result = evaluate(small_dataset, windows, (windows.label == 1).astype(float), 0.5, PostprocessConfig(), 4.0)
    payload = {"run_id": "r4", "model": "cnn_gru", "split": "capture", "seeds": [0, 1, 2],
               "dataset": {"key": "k", "config": {"band": "movement", "normalization": "none"}, "captures": 10,
                           "fall_events": 6},
               "window": {"window_s": 4.0, "hop_s": 0.25}, "gate": False,
               "postprocess": {"fixed_threshold": 0.8, "match_before_s": 1.5},
               "train_config": {"mining_every": 5, "mining_fraction": 0.02, "mining_min_prob": 0.5,
                                "mining_weight": 5.0},
               "folds": [{**fold, "result": result} for fold in folds], "pooled": pool([result]),
               "final": {"threshold": 0.8}, "cost": {}}
    text = write_report("r4", payload, tmp_path).read_text(encoding="utf-8")
    assert "## Hardest training negatives" in text and "hardest 2% (p(fall) at least 0.5)" in text
    assert "| `test4_cat` | walking | sala | 3 | 47.2 ×3, 86.4 ×3 |" in text
