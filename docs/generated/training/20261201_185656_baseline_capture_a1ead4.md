# Training run `20261201_185656_baseline_capture_a1ead4`

- Model: `baseline`; split: `capture`; seeds: [0]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 266 captures, 96 fall events
- Rooms: room_hugo, academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.729 (70/96) | 24.3 over 2.51 h | 0.442 ± 0.105 | 2.01 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.667 (64/96) | 138 | 0.868 | 0.106 (64/603) |
| 0.05 | 0.708 (68/96) | 110 | 0.803 | 0.131 (68/518) |
| 0.1 | 0.781 (75/96) | 89.2 | 0.724 | 0.168 (75/447) |
| 0.2 | 0.802 (77/96) | 70.5 | 0.632 | 0.201 (77/383) |
| 0.3 | 0.792 (76/96) | 56.6 | 0.559 | 0.23 (76/330) |
| 0.4 | 0.792 (76/96) | 48.6 | 0.467 | 0.26 (76/292) |
| 0.5 | 0.75 (72/96) | 38.2 | 0.382 | 0.295 (72/244) |
| 0.6 | 0.74 (71/96) | 29.9 | 0.322 | 0.338 (71/210) |
| 0.7 | 0.729 (70/96) | 24.3 | 0.257 | 0.387 (70/181) |
| 0.8 | 0.677 (65/96) | 14.3 | 0.158 | 0.478 (65/136) |
| 0.9 | 0.552 (53/96) | 6.37 | 0.0855 | 0.609 (53/87) |
| 0.95 | 0.365 (35/96) | 3.59 | 0.0395 | 0.66 (35/53) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.745 (35/47) | 166 | 1 | 0.114 (35/306) |
| 0.05 | 0.787 (37/47) | 128 | 0.95 | 0.146 (37/254) |
| 0.1 | 0.851 (40/47) | 100 | 0.85 | 0.191 (40/209) |
| 0.2 | 0.894 (42/47) | 75.8 | 0.775 | 0.243 (42/173) |
| 0.3 | 0.83 (39/47) | 56.8 | 0.675 | 0.275 (39/142) |
| 0.4 | 0.809 (38/47) | 46.9 | 0.575 | 0.306 (38/124) |
| 0.5 | 0.745 (35/47) | 35.4 | 0.45 | 0.347 (35/101) |
| 0.6 | 0.66 (31/47) | 25.5 | 0.3 | 0.392 (31/79) |
| 0.7 | 0.638 (30/47) | 18.9 | 0.25 | 0.448 (30/67) |
| 0.8 | 0.638 (30/47) | 6.59 | 0.175 | 0.625 (30/48) |
| 0.9 | 0.489 (23/47) | 0.824 | 0.1 | 0.742 (23/31) |
| 0.95 | 0.298 (14/47) | 0.824 | 0.025 | 0.824 (14/17) |

