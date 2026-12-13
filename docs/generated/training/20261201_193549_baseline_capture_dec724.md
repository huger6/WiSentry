# Training run `20261201_193549_baseline_capture_dec724`

- Model: `baseline`; split: `capture`; seeds: [0]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 102 captures, 47 fall events
- Rooms: academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.574 (27/47) | 18.1 over 1.21 h | 0.413 ± 0.0813 | 2.62 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.809 (38/47) | 79.9 | 0.85 | 0.21 (38/181) |
| 0.05 | 0.809 (38/47) | 57.7 | 0.725 | 0.259 (38/147) |
| 0.1 | 0.851 (40/47) | 47.8 | 0.625 | 0.31 (40/129) |
| 0.2 | 0.787 (37/47) | 41.2 | 0.45 | 0.336 (37/110) |
| 0.3 | 0.787 (37/47) | 35.4 | 0.35 | 0.381 (37/97) |
| 0.4 | 0.745 (35/47) | 30.5 | 0.325 | 0.398 (35/88) |
| 0.5 | 0.681 (32/47) | 27.2 | 0.325 | 0.395 (32/81) |
| 0.6 | 0.596 (28/47) | 21.4 | 0.275 | 0.412 (28/68) |
| 0.7 | 0.574 (27/47) | 18.1 | 0.2 | 0.45 (27/60) |
| 0.8 | 0.447 (21/47) | 14 | 0.15 | 0.457 (21/46) |
| 0.9 | 0.277 (13/47) | 8.24 | 0.125 | 0.433 (13/30) |
| 0.95 | 0.234 (11/47) | 4.94 | 0.025 | 0.611 (11/18) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test230_20261124_190919_746289` | walking | academy_3 | 7 | 1/1 | 31.5, 55.7, 172.9, 191.6, 216.3, 251.1, 284.2 |
| `test226_20261124_183126_155659` | random | academy_3 | 5 | 1/1 | 5.6, 123.7, 145.7, 182.9, 199.5 |
| `test228_20261124_185154_299126` | random | academy_3 | 3 | 1/1 | 5.3, 36.5, 105.7 |
| `test229_20261124_190609_733316` | random | academy_3 | 3 | 1/1 | 38.5, 58.9, 76.4 |
| `test278_20261125_165916_864906` | chores | academy_3 | 2 | 1/1 | 80.0, 137.6 |
| `test227_20261124_183834_557085` | random | academy_3 | 1 | 1/1 | 587.6 |
| `test257_20261125_163317_875295` | fall_side_right | academy_3 | 1 | 1/1 | 6.5 |
| `test272_20261125_164945_937981` | fall_recovered | academy_3 | 1 | 1/1 | 29.6 |
| `test275_20261125_165217_253153` | fall_recovered | academy_3 | 1 | 1/1 | 28.6 |
| `test277_20261125_165552_470082` | chores | academy_3 | 1 | 1/1 | 115.7 |
| `test300_20261125_180028_019759` | lie_down_fast | academy_3 | 1 | 1/1 | 9.9 |
| `test304_20261125_180451_508248` | sit_abrupt | academy_3 | 1 | 1/1 | 9.9 |
| `test305_20261125_180623_207639` | sit_abrupt | academy_3 | 1 | 1/1 | 9.4 |
| `test306_20261125_180651_306612` | sit_abrupt | academy_3 | 1 | 1/1 | 11.3 |
| `test325_20261125_182200_278537` | stumble_recovered | academy_3 | 1 | 1/1 | 5.6 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 1 | 1/1 | 7.5 |
| `test328_20261125_182448_711401` | crouch_kneel | academy_3 | 1 | 1/1 | 11.1 |
| `test329_20261125_182607_439055` | crouch_kneel | academy_3 | 1 | 1/1 | 12.8 |

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.6 (6/10) | 42.1 | {'crouch_kneel': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_right': 0, 'lie_down_fast': 0, 'random': 3, 'sit_abrupt': 1, 'sitting': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 7} | 0.325 | n/a |
| fold 2/5 | 0 | 0.7 | 0.444 (4/9) | 4.15 | {'crouch_kneel': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'lie_down_fast': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.527 | n/a |
| fold 3/5 | 0 | 0.7 | 0.6 (6/10) | 0 | {'crouch_kneel': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 1, 'lying': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stumble_recovered': 0, 'walking': 0} | 0.489 | n/a |
| fold 4/5 | 0 | 0.7 | 0.556 (5/9) | 12.2 | {'crouch_kneel': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_right': 0, 'lie_down_fast': 0, 'random': 3, 'sit_abrupt': 1, 'sitting': 0, 'stumble_recovered': 1} | 0.389 | n/a |
| fold 5/5 | 0 | 0.7 | 0.667 (6/9) | 32.4 | {'chores': 3, 'crouch_kneel': 1, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_right': 0, 'lie_down_fast': 0, 'random': 5, 'sit_abrupt': 1, 'standing': 0, 'stumble_recovered': 0} | 0.336 | n/a |
