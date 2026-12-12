# Experiments

Captures recorded to answer one question, not to train the model. Each experiment has its own folder, with the same layout as `dataset/raw/`: `<label>/test<N>_....csv`, its `.events.csv`, and `logs/<stem>/` with the `.log`, `.meta.json` and `.stats.csv` (the `.stats.csv` files are not tracked in git).

Training, preprocessing, the figures and `dataset/status.md` read only `dataset/raw/`, so nothing here reaches them. The labels are the normal ones from `dataset/labels.md`, because `check_recording` measures fall strength only for those `fall_*` labels:

```
python -m ml_pipeline.training.check_recording --raw-dir dataset/experiments/<name> --last 5
```

The collector writes here with `--data-dir dataset/experiments/<name>`. Capture numbers come from the same `generation.txt` as `dataset/raw/`, so a number never belongs to two captures.

## room_hugo_placement (emitter height and rotation)

Question: does the emitter's height change how strongly a fall shows up in the CSI, and how much do its rotation and small moves change the link? Recorded with `tools/placement_experiment.py`, which runs the collector, checks each capture as `check_recording` does and appends a row to `results.csv` (`kept` = 0 marks a capture recorded again, which the summary ignores).

**Fixed for the whole experiment:** the receiver at 1.80 m, about 4.5 m from the emitter; the same person (1.65 m tall), `fall_forward` on the mat at the same spot and in the same direction; door closed, the cat out. The emitter stands on a non-metal support, always in the same orientation, and runs from a power bank. First run (2026-12-12): emitter heights 0.0, 0.60, 1.20 and 1.80 m.

1. **Height** (`height`): 4 falls at each height, with the emitter in one spot, then 2 falls back at the first height. The reference falls at the end should match those at the start; more than 2× apart means the session drifted. The first 4 falls were recorded with an earlier version that split each height into two spots 3 cm apart: test968–969 under "0.00 m, P0" with the emitter at 0.00 m, and test970–971 under "0.00 m, P1" with the emitter already at 0.60 m. Their `results.csv` rows and `notes` were corrected to the real heights on 2026-12-12; the original rows are not kept. The 2 reference falls at 0.00 m (test977–978) are not a drift check: the board was turned antenna up for them, while in test968–969 it stood antenna down (8× and 18× at −54 dBm, against 4× and 6× at −47 dBm). test974 (1.80 m) is kept out (`kept` = 0): it holds a second movement as strong as the fall (10.7× and 10.6×, 1.8 s apart), while the other two falls at 1.80 m reach 31×.
2. **Rotation, link only** (`rotation-link`): one 20 s `standing` capture per angle, every 15° with the antenna always up (0 to 180° counter-clockwise, then −15 to −165° clockwise), with the person still at a fixed spot off the line between the boards. The emitter turns about its antenna, together with its cable and power bank; 0° is the orientation of the height phase; positive angles turn counter-clockwise seen from above, negative ones clockwise, and the script stores each orientation under one name in (−180°, 180°] (345 is −15).
3. **Rotation, falls** (`rotation-falls`): 3 falls at the angles with the best and the worst RSSI of the sweep, and at 0°. They show whether the RSSI of a still room predicts fall strength.

```
python tools/placement_experiment.py height --port <port> [--heights 0.15 0.65 1.20] [--falls 4] [--person <name>]
python tools/placement_experiment.py rotation-link --port <port> --height 0.65
python tools/placement_experiment.py rotation-falls --port <port> --height 0.65
python tools/placement_experiment.py summary
```

**Markers.** Pressing Enter (F9 on Windows) at the impact is optional. A fall capture without a marker gets one on its largest motion-energy peak after the first 3 s (`largest_peak_us` in `check_recording`; `marker` = `auto` in `results.csv`), so the person must keep still before and after the fall. On 40 dataset falls this peak matched the hand-pressed marker in 34; in the others another movement was stronger than the fall (getting up, or moving at the start). The countdown is 10 s, to get onto the mat.

A stopped run continues where it stopped when the same command is given again: heights and angles that already have their falls in `results.csv` are skipped. `s` at the start prompt skips the rest of the current height or angle. The collector warns that the room's setup is unknown: expected, the emitter positions are in each capture's `notes` (`exp=... phase=... height=... angle=...`) and not in `dataset/rooms.json`.

### Results (2026-12-12)

Strength is `check_recording`'s fall strength (motion-energy peak ÷ capture median); RSSI is the mean over the fall capture, with the person in the room. Figures: `room_hugo_placement/figures/`, kept in git with the data and drawn again by `python tools/plot_placement_experiment.py` (add `--skip-dataset` to leave out the slow `3_dataset.png`).

- **Height** (antenna up, 2 falls per height, test974 left out): 0.00 m 12.8×, 0.60 m 11.5×, 0.90 m 8.2×, 1.20 m 5.0×, 1.50 m 4.2×, 1.80 m 31.5×, at −54, −52, −48, −44.5, −42 and −51 dBm. With the antenna down at 0.00 m: 4.8× at −47 dBm. Height alone does not predict strength (Spearman ρ −0.14); RSSI does (ρ −0.77, n = 14).
- **Rotation** (0.90 m, antenna up, one fall at each of 24 angles every 15°): 4.2× to 494× (median 8.3×; 10× or more at 11 angles). Strength against the RSSI of the fall capture: ρ −0.89 (p < 0.0001). Against the RSSI of the sweep, with the person standing off the line: ρ −0.58; at one angle the two RSSI differ by 2.2 dB on average and by up to 8.4 dB. The channel selectivity that tracked the heights (ρ +0.81) does not track the rotation (ρ +0.13).
- **Whole day** (38 falls): strength against RSSI ρ −0.84 (p < 10⁻¹⁰), about 2× per 3 dB weaker. Above −48 dBm: median 6.2×, 1 of 20 falls at 10× or more; −48 to −52 dBm: 19×, 8 of 10; below −52 dBm: 31.5×, 6 of 7. The largest other movement in each capture grows as well (ρ −0.66): fall ÷ other movement has a median of 2.6 above −48 dBm, 5.1 from −48 to −52, 3.7 from −52 to −56 and 1.9 below −56 dBm (the 494× and 240× falls, at −15° and −165°).
- **Dataset** (222 falls of `dataset/raw`, 4 rooms): RSSI against strength ρ −0.65, negative in every room (−0.29 to −0.63).

Interpretation, still a hypothesis: the receiver's gain control normalizes the CSI (mean amplitude about 29.5 in every capture), so the person's effect is measured against the whole signal. A strong static path (high RSSI) hides it; paths that partly cancel (low RSSI) expose it, and expose every other movement too, so in a deep fade the fall stands out less from small movements. Height and rotation act through this, and neither predicts strength by itself.

Limits: one session, one person, one fall type; one or two falls per configuration, and falls of one configuration differ by up to 3×; the RSSI includes the person. Placing the emitter again does not reproduce the channel: the 0.90 m, 0° falls gave 8× at −48 dBm in the height phase and 55× at −55 dBm in the rotation phase.

In practice: judge a placement by the still signal measured with the person standing where falls happen, and aim for a moderately weak signal (here about −48 to −56 dBm) rather than the strongest one.