### room_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.592 (29/49) | 111 | 0.821 | 0.0976 (29/297) |
| 0.05 | 0.633 (31/49) | 92.6 | 0.75 | 0.117 (31/264) |
| 0.1 | 0.714 (35/49) | 78.7 | 0.679 | 0.147 (35/238) |
| 0.2 | 0.714 (35/49) | 65.6 | 0.58 | 0.167 (35/210) |
| 0.3 | 0.755 (37/49) | 56.3 | 0.518 | 0.197 (37/188) |
| 0.4 | 0.776 (38/49) | 50.2 | 0.429 | 0.226 (38/168) |
| 0.5 | 0.755 (37/49) | 40.9 | 0.357 | 0.259 (37/143) |
| 0.6 | 0.816 (40/49) | 34 | 0.33 | 0.305 (40/131) |
| 0.7 | 0.816 (40/49) | 29.3 | 0.259 | 0.351 (40/114) |
| 0.8 | 0.714 (35/49) | 21.6 | 0.152 | 0.398 (35/88) |
| 0.9 | 0.612 (30/49) | 11.6 | 0.0804 | 0.536 (30/56) |
| 0.95 | 0.429 (21/49) | 6.17 | 0.0446 | 0.583 (21/36) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test220_20261122_152816_571072` | random | room_hugo | 11 | 1/1 | 7.0, 21.4, 43.5, 176.0, 218.2, 228.5, 284.0, 298.1, 310.4, 364.4, 537.2 |
| `test217_20261122_151426_514936` | walking | room_hugo | 8 | 1/1 | 26.9, 42.1, 79.3, 98.9, 112.9, 149.8, 168.8, 179.8 |
| `test218_20261122_151816_869563` | walking | room_hugo | 8 | 1/1 | 20.7, 50.9, 61.0, 83.8, 145.5, 156.3, 174.5, 234.3 |
| `test227_20261124_183834_557085` | random | academy_3 | 6 | 1/1 | 8.2, 140.9, 271.5, 311.8, 578.5, 588.5 |
| `test224_20261122_172340_777847` | random | room_hugo | 5 | 1/1 | 57.7, 393.2, 423.9, 667.0, 741.4 |
| `test226_20261124_183126_155659` | random | academy_3 | 5 | 1/1 | 9.2, 123.9, 175.5, 204.1, 222.3 |
| `test277_20261125_165552_470082` | chores | academy_3 | 4 | 1/1 | 16.1, 53.3, 73.0, 115.3 |
| `test208_20261122_125107_579025` | walking | room_hugo | 3 | 1/1 | 5.8, 57.7, 86.9 |
| `test228_20261124_185154_299126` | random | academy_3 | 3 | 1/1 | 5.6, 32.7, 135.7 |
| `test131_20261122_103824_511540` | sit_abrupt | room_hugo | 2 | 1/1 | 8.2, 18.3 |
| `test145_20261122_104914_015087` | stumble_recovered | room_hugo | 2 | 1/1 | 5.6, 16.4 |
| `test223_20261122_171113_786310` | chores | room_hugo | 2 | 1/1 | 13.7, 120.3 |
| `test278_20261125_165916_864906` | chores | academy_3 | 2 | 1/1 | 80.7, 161.3 |
| `test111_20261121_194125_145389` | lie_down_fast | room_hugo | 1 | 1/1 | 7.5 |
| `test113_20261121_194226_505006` | lie_down_fast | room_hugo | 1 | 1/1 | 5.6 |
| `test114_20261121_194311_446702` | lie_down_fast | room_hugo | 1 | 1/1 | 18.1 |
| `test118_20261121_194528_345211` | lie_down_fast | room_hugo | 1 | 1/1 | 5.8 |
| `test119_20261121_194559_997632` | lie_down_fast | room_hugo | 1 | 1/1 | 5.6 |
| `test123_20261121_194954_372417` | sit_abrupt | room_hugo | 1 | 1/1 | 19.0 |
| `test132_20261122_103902_648382` | sit_abrupt | room_hugo | 1 | 1/1 | 8.9 |

43 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.7 (14/20) | 38.4 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 0, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 1, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'stumble_recovered': 2, 'walking': 8} | 0.384 | n/a |
| fold 2/5 | 0 | 0.7 | 0.526 (10/19) | 23.8 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 1, 'empty_adjacent_activity': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'random': 12, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0} | 0.329 | n/a |
| fold 3/5 | 0 | 0.7 | 0.789 (15/19) | 33.7 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'lie_down_fast': 2, 'lying': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 1, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 11} | 0.442 | n/a |
| fold 4/5 | 0 | 0.7 | 0.947 (18/19) | 5.97 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 2, 'lie_down_fast': 1, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.639 | n/a |
| fold 5/5 | 0 | 0.7 | 0.684 (13/19) | 19.9 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 3, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 6, 'sit_abrupt': 3, 'sitting': 1, 'stand_up_fast': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 1} | 0.418 | n/a |
