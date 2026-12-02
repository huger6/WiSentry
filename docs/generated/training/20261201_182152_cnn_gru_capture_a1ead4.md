# Training run `20261201_182152_cnn_gru_capture_a1ead4`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 266 captures, 96 fall events
- Rooms: sala_hugo, academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.32 ms; train throughput: 3.83e+04 windows/s

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.597 (172/288) | 14.7 over 2.51 h (7.53 h summed over seeds) | 0.524 ± 0.147 | 1.73 |

Seed spread: models of the same fold differ by 0.0809 in fall recall, 3.14 false alarms per hour and 0.0389 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.493 (142/288) | 353 | 1.67 | 0.0355 (142/4003) |
| 0.05 | 0.67 (193/288) | 124 | 0.7 | 0.12 (193/1607) |
| 0.1 | 0.708 (204/288) | 80.3 | 0.471 | 0.181 (204/1126) |
| 0.2 | 0.701 (202/288) | 53.8 | 0.344 | 0.24 (202/840) |
| 0.3 | 0.698 (201/288) | 42.8 | 0.285 | 0.28 (201/719) |
| 0.4 | 0.688 (198/288) | 36 | 0.254 | 0.31 (198/639) |
| 0.5 | 0.681 (196/288) | 30.4 | 0.219 | 0.344 (196/570) |
| 0.6 | 0.656 (189/288) | 24.7 | 0.182 | 0.381 (189/496) |
| 0.7 | 0.632 (182/288) | 19 | 0.147 | 0.425 (182/428) |
| 0.8 | 0.597 (172/288) | 14.7 | 0.125 | 0.469 (172/367) |
| 0.9 | 0.5 (144/288) | 6.91 | 0.0658 | 0.593 (144/243) |
| 0.95 | 0.434 (125/288) | 3.19 | 0.0219 | 0.762 (125/164) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.578 (single models: 0.524).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.5 (48/96) | 356 | 1.68 | 0.0357 (48/1344) |
| 0.05 | 0.646 (62/96) | 132 | 0.783 | 0.108 (62/575) |
| 0.1 | 0.729 (70/96) | 83.7 | 0.507 | 0.176 (70/398) |
| 0.2 | 0.781 (75/96) | 57.8 | 0.395 | 0.242 (75/310) |
| 0.3 | 0.802 (77/96) | 43 | 0.322 | 0.303 (77/254) |
| 0.4 | 0.729 (70/96) | 33.9 | 0.23 | 0.338 (70/207) |
| 0.5 | 0.667 (64/96) | 25.9 | 0.171 | 0.379 (64/169) |
| 0.6 | 0.625 (60/96) | 18.3 | 0.132 | 0.438 (60/137) |
| 0.7 | 0.562 (54/96) | 11.2 | 0.0987 | 0.514 (54/105) |
| 0.8 | 0.5 (48/96) | 6.77 | 0.0592 | 0.608 (48/79) |
| 0.9 | 0.396 (38/96) | 1.99 | 0.0197 | 0.776 (38/49) |
| 0.95 | 0.365 (35/96) | 0.797 | 0.00658 | 0.921 (35/38) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.518 (73/141) | 349 | 1.7 | 0.0421 (73/1735) |
| 0.05 | 0.631 (89/141) | 125 | 0.567 | 0.127 (89/699) |
| 0.1 | 0.681 (96/141) | 82.9 | 0.342 | 0.192 (96/500) |
| 0.2 | 0.681 (96/141) | 54.4 | 0.217 | 0.259 (96/370) |
| 0.3 | 0.695 (98/141) | 44.5 | 0.183 | 0.3 (98/327) |
| 0.4 | 0.702 (99/141) | 36.2 | 0.175 | 0.34 (99/291) |
| 0.5 | 0.709 (100/141) | 31.6 | 0.15 | 0.375 (100/267) |
| 0.6 | 0.702 (99/141) | 25.8 | 0.15 | 0.409 (99/242) |
| 0.7 | 0.709 (100/141) | 19.8 | 0.133 | 0.463 (100/216) |
| 0.8 | 0.716 (101/141) | 15.1 | 0.125 | 0.529 (101/191) |
| 0.9 | 0.688 (97/141) | 7.69 | 0.0667 | 0.655 (97/148) |
| 0.95 | 0.667 (94/141) | 3.29 | 0.0417 | 0.81 (94/116) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.532 (25/47) | 353 | 1.73 | 0.0428 (25/584) |
| 0.05 | 0.574 (27/47) | 133 | 0.625 | 0.109 (27/248) |
| 0.1 | 0.638 (30/47) | 81.5 | 0.35 | 0.179 (30/168) |
| 0.2 | 0.723 (34/47) | 58.5 | 0.275 | 0.252 (34/135) |
| 0.3 | 0.809 (38/47) | 45.3 | 0.25 | 0.328 (38/116) |
| 0.4 | 0.745 (35/47) | 35.4 | 0.15 | 0.365 (35/96) |
| 0.5 | 0.723 (34/47) | 27.2 | 0.15 | 0.405 (34/84) |
| 0.6 | 0.681 (32/47) | 18.1 | 0.1 | 0.471 (32/68) |
| 0.7 | 0.681 (32/47) | 13.2 | 0.075 | 0.542 (32/59) |
| 0.8 | 0.617 (29/47) | 8.24 | 0.05 | 0.63 (29/46) |
| 0.9 | 0.617 (29/47) | 2.47 | 0.025 | 0.806 (29/36) |
| 0.95 | 0.617 (29/47) | 0 | 0.025 | 0.967 (29/30) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (69/147) | 356 | 1.66 | 0.0304 (69/2268) |
| 0.05 | 0.707 (104/147) | 122 | 0.747 | 0.115 (104/908) |
| 0.1 | 0.735 (108/147) | 77.9 | 0.518 | 0.173 (108/626) |
| 0.2 | 0.721 (106/147) | 53.2 | 0.39 | 0.226 (106/470) |
| 0.3 | 0.701 (103/147) | 41.2 | 0.321 | 0.263 (103/392) |
| 0.4 | 0.673 (99/147) | 35.8 | 0.283 | 0.284 (99/348) |
| 0.5 | 0.653 (96/147) | 29.3 | 0.244 | 0.317 (96/303) |
| 0.6 | 0.612 (90/147) | 23.7 | 0.193 | 0.354 (90/254) |
| 0.7 | 0.558 (82/147) | 18.3 | 0.152 | 0.387 (82/212) |
| 0.8 | 0.483 (71/147) | 14.4 | 0.125 | 0.403 (71/176) |
| 0.9 | 0.32 (47/147) | 6.17 | 0.0655 | 0.495 (47/95) |
| 0.95 | 0.211 (31/147) | 3.09 | 0.0149 | 0.646 (31/48) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (23/49) | 359 | 1.66 | 0.0303 (23/760) |
| 0.05 | 0.714 (35/49) | 131 | 0.839 | 0.107 (35/327) |
| 0.1 | 0.816 (40/49) | 85.6 | 0.562 | 0.174 (40/230) |
| 0.2 | 0.837 (41/49) | 57.1 | 0.438 | 0.234 (41/175) |
| 0.3 | 0.796 (39/49) | 40.9 | 0.348 | 0.283 (39/138) |
| 0.4 | 0.714 (35/49) | 32.4 | 0.259 | 0.315 (35/111) |
| 0.5 | 0.612 (30/49) | 24.7 | 0.179 | 0.353 (30/85) |
| 0.6 | 0.571 (28/49) | 18.5 | 0.143 | 0.406 (28/69) |
| 0.7 | 0.449 (22/49) | 9.26 | 0.107 | 0.478 (22/46) |
| 0.8 | 0.388 (19/49) | 5.4 | 0.0625 | 0.576 (19/33) |
| 0.9 | 0.184 (9/49) | 1.54 | 0.0179 | 0.692 (9/13) |
| 0.95 | 0.122 (6/49) | 1.54 | 0 | 0.75 (6/8) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 18 | 3/3 | 7.8 ×3, 26.7 ×2, 47.6, 48.8, 62.2, 64.4, 80.6 ×2, 95.8 ×3, 134.5 ×3, 152.5 |
| `test220_20261122_152816_571072` | random | sala_hugo | 15 | 3/3 | 5.3 ×2, 42.1, 172.6, 176.0 ×2, 191.1, 196.1, 200.0, 221.6, 228.5, 308.5, 353.8 ×2, 381.2 |
| `test230_20261124_190919_746289` | walking | academy_3 | 14 | 3/3 | 13.7, 39.9, 55.7 ×2, 67.7, 127.0 ×2, 145.7 ×3, 161.8, 200.5, 223.5, 238.6 |
| `test207_20261122_124504_680940` | random | sala_hugo | 10 | 3/3 | 6.1 ×2, 54.1, 93.7, 109.0, 169.7 ×2, 196.9, 219.9, 230.7 |
| `test277_20261125_165552_470082` | chores | academy_3 | 10 | 3/3 | 16.9 ×3, 32.5 ×2, 65.6 ×2, 72.1, 82.1 ×2 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 8 | 3/3 | 10.2 ×3, 106.5 ×3, 117.3 ×2 |
| `test224_20261122_172340_777847` | random | sala_hugo | 8 | 2/3 | 24.5, 56.9, 351.2, 352.4, 388.1, 391.7, 502.9, 664.1 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 7 | 3/3 | 50.3 ×2, 82.7 ×3, 129.4, 165.9 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 6 | 2/3 | 47.1, 68.5, 85.7, 99.5 ×2, 111.4 |
| `test227_20261124_183834_557085` | random | academy_3 | 6 | 3/3 | 32.6 ×2, 135.7, 162.7 ×2, 586.6 |
| `test226_20261124_183126_155659` | random | academy_3 | 5 | 3/3 | 8.7, 259.1 ×2, 284.1 ×2 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 3 | 3/3 | 7.1 ×3 |
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 3 | 3/3 | 6.7 ×2, 15.7 |
| `test139_20261122_104453_541386` | stumble_recovered | sala_hugo | 3 | 3/3 | 7.2 ×3 |
| `test143_20261122_104723_622966` | stumble_recovered | sala_hugo | 3 | 3/3 | 6.3 ×2, 7.7 |
| `test182_20261122_113712_515637` | door_pass | sala_hugo | 3 | 3/3 | 11.7 ×3 |
| `test184_20261122_113814_559825` | door_pass | sala_hugo | 3 | 3/3 | 7.5 ×3 |
| `test186_20261122_113922_573988` | door_pass | sala_hugo | 3 | 3/3 | 6.5 ×3 |
| `test259_20261125_163555_960224` | fall_side_right | academy_3 | 3 | 3/3 | 5.7 ×3 |
| `test260_20261125_163651_943240` | fall_side_right | academy_3 | 3 | 3/3 | 5.3 ×3 |

