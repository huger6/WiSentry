# Training run `20261129_151437_baseline_capture_dec724`

- Model: `baseline`; split: `capture`; seeds: [0]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 104 captures, 49 fall events
- Rooms: academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.51 (25/49) | 11.5 over 1.21 h | 0.451 ± 0.147 | 2.8 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.735 (36/49) | 80.7 | 0.825 | 0.197 (36/183) |
| 0.05 | 0.776 (38/49) | 60.9 | 0.8 | 0.244 (38/156) |
| 0.1 | 0.796 (39/49) | 46.1 | 0.7 | 0.302 (39/129) |
| 0.2 | 0.735 (36/49) | 37.9 | 0.525 | 0.34 (36/106) |
| 0.3 | 0.714 (35/49) | 28.8 | 0.425 | 0.393 (35/89) |
| 0.4 | 0.694 (34/49) | 24.7 | 0.375 | 0.425 (34/80) |
| 0.5 | 0.633 (31/49) | 23.1 | 0.3 | 0.431 (31/72) |
| 0.6 | 0.571 (28/49) | 16.5 | 0.275 | 0.467 (28/60) |
| 0.7 | 0.51 (25/49) | 11.5 | 0.175 | 0.532 (25/47) |
| 0.8 | 0.408 (20/49) | 9.06 | 0.075 | 0.571 (20/35) |
| 0.9 | 0.327 (16/49) | 5.77 | 0.075 | 0.593 (16/27) |
| 0.95 | 0.265 (13/49) | 0.824 | 0.075 | 0.722 (13/18) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test226_20261124_183126_155659` | random | academy_3 | 3 | 1/1 | 5.6, 123.7, 221.1 |
| `test228_20261124_185154_299126` | random | academy_3 | 3 | 1/1 | 6.8, 36.5, 90.1 |
| `test230_20261124_190919_746289` | walking | academy_3 | 2 | 1/1 | 9.9, 167.8 |
| `test277_20261125_165552_470082` | chores | academy_3 | 2 | 1/1 | 53.6, 116.2 |
| `test227_20261124_183834_557085` | random | academy_3 | 1 | 1/1 | 586.6 |
| `test229_20261124_190609_733316` | random | academy_3 | 1 | 1/1 | 76.1 |
| `test272_20261125_164945_937981` | fall_recovered | academy_3 | 1 | 1/1 | 29.6 |
| `test278_20261125_165916_864906` | chores | academy_3 | 1 | 1/1 | 25.0 |
| `test281_20261125_171154_772400` | sedentary_activity | academy_3 | 1 | 1/1 | 90.3 |
| `test302_20261125_180146_191293` | lie_down_fast | academy_3 | 1 | 1/1 | 8.5 |
| `test305_20261125_180623_207639` | sit_abrupt | academy_3 | 1 | 1/1 | 9.4 |
| `test306_20261125_180651_306612` | sit_abrupt | academy_3 | 1 | 1/1 | 9.4 |
| `test319_20261125_181658_810564` | stumble_recovered | academy_3 | 1 | 1/1 | 8.2 |
| `test322_20261125_182014_975683` | stumble_recovered | academy_3 | 1 | 1/1 | 10.4 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 1 | 1/1 | 10.1 |
| `test329_20261125_182607_439055` | crouch_kneel | academy_3 | 1 | 1/1 | 13.3 |

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.4 (4/10) | 0 | {'crouch_kneel': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_right': 0, 'lie_down_fast': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'walking': 0} | 0.7 | n/a |
| fold 2/5 | 0 | 0.7 | 0.444 (4/9) | 12.2 | {'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'lie_down_fast': 1, 'random': 3, 'sit_abrupt': 0, 'sitting': 0} | 0.439 | n/a |
| fold 3/5 | 0 | 0.7 | 0.8 (8/10) | 8.3 | {'crouch_kneel': 1, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'lie_down_fast': 0, 'random': 1, 'sedentary_activity': 1, 'sit_abrupt': 1, 'stumble_recovered': 0, 'vigorous': 0} | 0.503 | n/a |
| fold 4/5 | 0 | 0.7 | 0.4 (4/10) | 20.9 | {'chores': 1, 'crouch_kneel': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_right': 0, 'lie_down_fast': 0, 'random': 4, 'sit_abrupt': 1, 'stumble_recovered': 1, 'vigorous': 0} | 0.328 | n/a |
| fold 5/5 | 0 | 0.7 | 0.5 (5/10) | 16.3 | {'chores': 2, 'crouch_kneel': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_right': 0, 'lie_down_fast': 0, 'lying': 0, 'sit_abrupt': 0, 'standing': 0, 'stumble_recovered': 2, 'walking': 2} | 0.285 | n/a |
