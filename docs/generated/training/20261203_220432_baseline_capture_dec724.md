# Training run `20261203_220432_baseline_capture_dec724`

- Model: `baseline`; split: `capture`; seeds: [0]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 180 captures, 65 fall events
- Rooms: academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.646 (42/65) | 16.4 over 1.28 h | 0.522 ± 0.057 | 2.4 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.862 (56/65) | 84.4 | 0.714 | 0.224 (56/250) |
| 0.05 | 0.908 (59/65) | 68.7 | 0.612 | 0.272 (59/217) |
| 0.1 | 0.862 (56/65) | 60.2 | 0.49 | 0.296 (56/189) |
| 0.2 | 0.831 (54/65) | 46.1 | 0.378 | 0.346 (54/156) |
| 0.3 | 0.754 (49/65) | 39.8 | 0.306 | 0.363 (49/135) |
| 0.4 | 0.723 (47/65) | 33.6 | 0.224 | 0.405 (47/116) |
| 0.5 | 0.677 (44/65) | 26.6 | 0.194 | 0.44 (44/100) |
| 0.6 | 0.662 (43/65) | 21.9 | 0.163 | 0.489 (43/88) |
| 0.7 | 0.646 (42/65) | 16.4 | 0.133 | 0.553 (42/76) |
| 0.8 | 0.554 (36/65) | 11.7 | 0.112 | 0.581 (36/62) |
| 0.9 | 0.431 (28/65) | 6.25 | 0.0306 | 0.718 (28/39) |
| 0.95 | 0.292 (19/65) | 3.12 | 0.0102 | 0.792 (19/24) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test226_20261124_183126_155659` | random | academy_3 | 5 | 1/1 | 5.3, 123.7, 199.5, 221.6, 263.1 |
| `test277_20261125_165552_470082` | chores | academy_3 | 4 | 1/1 | 7.3, 32.2, 83.8, 116.2 |
| `test230_20261124_190919_746289` | walking | academy_3 | 3 | 1/1 | 31.5, 215.3, 250.6 |
| `test278_20261125_165916_864906` | chores | academy_3 | 3 | 1/1 | 25.3, 80.2, 161.3 |
| `test228_20261124_185154_299126` | random | academy_3 | 2 | 1/1 | 5.6, 136.9 |
| `test281_20261125_171154_772400` | sedentary_activity | academy_3 | 2 | 1/1 | 48.1, 90.1 |
| `test227_20261124_183834_557085` | random | academy_3 | 1 | 1/1 | 42.1 |
| `test229_20261124_190609_733316` | random | academy_3 | 1 | 1/1 | 76.1 |
| `test301_20261125_180107_940304` | lie_down_fast | academy_3 | 1 | 1/1 | 9.2 |
| `test304_20261125_180451_508248` | sit_abrupt | academy_3 | 1 | 1/1 | 8.2 |
| `test305_20261125_180623_207639` | sit_abrupt | academy_3 | 1 | 1/1 | 9.7 |
| `test306_20261125_180651_306612` | sit_abrupt | academy_3 | 1 | 1/1 | 10.6 |
| `test319_20261125_181658_810564` | stumble_recovered | academy_3 | 1 | 1/1 | 8.2 |
| `test325_20261125_182200_278537` | stumble_recovered | academy_3 | 1 | 1/1 | 5.3 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 1 | 1/1 | 7.5 |
| `test328_20261125_182448_711401` | crouch_kneel | academy_3 | 1 | 1/1 | 11.3 |
| `test713_20261202_184327_029488` | crouch_kneel | academy_3 | 1 | 1/1 | 8.9 |
| `test738_20261202_190512_673342` | drop_object | academy_3 | 1 | 1/1 | 11.3 |
| `test750_20261202_191455_416887` | stand_up_fast | academy_3 | 1 | 1/1 | 11.1 |
| `test751_20261202_191531_419913` | stand_up_fast | academy_3 | 1 | 1/1 | 10.9 |

1 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.692 (9/13) | 16 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 2, 'sedentary_activity': 2, 'sit_abrupt': 0, 'stand_up_fast': 0} | 0.588 | n/a |
| fold 2/5 | 0 | 0.7 | 0.769 (10/13) | 26.7 | {'chores': 4, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 0, 'walking': 3} | 0.5 | n/a |
| fold 3/5 | 0 | 0.7 | 0.615 (8/13) | 7.78 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'lie_down_fast': 0, 'random': 2, 'sit_abrupt': 1, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.551 | n/a |
| fold 4/5 | 0 | 0.7 | 0.462 (6/13) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.422 | n/a |
| fold 5/5 | 0 | 0.7 | 0.692 (9/13) | 30.7 | {'chores': 3, 'crouch_kneel': 2, 'door_pass': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 5, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 1, 'stumble_recovered': 1} | 0.547 | n/a |