41 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.45 (9/20) | 20.2 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 0, 'door_pass': 3, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 2, 'walking': 2} | 0.227 | n/a |
| fold 1/5 | 1 | 0.8 | 0.55 (11/20) | 22.2 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 0, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 1, 'walking': 3} | 0.359 | n/a |
| fold 1/5 | 2 | 0.8 | 0.35 (7/20) | 18.2 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 0, 'door_pass': 4, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 2, 'walking': 2} | 0.293 | n/a |
| fold 2/5 | 0 | 0.8 | 0.684 (13/19) | 25.8 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 13, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.427 | n/a |
| fold 2/5 | 1 | 0.8 | 0.526 (10/19) | 11.9 | {'bend_pickup': 0, 'crouch_kneel': 3, 'door_pass': 1, 'door_slam': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 6, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.463 | n/a |
| fold 2/5 | 2 | 0.8 | 0.684 (13/19) | 11.9 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 6, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.528 | n/a |
| fold 3/5 | 0 | 0.8 | 0.526 (10/19) | 13.9 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 5} | 0.502 | n/a |
| fold 3/5 | 1 | 0.8 | 0.368 (7/19) | 3.96 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'lie_down_fast': 1, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.543 | n/a |
| fold 3/5 | 2 | 0.8 | 0.632 (12/19) | 9.91 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 3} | 0.525 | n/a |
| fold 4/5 | 0 | 0.8 | 0.579 (11/19) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 1, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.658 | n/a |
| fold 4/5 | 1 | 0.8 | 0.737 (14/19) | 1.99 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 1, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.772 | n/a |
| fold 4/5 | 2 | 0.8 | 0.684 (13/19) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.692 | n/a |
| fold 5/5 | 0 | 0.8 | 0.789 (15/19) | 27.8 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 6} | 0.643 | n/a |
| fold 5/5 | 1 | 0.8 | 0.632 (12/19) | 29.8 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 4, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 6} | 0.58 | n/a |
| fold 5/5 | 2 | 0.8 | 0.789 (15/19) | 23.8 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 5, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.656 | n/a |
