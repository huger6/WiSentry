# Training run `20261203_212500_baseline_capture_f0ad3c`

- Model: `baseline`; split: `capture`; seeds: [0]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 656 captures, 219 fall events
- Rooms: sala_hugo, academy_3, cozinha_mateus, sala_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.772 (169/219) | 39 over 4.62 h | 0.397 ± 0.0811 | 1.5 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.626 (137/219) | 175 | 1.12 | 0.0884 (137/1550) |
| 0.05 | 0.717 (157/219) | 155 | 1.02 | 0.112 (157/1406) |
| 0.1 | 0.776 (170/219) | 134 | 0.964 | 0.133 (170/1277) |
| 0.2 | 0.826 (181/219) | 112 | 0.844 | 0.162 (181/1115) |
| 0.3 | 0.845 (185/219) | 94.8 | 0.77 | 0.185 (185/1001) |
| 0.4 | 0.836 (183/219) | 80.5 | 0.668 | 0.208 (183/881) |
| 0.5 | 0.826 (181/219) | 64.5 | 0.545 | 0.242 (181/748) |
| 0.6 | 0.79 (173/219) | 53.3 | 0.44 | 0.271 (173/638) |
| 0.7 | 0.772 (169/219) | 39 | 0.34 | 0.328 (169/516) |
| 0.8 | 0.639 (140/219) | 26.6 | 0.21 | 0.381 (140/367) |
| 0.9 | 0.457 (100/219) | 11.9 | 0.0716 | 0.526 (100/190) |
| 0.95 | 0.224 (49/219) | 3.25 | 0.0205 | 0.645 (49/76) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.6 (39/65) | 191 | 1.13 | 0.0878 (39/444) |
| 0.05 | 0.646 (42/65) | 177 | 1.07 | 0.101 (42/416) |
| 0.1 | 0.785 (51/65) | 155 | 1.04 | 0.134 (51/382) |
| 0.2 | 0.831 (54/65) | 121 | 0.949 | 0.165 (54/327) |
| 0.3 | 0.877 (57/65) | 102 | 0.888 | 0.194 (57/294) |
| 0.4 | 0.892 (58/65) | 81.2 | 0.796 | 0.228 (58/254) |
| 0.5 | 0.877 (57/65) | 64.8 | 0.643 | 0.266 (57/214) |
| 0.6 | 0.8 (52/65) | 50 | 0.52 | 0.294 (52/177) |
| 0.7 | 0.8 (52/65) | 34.4 | 0.357 | 0.374 (52/139) |
| 0.8 | 0.6 (39/65) | 21.1 | 0.245 | 0.406 (39/96) |
| 0.9 | 0.338 (22/65) | 7.81 | 0.102 | 0.524 (22/42) |
| 0.95 | 0.138 (9/65) | 0.781 | 0.0306 | 0.692 (9/13) |

### cozinha_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.865 (45/52) | 220 | 1.26 | 0.0951 (45/473) |
| 0.05 | 0.904 (47/52) | 193 | 1.08 | 0.113 (47/417) |
| 0.1 | 0.942 (49/52) | 162 | 0.946 | 0.135 (49/362) |
| 0.2 | 0.962 (50/52) | 133 | 0.839 | 0.161 (50/311) |
| 0.3 | 0.962 (50/52) | 106 | 0.763 | 0.187 (50/268) |
| 0.4 | 0.904 (47/52) | 87.6 | 0.591 | 0.21 (47/224) |
| 0.5 | 0.846 (44/52) | 64.9 | 0.495 | 0.242 (44/182) |
| 0.6 | 0.769 (40/52) | 52.4 | 0.376 | 0.267 (40/150) |
| 0.7 | 0.673 (35/52) | 37.5 | 0.323 | 0.297 (35/118) |
| 0.8 | 0.481 (25/52) | 25.8 | 0.129 | 0.333 (25/75) |
| 0.9 | 0.192 (10/52) | 7.82 | 0.0108 | 0.455 (10/22) |
| 0.95 | 0.0769 (4/52) | 2.35 | 0 | 0.571 (4/7) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.51 (25/49) | 142 | 0.982 | 0.07 (25/357) |
| 0.05 | 0.531 (26/49) | 117 | 0.946 | 0.0813 (26/320) |
| 0.1 | 0.571 (28/49) | 106 | 0.893 | 0.0936 (28/299) |
| 0.2 | 0.653 (32/49) | 98 | 0.786 | 0.116 (32/276) |
| 0.3 | 0.653 (32/49) | 88 | 0.705 | 0.126 (32/253) |
| 0.4 | 0.673 (33/49) | 81.8 | 0.634 | 0.14 (33/236) |
| 0.5 | 0.714 (35/49) | 69.4 | 0.554 | 0.167 (35/210) |
| 0.6 | 0.776 (38/49) | 62.5 | 0.491 | 0.198 (38/192) |
| 0.7 | 0.776 (38/49) | 46.3 | 0.375 | 0.245 (38/155) |
| 0.8 | 0.776 (38/49) | 33.2 | 0.277 | 0.319 (38/119) |
| 0.9 | 0.755 (37/49) | 19.3 | 0.107 | 0.487 (37/76) |
| 0.95 | 0.327 (16/49) | 4.63 | 0.0357 | 0.571 (16/28) |

