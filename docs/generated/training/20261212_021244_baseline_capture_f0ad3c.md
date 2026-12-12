# Training run `20261212_021244_baseline_capture_f0ad3c`

- Model: `baseline`; split: `capture`; seeds: [0]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 714 captures, 221 fall events
- Rooms: sala_hugo, academy_3, cozinha_mateus, sala_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.769 (170/221) | 32.6 over 5.83 h | 0.39 ± 0.098 | 1.41 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.706 (156/221) | 167 | 1.11 | 0.0878 (156/1776) |
| 0.05 | 0.792 (175/221) | 146 | 1 | 0.111 (175/1580) |
| 0.1 | 0.837 (185/221) | 125 | 0.902 | 0.132 (185/1402) |
| 0.2 | 0.882 (195/221) | 96.2 | 0.812 | 0.165 (195/1185) |
| 0.3 | 0.887 (196/221) | 79.1 | 0.728 | 0.19 (196/1034) |
| 0.4 | 0.896 (198/221) | 66.4 | 0.65 | 0.216 (198/915) |
| 0.5 | 0.873 (193/221) | 52.5 | 0.531 | 0.252 (193/767) |
| 0.6 | 0.824 (182/221) | 41.8 | 0.43 | 0.283 (182/642) |
| 0.7 | 0.769 (170/221) | 32.6 | 0.334 | 0.321 (170/529) |
| 0.8 | 0.674 (149/221) | 21.3 | 0.206 | 0.396 (149/376) |
| 0.9 | 0.407 (90/221) | 10.6 | 0.0686 | 0.471 (90/191) |
| 0.95 | 0.186 (41/221) | 4.12 | 0.0137 | 0.539 (41/76) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.569 (37/65) | 192 | 1.18 | 0.0824 (37/449) |
| 0.05 | 0.631 (41/65) | 177 | 1.09 | 0.0981 (41/418) |
| 0.1 | 0.708 (46/65) | 159 | 1.04 | 0.119 (46/386) |
| 0.2 | 0.785 (51/65) | 125 | 0.959 | 0.154 (51/332) |
| 0.3 | 0.846 (55/65) | 107 | 0.908 | 0.183 (55/301) |
| 0.4 | 0.831 (54/65) | 93.7 | 0.867 | 0.196 (54/275) |
| 0.5 | 0.831 (54/65) | 72.6 | 0.755 | 0.232 (54/233) |
| 0.6 | 0.8 (52/65) | 55.5 | 0.643 | 0.267 (52/195) |
| 0.7 | 0.754 (49/65) | 40.6 | 0.551 | 0.302 (49/162) |
| 0.8 | 0.677 (44/65) | 22.7 | 0.347 | 0.4 (44/110) |
| 0.9 | 0.415 (27/65) | 7.03 | 0.0714 | 0.614 (27/44) |
| 0.95 | 0.108 (7/65) | 0.781 | 0.0204 | 0.7 (7/10) |

### cozinha_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.865 (45/52) | 220 | 1.28 | 0.0943 (45/477) |
| 0.05 | 0.923 (48/52) | 188 | 1.15 | 0.115 (48/418) |
| 0.1 | 0.923 (48/52) | 158 | 1.01 | 0.133 (48/361) |
| 0.2 | 0.942 (49/52) | 122 | 0.903 | 0.162 (49/303) |
| 0.3 | 0.885 (46/52) | 96.2 | 0.839 | 0.18 (46/256) |
| 0.4 | 0.904 (47/52) | 74.3 | 0.742 | 0.216 (47/218) |
| 0.5 | 0.885 (46/52) | 53.2 | 0.613 | 0.26 (46/177) |
| 0.6 | 0.75 (39/52) | 40.7 | 0.527 | 0.269 (39/145) |
| 0.7 | 0.635 (33/52) | 28.1 | 0.409 | 0.297 (33/111) |
| 0.8 | 0.5 (26/52) | 15.6 | 0.204 | 0.394 (26/66) |
| 0.9 | 0.231 (12/52) | 6.25 | 0.0538 | 0.48 (12/25) |
| 0.95 | 0.0385 (2/52) | 0.782 | 0 | 0.667 (2/3) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.941 (48/51) | 137 | 0.949 | 0.0847 (48/567) |
| 0.05 | 0.961 (49/51) | 117 | 0.854 | 0.0986 (49/497) |
| 0.1 | 0.98 (50/51) | 96.9 | 0.728 | 0.118 (50/424) |
| 0.2 | 1 (51/51) | 69.8 | 0.627 | 0.151 (51/337) |
| 0.3 | 0.961 (49/51) | 53 | 0.506 | 0.179 (49/273) |
| 0.4 | 0.961 (49/51) | 42.7 | 0.411 | 0.213 (49/230) |
| 0.5 | 0.941 (48/51) | 33.9 | 0.297 | 0.258 (48/186) |
| 0.6 | 0.922 (47/51) | 27.1 | 0.228 | 0.305 (47/154) |
| 0.7 | 0.863 (44/51) | 20.7 | 0.146 | 0.364 (44/121) |
| 0.8 | 0.784 (40/51) | 13.2 | 0.0949 | 0.449 (40/89) |
| 0.9 | 0.392 (20/51) | 5.98 | 0.0506 | 0.465 (20/43) |
| 0.95 | 0.216 (11/51) | 1.2 | 0.0127 | 0.688 (11/16) |

