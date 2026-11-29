# Training run `20261129_143709_baseline_capture_a1ead4`

- Model: `baseline`; split: `capture`; seeds: [0]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 268 captures, 98 fall events
- Rooms: sala_hugo, academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.694 (68/98) | 27.1 over 2.51 h | 0.389 ± 0.0731 | 1.88 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.694 (68/98) | 135 | 0.868 | 0.114 (68/594) |
| 0.05 | 0.786 (77/98) | 111 | 0.816 | 0.148 (77/522) |
| 0.1 | 0.786 (77/98) | 88.8 | 0.724 | 0.172 (77/447) |
| 0.2 | 0.776 (76/98) | 71.3 | 0.612 | 0.198 (76/383) |
| 0.3 | 0.745 (73/98) | 57 | 0.566 | 0.22 (73/332) |
| 0.4 | 0.786 (77/98) | 48.6 | 0.474 | 0.263 (77/293) |
| 0.5 | 0.745 (73/98) | 41.4 | 0.382 | 0.289 (73/253) |
| 0.6 | 0.714 (70/98) | 35.1 | 0.322 | 0.312 (70/224) |
| 0.7 | 0.694 (68/98) | 27.1 | 0.243 | 0.366 (68/186) |
| 0.8 | 0.633 (62/98) | 22.3 | 0.145 | 0.413 (62/150) |
| 0.9 | 0.541 (53/98) | 9.96 | 0.0724 | 0.576 (53/92) |
| 0.95 | 0.347 (34/98) | 3.19 | 0.0197 | 0.723 (34/47) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.796 (39/49) | 157 | 0.975 | 0.133 (39/294) |
| 0.05 | 0.898 (44/49) | 123 | 0.975 | 0.177 (44/248) |
| 0.1 | 0.878 (43/49) | 94.7 | 0.875 | 0.211 (43/204) |
| 0.2 | 0.878 (43/49) | 71.7 | 0.7 | 0.257 (43/167) |
| 0.3 | 0.796 (39/49) | 54.4 | 0.675 | 0.283 (39/138) |
| 0.4 | 0.796 (39/49) | 42.8 | 0.55 | 0.331 (39/118) |
| 0.5 | 0.694 (34/49) | 33.8 | 0.375 | 0.366 (34/93) |
| 0.6 | 0.653 (32/49) | 26.4 | 0.3 | 0.405 (32/79) |
| 0.7 | 0.633 (31/49) | 19.8 | 0.175 | 0.477 (31/65) |
| 0.8 | 0.551 (27/49) | 15.6 | 0.15 | 0.5 (27/54) |
| 0.9 | 0.429 (21/49) | 6.59 | 0.1 | 0.636 (21/33) |
| 0.95 | 0.245 (12/49) | 0.824 | 0.025 | 0.857 (12/14) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.592 (29/49) | 113 | 0.83 | 0.0967 (29/300) |
| 0.05 | 0.673 (33/49) | 99.5 | 0.759 | 0.12 (33/274) |
| 0.1 | 0.694 (34/49) | 83.3 | 0.67 | 0.14 (34/243) |
| 0.2 | 0.673 (33/49) | 71 | 0.58 | 0.153 (33/216) |
| 0.3 | 0.694 (34/49) | 59.4 | 0.527 | 0.175 (34/194) |
| 0.4 | 0.776 (38/49) | 54 | 0.446 | 0.217 (38/175) |
| 0.5 | 0.796 (39/49) | 48.6 | 0.384 | 0.244 (39/160) |
| 0.6 | 0.776 (38/49) | 43.2 | 0.33 | 0.262 (38/145) |
| 0.7 | 0.755 (37/49) | 34 | 0.268 | 0.306 (37/121) |
| 0.8 | 0.714 (35/49) | 28.5 | 0.143 | 0.365 (35/96) |
| 0.9 | 0.653 (32/49) | 13.1 | 0.0625 | 0.542 (32/59) |
| 0.95 | 0.449 (22/49) | 5.4 | 0.0179 | 0.667 (22/33) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test217_20261122_151426_514936` | walking | sala_hugo | 11 | 1/1 | 26.7, 37.5, 68.0, 79.0, 98.9, 109.0, 128.9, 140.2, 150.3, 161.1, 173.3 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 9 | 1/1 | 20.7, 50.5, 60.5, 86.7, 138.3, 156.5, 174.5, 228.8, 271.7 |
| `test224_20261122_172340_777847` | random | sala_hugo | 9 | 1/1 | 56.7, 156.3, 185.3, 287.6, 392.7, 423.9, 667.0, 692.0, 741.2 |
| `test220_20261122_152816_571072` | random | sala_hugo | 8 | 1/1 | 6.8, 20.5, 43.5, 174.5, 228.8, 298.4, 310.1, 538.4 |
| `test226_20261124_183126_155659` | random | academy_3 | 6 | 1/1 | 5.3, 20.0, 123.7, 183.2, 204.3, 263.3 |
| `test228_20261124_185154_299126` | random | academy_3 | 6 | 1/1 | 5.6, 36.5, 46.9, 102.5, 128.7, 496.6 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 4 | 1/1 | 6.3, 32.0, 86.9, 116.9 |
| `test227_20261124_183834_557085` | random | academy_3 | 3 | 1/1 | 271.3, 586.6, 704.5 |
| `test229_20261124_190609_733316` | random | academy_3 | 3 | 1/1 | 38.5, 76.1, 116.5 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 2 | 1/1 | 13.5, 25.3 |
| `test230_20261124_190919_746289` | walking | academy_3 | 2 | 1/1 | 32.0, 172.6 |
| `test278_20261125_165916_864906` | chores | academy_3 | 2 | 1/1 | 14.7, 80.9 |
| `test113_20261121_194226_505006` | lie_down_fast | sala_hugo | 1 | 1/1 | 18.1 |
| `test114_20261121_194311_446702` | lie_down_fast | sala_hugo | 1 | 1/1 | 18.3 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 1 | 1/1 | 14.9 |
| `test119_20261121_194559_997632` | lie_down_fast | sala_hugo | 1 | 1/1 | 5.6 |
| `test123_20261121_194954_372417` | sit_abrupt | sala_hugo | 1 | 1/1 | 19.0 |
| `test129_20261122_103708_215117` | sit_abrupt | sala_hugo | 1 | 1/1 | 9.2 |
| `test131_20261122_103824_511540` | sit_abrupt | sala_hugo | 1 | 1/1 | 17.6 |
| `test132_20261122_103902_648382` | sit_abrupt | sala_hugo | 1 | 1/1 | 8.5 |

45 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.65 (13/20) | 17.9 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 9, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.423 | n/a |
| fold 2/5 | 0 | 0.7 | 0.55 (11/20) | 36.3 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 1, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'lying': 0, 'random': 3, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 2, 'walking': 15} | 0.279 | n/a |
| fold 3/5 | 0 | 0.7 | 0.75 (15/20) | 35.8 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 3, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 6, 'sedentary_activity': 1, 'sit_abrupt': 0, 'stand_up_fast': 1, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 9} | 0.329 | n/a |
| fold 4/5 | 0 | 0.7 | 0.632 (12/19) | 17.8 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 1, 'fall_forward': 1, 'fall_from_chair': 0, 'fall_recovered': 2, 'fall_side_left': 1, 'fall_side_right': 0, 'lie_down_fast': 2, 'random': 9, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.442 | n/a |
| fold 5/5 | 0 | 0.7 | 0.895 (17/19) | 27.8 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 2, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 2, 'lie_down_fast': 1, 'pet': 0, 'random': 9, 'sit_abrupt': 2, 'sitting': 1, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.473 | n/a |
