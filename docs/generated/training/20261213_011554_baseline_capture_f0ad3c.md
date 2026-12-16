# Training run `20261213_011554_baseline_capture_f0ad3c`

- Model: `baseline`; split: `capture`; seeds: [0]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 723 captures, 222 fall events
- Rooms: room_hugo, academy_3, kitchen_mateus, room_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.784 (174/222) | 35.7 over 6.45 h | 0.358 ± 0.117 | 1.41 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.734 (163/222) | 157 | 1.1 | 0.0898 (163/1815) |
| 0.05 | 0.802 (178/222) | 135 | 0.998 | 0.111 (178/1604) |
| 0.1 | 0.847 (188/222) | 117 | 0.91 | 0.131 (188/1437) |
| 0.2 | 0.892 (198/222) | 92.6 | 0.792 | 0.163 (198/1217) |
| 0.3 | 0.919 (204/222) | 77.7 | 0.7 | 0.191 (204/1070) |
| 0.4 | 0.923 (205/222) | 65.6 | 0.612 | 0.217 (205/943) |
| 0.5 | 0.901 (200/222) | 53.8 | 0.512 | 0.247 (200/811) |
| 0.6 | 0.865 (192/222) | 44.2 | 0.422 | 0.276 (192/695) |
| 0.7 | 0.784 (174/222) | 35.7 | 0.332 | 0.304 (174/572) |
| 0.8 | 0.698 (155/222) | 25.3 | 0.208 | 0.365 (155/425) |
| 0.9 | 0.405 (90/222) | 13.8 | 0.079 | 0.404 (90/223) |
| 0.95 | 0.176 (39/222) | 7.6 | 0.0203 | 0.39 (39/100) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.585 (38/65) | 195 | 1.13 | 0.0848 (38/448) |
| 0.05 | 0.615 (40/65) | 177 | 1.07 | 0.0964 (40/415) |
| 0.1 | 0.677 (44/65) | 159 | 1.04 | 0.114 (44/386) |
| 0.2 | 0.785 (51/65) | 134 | 0.969 | 0.148 (51/344) |
| 0.3 | 0.815 (53/65) | 110 | 0.888 | 0.175 (53/302) |
| 0.4 | 0.846 (55/65) | 94.5 | 0.816 | 0.201 (55/273) |
| 0.5 | 0.831 (54/65) | 74.2 | 0.745 | 0.229 (54/236) |
| 0.6 | 0.8 (52/65) | 56.2 | 0.653 | 0.26 (52/200) |
| 0.7 | 0.754 (49/65) | 44.5 | 0.531 | 0.295 (49/166) |
| 0.8 | 0.723 (47/65) | 27.3 | 0.337 | 0.392 (47/120) |
| 0.9 | 0.354 (23/65) | 10.2 | 0.112 | 0.469 (23/49) |
| 0.95 | 0.0923 (6/65) | 2.34 | 0.0306 | 0.5 (6/12) |

### kitchen_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.865 (45/52) | 228 | 1.33 | 0.0922 (45/488) |
| 0.05 | 0.904 (47/52) | 194 | 1.15 | 0.111 (47/422) |
| 0.1 | 0.942 (49/52) | 169 | 0.978 | 0.132 (49/372) |
| 0.2 | 0.962 (50/52) | 128 | 0.86 | 0.163 (50/307) |
| 0.3 | 0.981 (51/52) | 110 | 0.763 | 0.187 (51/273) |
| 0.4 | 1 (52/52) | 92.3 | 0.677 | 0.216 (52/241) |
| 0.5 | 0.923 (48/52) | 71.9 | 0.581 | 0.241 (48/199) |
| 0.6 | 0.885 (46/52) | 63.3 | 0.473 | 0.263 (46/175) |
| 0.7 | 0.731 (38/52) | 50.8 | 0.366 | 0.275 (38/138) |
| 0.8 | 0.538 (28/52) | 36 | 0.258 | 0.283 (28/99) |
| 0.9 | 0.231 (12/52) | 15.6 | 0.086 | 0.3 (12/40) |
| 0.95 | 0.0192 (1/52) | 7.82 | 0.0108 | 0.0833 (1/12) |