### sala_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.528 (28/53) | 130 | 1.12 | 0.101 (28/276) |
| 0.05 | 0.792 (42/53) | 119 | 1.01 | 0.166 (42/253) |
| 0.1 | 0.792 (42/53) | 102 | 0.989 | 0.179 (42/234) |
| 0.2 | 0.849 (45/53) | 85.1 | 0.807 | 0.224 (45/201) |
| 0.3 | 0.868 (46/53) | 77.2 | 0.727 | 0.247 (46/186) |
| 0.4 | 0.849 (45/53) | 65.5 | 0.648 | 0.269 (45/167) |
| 0.5 | 0.849 (45/53) | 55 | 0.477 | 0.317 (45/142) |
| 0.6 | 0.811 (43/53) | 44.5 | 0.352 | 0.361 (43/119) |
| 0.7 | 0.83 (44/53) | 36.7 | 0.295 | 0.423 (44/104) |
| 0.8 | 0.717 (38/53) | 26.2 | 0.17 | 0.494 (38/77) |
| 0.9 | 0.585 (31/53) | 13.1 | 0.0568 | 0.62 (31/50) |
| 0.95 | 0.377 (20/53) | 6.55 | 0.0114 | 0.714 (20/28) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test218_20261122_151816_869563` | walking | sala_hugo | 18 | 1/1 | 7.7, 20.7, 32.9, 45.7, 55.7, 68.0, 82.6, 98.0, 128.0, 139.0, 149.1, 159.2, 174.3, 211.3, 227.6, 238.9, 258.8, 271.7 |
| `test220_20261122_152816_571072` | random | sala_hugo | 14 | 1/1 | 6.5, 17.8, 42.3, 174.1, 187.3, 211.5, 228.3, 279.2, 298.1, 309.7, 355.7, 365.8, 384.5, 537.2 |
| `test402_20261201_121354_007415` | random | cozinha_mateus | 14 | 1/1 | 143.1, 188.7, 207.9, 233.1, 251.1, 266.2, 287.3, 311.1, 396.3, 485.6, 501.7, 567.2, 597.4, 730.6 |
| `test403_20261201_123149_651536` | random | cozinha_mateus | 14 | 1/1 | 10.1, 24.1, 38.9, 50.7, 62.7, 135.7, 201.9, 218.5, 316.6, 361.0, 380.2, 390.3, 444.3, 531.4 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 11 | 1/1 | 12.8, 26.0, 39.4, 78.8, 96.1, 107.3, 128.9, 139.3, 150.1, 162.5, 177.9 |
| `test580_20261201_191841_067420` | walking | sala_rodrigo | 11 | 1/1 | 20.5, 35.1, 94.9, 125.3, 138.5, 150.1, 163.5, 193.7, 219.2, 233.6, 248.5 |
| `test581_20261201_192539_385554` | walking | sala_rodrigo | 11 | 1/1 | 55.0, 95.1, 107.8, 123.7, 137.6, 184.4, 203.1, 228.1, 254.9, 268.9, 293.6 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 9 | 1/1 | 14.0, 65.6, 113.6, 140.9, 161.3, 206.9, 217.5, 235.0, 248.2 |
| `test227_20261124_183834_557085` | random | academy_3 | 9 | 1/1 | 7.7, 134.2, 213.7, 233.6, 254.9, 303.9, 314.7, 586.6, 626.2 |
| `test228_20261124_185154_299126` | random | academy_3 | 9 | 1/1 | 6.5, 28.9, 46.6, 100.9, 128.9, 374.9, 396.1, 406.4, 496.4 |
| `test405_20261201_133601_171580` | random | cozinha_mateus | 9 | 1/1 | 8.0, 92.0, 109.3, 140.5, 153.2, 166.6, 214.4, 386.5, 398.9 |
| `test278_20261125_165916_864906` | chores | academy_3 | 8 | 1/1 | 36.3, 46.4, 62.2, 80.0, 104.0, 123.9, 141.4, 160.4 |
| `test477_20261201_152110_802749` | walking | cozinha_mateus | 6 | 1/1 | 150.1, 169.5, 209.1, 235.0, 290.7, 333.9 |
| `test224_20261122_172340_777847` | random | sala_hugo | 5 | 1/1 | 56.2, 162.3, 182.7, 387.7, 734.0 |
| `test226_20261124_183126_155659` | random | academy_3 | 5 | 1/1 | 8.7, 141.7, 175.0, 200.0, 265.5 |
| `test230_20261124_190919_746289` | walking | academy_3 | 5 | 1/1 | 34.9, 55.7, 204.3, 220.4, 240.3 |
| `test277_20261125_165552_470082` | chores | academy_3 | 5 | 1/1 | 12.3, 24.8, 53.3, 98.5, 110.0 |
| `test584_20261201_194810_618802` | chores | sala_rodrigo | 5 | 1/1 | 110.5, 137.1, 194.5, 215.8, 259.3 |
| `test793_20261202_155618_945663` | chores | cozinha_mateus | 4 | 1/1 | 23.1, 152.2, 198.5, 257.6 |
| `test113_20261121_194226_505006` | lie_down_fast | sala_hugo | 2 | 1/1 | 5.6, 17.8 |

167 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.791 (34/43) | 52.9 | {'bend_pickup': 2, 'crouch_kneel': 1, 'door_pass': 4, 'door_slam': 4, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 2, 'fall_forward': 0, 'fall_recovered': 5, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 7, 'lying': 0, 'random': 18, 'sedentary_activity': 2, 'sit_abrupt': 7, 'sitting': 0, 'stand_up_fast': 6, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 29} | 0.295 | n/a |
| fold 2/5 | 0 | 0.7 | 0.818 (36/44) | 46.7 | {'bend_pickup': 1, 'chores': 17, 'crouch_kneel': 3, 'door_pass': 2, 'door_slam': 5, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 1, 'random': 14, 'sedentary_activity': 0, 'sit_abrupt': 8, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 6, 'vigorous': 0, 'walking': 11} | 0.349 | n/a |
| fold 3/5 | 0 | 0.7 | 0.75 (33/44) | 42.2 | {'bend_pickup': 0, 'chores': 9, 'crouch_kneel': 4, 'door_pass': 2, 'door_slam': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 2, 'fall_side_right': 1, 'jump_stomp_clap': 2, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 25, 'sit_abrupt': 5, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 4, 'walking': 5} | 0.456 | n/a |
| fold 4/5 | 0 | 0.7 | 0.818 (36/44) | 19.4 | {'bend_pickup': 2, 'chores': 5, 'crouch_kneel': 3, 'door_pass': 2, 'door_slam': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 1, 'fall_recovered': 8, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 6, 'pet': 0, 'random': 7, 'sedentary_activity': 0, 'sit_abrupt': 6, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 6} | 0.521 | n/a |
| fold 5/5 | 0 | 0.7 | 0.682 (30/44) | 33.6 | {'bend_pickup': 1, 'crouch_kneel': 3, 'door_pass': 2, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 4, 'fall_side_left': 1, 'fall_side_right': 2, 'jump_stomp_clap': 1, 'lie_down_fast': 7, 'lying': 0, 'random': 19, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 3, 'standing': 0, 'stumble_recovered': 4, 'vigorous': 0, 'walking': 12} | 0.362 | n/a |