### sala_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.491 (26/53) | 136 | 1.12 | 0.0919 (26/283) |
| 0.05 | 0.698 (37/53) | 117 | 1.01 | 0.15 (37/247) |
| 0.1 | 0.774 (41/53) | 107 | 0.943 | 0.177 (41/231) |
| 0.2 | 0.83 (44/53) | 91.7 | 0.886 | 0.207 (44/213) |
| 0.3 | 0.868 (46/53) | 89 | 0.807 | 0.225 (46/204) |
| 0.4 | 0.906 (48/53) | 85.1 | 0.739 | 0.25 (48/192) |
| 0.5 | 0.849 (45/53) | 78.6 | 0.614 | 0.263 (45/171) |
| 0.6 | 0.83 (44/53) | 69.4 | 0.455 | 0.297 (44/148) |
| 0.7 | 0.83 (44/53) | 65.5 | 0.352 | 0.326 (44/135) |
| 0.8 | 0.736 (39/53) | 55 | 0.25 | 0.351 (39/111) |
| 0.9 | 0.585 (31/53) | 39.3 | 0.114 | 0.392 (31/79) |
| 0.95 | 0.396 (21/53) | 24.9 | 0.0227 | 0.447 (21/47) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test581_20261201_192539_385554` | walking | sala_rodrigo | 23 | 1/1 | 5.3, 17.8, 31.0, 41.3, 54.5, 73.5, 88.9, 99.7, 109.7, 122.9, 138.1, 151.7, 171.2, 182.0, 192.1, 203.3, 215.3, 229.3, 240.5, 254.5, 268.4, 281.1, 293.3 |
| `test580_20261201_191841_067420` | walking | sala_rodrigo | 18 | 1/1 | 19.3, 29.8, 52.6, 78.3, 93.4, 107.8, 123.9, 149.6, 163.7, 177.2, 193.0, 218.7, 233.3, 247.7, 265.7, 275.8, 288.3, 298.4 |
| `test900_20261206_160627_316009` | walking | sala_hugo | 13 | 1/1 | 38.2, 58.1, 81.9, 118.6, 135.7, 145.7, 183.7, 204.5, 218.7, 228.8, 248.5, 262.9, 294.3 |
| `test403_20261201_123149_651536` | random | cozinha_mateus | 11 | 1/1 | 14.2, 38.9, 50.2, 62.7, 136.9, 386.5, 443.3, 478.6, 489.9, 507.9, 535.7 |
| `test405_20261201_133601_171580` | random | cozinha_mateus | 11 | 1/1 | 29.3, 39.4, 151.0, 161.1, 201.2, 214.6, 263.3, 279.4, 365.6, 389.6, 415.5 |
| `test230_20261124_190919_746289` | walking | academy_3 | 10 | 1/1 | 34.9, 56.5, 70.1, 169.7, 204.1, 217.7, 229.5, 240.3, 251.1, 283.5 |
| `test227_20261124_183834_557085` | random | academy_3 | 8 | 1/1 | 131.3, 160.9, 254.2, 304.1, 415.7, 434.0, 586.6, 626.2 |
| `test228_20261124_185154_299126` | random | academy_3 | 8 | 1/1 | 5.3, 20.7, 36.1, 100.9, 128.9, 333.2, 375.9, 633.7 |
| `test584_20261201_194810_618802` | chores | sala_rodrigo | 8 | 1/1 | 78.8, 103.0, 117.9, 137.1, 194.2, 216.3, 231.7, 259.3 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 7 | 1/1 | 119.3, 142.4, 206.9, 217.5, 235.0, 248.5, 283.3 |
| `test226_20261124_183126_155659` | random | academy_3 | 7 | 1/1 | 8.5, 121.7, 146.9, 200.7, 213.2, 257.1, 269.1 |
| `test278_20261125_165916_864906` | chores | academy_3 | 7 | 1/1 | 14.0, 25.5, 80.2, 96.8, 124.6, 149.6, 160.6 |
| `test793_20261202_155618_945663` | chores | cozinha_mateus | 7 | 1/1 | 21.4, 69.9, 105.2, 131.1, 152.2, 215.8, 257.6 |
| `test224_20261122_172340_777847` | random | sala_hugo | 6 | 1/1 | 10.9, 24.3, 56.2, 77.8, 352.1, 734.5 |
| `test277_20261125_165552_470082` | chores | academy_3 | 6 | 1/1 | 25.0, 53.3, 69.2, 88.1, 98.5, 116.0 |
| `test901_20261206_161200_322628` | walking | sala_hugo | 5 | 1/1 | 6.1, 137.1, 154.9, 216.8, 272.9 |
| `test903_20261206_164108_499882` | random | sala_hugo | 5 | 1/1 | 232.1, 244.1, 272.2, 282.3, 523.0 |
| `test477_20261201_152110_802749` | walking | cozinha_mateus | 4 | 1/1 | 24.1, 208.4, 532.9, 588.1 |
| `test921_20261206_170437_022085` | random | sala_hugo | 4 | 1/1 | 38.5, 120.8, 195.7, 238.1 |
| `test955_20261206_175417_117086` | random | sala_hugo | 4 | 1/1 | 75.2, 96.3, 124.4, 515.6 |

182 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.886 (39/44) | 17.1 | {'bend_pickup': 0, 'chores': 14, 'crouch_kneel': 4, 'door_pass': 1, 'door_slam': 4, 'drop_object': 3, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 7, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 3, 'lie_down_fast': 7, 'lying': 0, 'pet': 1, 'random': 4, 'sedentary_activity': 1, 'sit_abrupt': 8, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 4, 'vigorous': 0, 'walking': 0} | 0.519 | n/a |
| fold 2/5 | 0 | 0.7 | 0.711 (32/45) | 42.9 | {'bend_pickup': 4, 'chores': 7, 'crouch_kneel': 5, 'door_pass': 2, 'door_slam': 5, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 2, 'fall_forward': 1, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 32, 'sit_abrupt': 10, 'sitting': 1, 'stand_up_fast': 2, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 10} | 0.359 | n/a |
| fold 3/5 | 0 | 0.7 | 0.614 (27/44) | 26.5 | {'bend_pickup': 3, 'chores': 15, 'crouch_kneel': 0, 'door_pass': 2, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'random': 15, 'sedentary_activity': 0, 'sit_abrupt': 8, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0} | 0.38 | n/a |
| fold 4/5 | 0 | 0.7 | 0.841 (37/44) | 60.2 | {'bend_pickup': 1, 'crouch_kneel': 3, 'door_pass': 2, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 8, 'lying': 0, 'random': 15, 'sedentary_activity': 0, 'sit_abrupt': 5, 'sitting': 1, 'stand_up_fast': 3, 'standing': 0, 'stumble_recovered': 7, 'vigorous': 0, 'walking': 54} | 0.231 | n/a |
| fold 5/5 | 0 | 0.7 | 0.795 (35/44) | 16.3 | {'bend_pickup': 3, 'crouch_kneel': 3, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 2, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 6, 'sedentary_activity': 2, 'sit_abrupt': 1, 'stand_up_fast': 7, 'standing': 0, 'stumble_recovered': 6, 'vigorous': 0, 'walking': 11} | 0.461 | n/a |