### room_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.941 (48/51) | 137 | 0.943 | 0.085 (48/565) |
| 0.05 | 0.941 (48/51) | 113 | 0.861 | 0.0986 (48/487) |
| 0.1 | 1 (51/51) | 94.1 | 0.778 | 0.12 (51/425) |
| 0.2 | 0.98 (50/51) | 68.6 | 0.633 | 0.15 (50/334) |
| 0.3 | 0.98 (50/51) | 57 | 0.519 | 0.176 (50/284) |
| 0.4 | 0.941 (48/51) | 43.9 | 0.405 | 0.21 (48/229) |
| 0.5 | 0.941 (48/51) | 37.1 | 0.316 | 0.242 (48/198) |
| 0.6 | 0.922 (47/51) | 28.3 | 0.228 | 0.296 (47/159) |
| 0.7 | 0.863 (44/51) | 20.3 | 0.158 | 0.358 (44/123) |
| 0.8 | 0.784 (40/51) | 14.4 | 0.0823 | 0.44 (40/91) |
| 0.9 | 0.529 (27/51) | 8.37 | 0.0316 | 0.5 (27/54) |
| 0.95 | 0.196 (10/51) | 2.79 | 0.0127 | 0.526 (10/19) |

### room_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.593 (32/54) | 95.7 | 1.09 | 0.102 (32/314) |
| 0.05 | 0.796 (43/54) | 82.6 | 1 | 0.154 (43/280) |
| 0.1 | 0.815 (44/54) | 71.7 | 0.926 | 0.173 (44/254) |
| 0.2 | 0.87 (47/54) | 64.5 | 0.809 | 0.203 (47/232) |
| 0.3 | 0.926 (50/54) | 55.1 | 0.745 | 0.237 (50/211) |
| 0.4 | 0.926 (50/54) | 53.6 | 0.681 | 0.25 (50/200) |
| 0.5 | 0.926 (50/54) | 48.6 | 0.532 | 0.281 (50/178) |
| 0.6 | 0.87 (47/54) | 44.2 | 0.457 | 0.292 (47/161) |
| 0.7 | 0.796 (43/54) | 41.3 | 0.383 | 0.297 (43/145) |
| 0.8 | 0.741 (40/54) | 33.3 | 0.234 | 0.348 (40/115) |
| 0.9 | 0.519 (28/54) | 25.4 | 0.117 | 0.35 (28/80) |
| 0.95 | 0.407 (22/54) | 21 | 0.0319 | 0.386 (22/57) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test405_20261201_133601_171580` | random | kitchen_mateus | 26 | 1/1 | 19.3, 29.3, 44.0, 54.3, 66.1, 77.3, 96.1, 108.8, 119.3, 129.9, 143.1, 158.5, 170.5, 181.0, 192.3, 202.4, 214.4, 227.6, 240.1, 263.6, 273.7, 302.9, 319.7, 329.8, 365.3, 388.1 |
| `test581_20261201_192539_385554` | walking | room_rodrigo | 23 | 1/1 | 5.3, 17.1, 30.3, 41.1, 54.5, 68.0, 81.9, 94.6, 107.3, 122.9, 137.3, 151.5, 164.9, 177.4, 189.7, 203.1, 215.1, 227.6, 240.1, 254.2, 268.4, 280.6, 293.1 |
| `test793_20261202_155618_945663` | chores | kitchen_mateus | 17 | 1/1 | 20.5, 42.5, 60.1, 70.1, 82.6, 97.7, 110.7, 120.8, 139.0, 151.7, 183.9, 196.1, 206.2, 218.0, 237.9, 257.3, 289.5 |
| `test227_20261124_183834_557085` | random | academy_3 | 16 | 1/1 | 72.5, 93.4, 131.3, 160.9, 224.2, 234.3, 254.2, 272.0, 303.4, 334.1, 415.5, 430.1, 561.2, 586.1, 626.2, 694.1 |
| `test584_20261201_194810_618802` | chores | room_rodrigo | 13 | 1/1 | 5.3, 20.2, 56.0, 70.4, 102.8, 117.7, 137.3, 176.0, 193.3, 215.8, 231.4, 258.8, 272.7 |
| `test580_20261201_191841_067420` | walking | room_rodrigo | 12 | 1/1 | 19.7, 29.8, 80.0, 99.7, 125.1, 149.8, 168.3, 193.7, 219.2, 233.6, 266.0, 292.9 |
| `test900_20261206_160627_316009` | walking | room_hugo | 12 | 1/1 | 55.5, 82.1, 101.6, 118.6, 135.7, 153.2, 176.0, 217.5, 228.8, 243.4, 265.0, 297.9 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 10 | 1/1 | 14.2, 50.0, 62.7, 136.6, 202.1, 252.3, 386.5, 428.9, 447.2, 480.8 |
| `test228_20261124_185154_299126` | random | academy_3 | 9 | 1/1 | 5.6, 36.3, 83.3, 103.0, 128.7, 321.4, 379.0, 496.6, 633.2 |
| `test278_20261125_165916_864906` | chores | academy_3 | 9 | 1/1 | 14.0, 27.7, 45.7, 59.1, 80.2, 96.8, 123.7, 137.1, 160.4 |
| `test955_20261206_175417_117086` | random | room_hugo | 9 | 1/1 | 29.8, 66.1, 89.6, 99.7, 123.7, 134.0, 146.2, 514.9, 624.3 |
| `test226_20261124_183126_155659` | random | academy_3 | 8 | 1/1 | 8.7, 121.3, 142.9, 183.2, 200.0, 215.1, 257.3, 268.6 |
| `test964_20261210_205358_026159` | random | room_rodrigo | 8 | 1/1 | 11.6, 237.9, 283.3, 664.6, 1539.9, 1597.5, 1611.7, 1811.1 |
| `test223_20261122_171113_786310` | chores | room_hugo | 6 | 1/1 | 65.6, 206.0, 217.0, 235.7, 248.5, 279.9 |
| `test230_20261124_190919_746289` | walking | academy_3 | 6 | 1/1 | 30.5, 70.1, 166.6, 204.1, 229.5, 246.5 |
| `test901_20261206_161200_322628` | walking | room_hugo | 6 | 1/1 | 39.7, 154.4, 191.6, 218.7, 272.9, 286.4 |
| `test903_20261206_164108_499882` | random | room_hugo | 6 | 1/1 | 18.5, 230.0, 245.1, 272.2, 282.3, 578.9 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 5 | 1/1 | 266.2, 311.1, 395.1, 443.3, 765.5 |
| `test477_20261201_152110_802749` | walking | kitchen_mateus | 5 | 1/1 | 114.3, 169.5, 208.4, 289.0, 489.2 |
| `test224_20261122_172340_777847` | random | room_hugo | 4 | 1/1 | 29.6, 56.5, 352.4, 734.2 |

180 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.841 (37/44) | 24 | {'bend_pickup': 4, 'crouch_kneel': 4, 'door_pass': 2, 'door_slam': 2, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 7, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 2, 'lie_down_fast': 5, 'lying': 0, 'pet': 1, 'random': 17, 'sedentary_activity': 1, 'sit_abrupt': 6, 'stand_up_fast': 2, 'standing': 0, 'stumble_recovered': 6, 'vigorous': 0, 'walking': 12} | 0.429 | n/a |
| fold 2/5 | 0 | 0.7 | 0.711 (32/45) | 28.6 | {'bend_pickup': 2, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 4, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'pet': 0, 'random': 20, 'sedentary_activity': 0, 'sit_abrupt': 10, 'sitting': 0, 'stand_up_fast': 2, 'standing': 0, 'stumble_recovered': 7, 'vigorous': 0, 'walking': 17} | 0.367 | n/a |
| fold 3/5 | 0 | 0.7 | 0.795 (35/44) | 29.5 | {'bend_pickup': 2, 'chores': 9, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 2, 'lie_down_fast': 7, 'random': 16, 'sedentary_activity': 1, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 5, 'standing': 0, 'stumble_recovered': 8, 'vigorous': 0, 'walking': 12} | 0.342 | n/a |
| fold 4/5 | 0 | 0.7 | 0.795 (35/44) | 81.6 | {'bend_pickup': 1, 'chores': 39, 'crouch_kneel': 3, 'door_pass': 3, 'door_slam': 1, 'drop_object': 1, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'lying': 0, 'random': 41, 'sedentary_activity': 1, 'sit_abrupt': 7, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 5, 'vigorous': 0, 'walking': 23} | 0.152 | n/a |
| fold 5/5 | 0 | 0.7 | 0.778 (35/45) | 14.7 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 5, 'lying': 0, 'pet': 0, 'random': 15, 'sit_abrupt': 8, 'sitting': 3, 'stand_up_fast': 4, 'standing': 0, 'stumble_recovered': 4, 'walking': 0} | 0.501 | n/a |
