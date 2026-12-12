# Experiments

Captures recorded to answer one question, not to train the model. Each experiment has its own folder, with the same layout as `dataset/raw/`: `<label>/test<N>_....csv`, its `.events.csv`, and `logs/<stem>/` with the `.log`, `.meta.json` and `.stats.csv` (the `.stats.csv` files are not tracked in git).

Training, preprocessing, the figures and `dataset/status.md` read only `dataset/raw/`, so nothing here reaches them. The labels are the normal ones from `dataset/labels.md`, because `check_recording` measures fall strength only for those `fall_*` labels:

```
python -m ml_pipeline.training.check_recording --raw-dir dataset/experiments/<name> --last 5
```

The collector writes here with `--data-dir dataset/experiments/<name>`. Capture numbers come from the same `generation.txt` as `dataset/raw/`, so a number never belongs to two captures.

## sala_hugo_placement (emitter height and rotation)

Question: does the emitter's height change how strongly a fall shows up in the CSI, and how much do its rotation and small moves change the link? Recorded with `tools/placement_experiment.py`, which runs the collector, checks each capture as `check_recording` does and appends a row to `results.csv` (`kept` = 0 marks a capture recorded again, which the summary ignores).

**Fixed for the whole experiment:** the receiver at 1.80 m, about 4.5 m from the emitter; the same person (1.65 m tall), `fall_forward` on the mat at the same spot and in the same direction; door closed, the cat out. The emitter stands on a non-metal support, always in the same orientation, and runs from a power bank. First run (2026-12-12): emitter heights 0.0, 0.60, 1.20 and 1.80 m.

1. **Height** (`height`): 4 falls at each height, with the emitter in one spot, then 2 falls back at the first height. The reference falls at the end should match those at the start; more than 2× apart means the session drifted. The first 4 falls were recorded with an earlier version that split each height into two spots 3 cm apart: test968–969 under "0.00 m, P0" with the emitter at 0.00 m, and test970–971 under "0.00 m, P1" with the emitter already at 0.60 m. Their `results.csv` rows and `notes` were corrected to the real heights on 2026-12-12; the original rows are not kept. The 2 reference falls at 0.00 m (test977–978) are not a drift check: the board was turned antenna up for them, while in test968–969 it stood antenna down (8× and 18× at −54 dBm, against 4× and 6× at −47 dBm). test974 (1.80 m) is kept out (`kept` = 0): it holds a second movement as strong as the fall (10.7× and 10.6×, 1.8 s apart), while the other two falls at 1.80 m reach 31×.
2. **Rotation, link only** (`rotation-link`): one 20 s `standing` capture per angle (every 30°, optionally `flat`), with the person still at a fixed spot off the line between the boards. The emitter turns about its antenna, together with its cable and power bank.
3. **Rotation, falls** (`rotation-falls`): 3 falls at the angles with the best and the worst RSSI of the sweep, and at 0°. They show whether the RSSI of a still room predicts fall strength.

```
python tools/placement_experiment.py height --port <port> [--heights 0.15 0.65 1.20] [--falls 4] [--person <name>]
python tools/placement_experiment.py rotation-link --port <port> --height 0.65
python tools/placement_experiment.py rotation-falls --port <port> --height 0.65
python tools/placement_experiment.py summary
```

**Markers.** Pressing Enter (F9 on Windows) at the impact is optional. A fall capture without a marker gets one on its largest motion-energy peak after the first 3 s (`largest_peak_us` in `check_recording`; `marker` = `auto` in `results.csv`), so the person must keep still before and after the fall. On 40 dataset falls this peak matched the hand-pressed marker in 34; in the others another movement was stronger than the fall (getting up, or moving at the start). The countdown is 10 s, to get onto the mat.

A stopped run continues where it stopped when the same command is given again: heights and angles that already have their falls in `results.csv` are skipped. `s` at the start prompt skips the rest of the current height or angle. The collector warns that the room's setup is unknown: expected, the emitter positions are in each capture's `notes` (`exp=... phase=... height=... angle=...`) and not in `dataset/rooms.json`.
