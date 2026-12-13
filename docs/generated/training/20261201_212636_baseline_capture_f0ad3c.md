# Training run `20261201_212636_baseline_capture_f0ad3c`

- Model: `baseline`; split: `capture`; seeds: [0]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 442 captures, 188 fall events
- Rooms: room_hugo, academy_3, kitchen_mateus, room_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.665 (125/188) | 35.7 over 3.92 h | 0.308 ± 0.0479 | 1.71 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.686 (129/188) | 210 | 1.26 | 0.0923 (129/1398) |
| 0.05 | 0.707 (133/188) | 185 | 1.13 | 0.106 (133/1254) |
| 0.1 | 0.729 (137/188) | 157 | 0.995 | 0.125 (137/1099) |
| 0.2 | 0.761 (143/188) | 119 | 0.833 | 0.16 (143/893) |
| 0.3 | 0.771 (145/188) | 98.6 | 0.698 | 0.187 (145/774) |
| 0.4 | 0.755 (142/188) | 81.8 | 0.599 | 0.211 (142/672) |
| 0.5 | 0.713 (134/188) | 64.7 | 0.518 | 0.234 (134/573) |
| 0.6 | 0.707 (133/188) | 52.3 | 0.392 | 0.275 (133/483) |
| 0.7 | 0.665 (125/188) | 35.7 | 0.284 | 0.334 (125/374) |
| 0.8 | 0.574 (108/188) | 23.7 | 0.194 | 0.391 (108/276) |
| 0.9 | 0.388 (73/188) | 9.18 | 0.0721 | 0.541 (73/135) |
| 0.95 | 0.181 (34/188) | 2.29 | 0.0225 | 0.642 (34/53) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.574 (27/47) | 226 | 1.35 | 0.0668 (27/404) |
| 0.05 | 0.638 (30/47) | 203 | 1.27 | 0.082 (30/366) |
| 0.1 | 0.681 (32/47) | 172 | 1.12 | 0.0997 (32/321) |
| 0.2 | 0.809 (38/47) | 129 | 0.9 | 0.15 (38/254) |
| 0.3 | 0.83 (39/47) | 102 | 0.8 | 0.183 (39/213) |
| 0.4 | 0.809 (38/47) | 85.7 | 0.75 | 0.203 (38/187) |
| 0.5 | 0.809 (38/47) | 65.9 | 0.65 | 0.242 (38/157) |
| 0.6 | 0.787 (37/47) | 50.2 | 0.5 | 0.289 (37/128) |
| 0.7 | 0.638 (30/47) | 32.9 | 0.325 | 0.333 (30/90) |
| 0.8 | 0.511 (24/47) | 21.4 | 0.15 | 0.4 (24/60) |
| 0.9 | 0.34 (16/47) | 6.59 | 0.075 | 0.593 (16/27) |
| 0.95 | 0.213 (10/47) | 1.65 | 0 | 0.833 (10/12) |

### kitchen_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.783 (36/46) | 270 | 1.51 | 0.0824 (36/437) |
| 0.05 | 0.87 (40/46) | 232 | 1.27 | 0.105 (40/380) |
| 0.1 | 0.935 (43/46) | 194 | 1.07 | 0.132 (43/326) |
| 0.2 | 0.935 (43/46) | 139 | 0.814 | 0.172 (43/250) |
| 0.3 | 0.935 (43/46) | 116 | 0.657 | 0.2 (43/215) |
| 0.4 | 0.891 (41/46) | 96.4 | 0.486 | 0.228 (41/180) |
| 0.5 | 0.804 (37/46) | 76.7 | 0.343 | 0.255 (37/145) |
| 0.6 | 0.804 (37/46) | 60.1 | 0.2 | 0.316 (37/117) |
| 0.7 | 0.717 (33/46) | 38.4 | 0.0857 | 0.402 (33/82) |
| 0.8 | 0.565 (26/46) | 24.9 | 0.0429 | 0.456 (26/57) |
| 0.9 | 0.239 (11/46) | 10.4 | 0.0143 | 0.478 (11/23) |
| 0.95 | 0.087 (4/46) | 1.04 | 0.0143 | 0.667 (4/6) |

### room_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.51 (25/49) | 162 | 1.07 | 0.0639 (25/391) |
| 0.05 | 0.51 (25/49) | 149 | 0.982 | 0.0687 (25/364) |
| 0.1 | 0.531 (26/49) | 129 | 0.902 | 0.0793 (26/328) |
| 0.2 | 0.612 (30/49) | 106 | 0.821 | 0.104 (30/289) |
| 0.3 | 0.653 (32/49) | 94.9 | 0.688 | 0.123 (32/260) |
| 0.4 | 0.714 (35/49) | 82.6 | 0.616 | 0.148 (35/236) |
| 0.5 | 0.735 (36/49) | 68.7 | 0.58 | 0.169 (36/213) |
| 0.6 | 0.776 (38/49) | 59.4 | 0.473 | 0.202 (38/188) |
| 0.7 | 0.837 (41/49) | 44.8 | 0.393 | 0.258 (41/159) |
| 0.8 | 0.878 (43/49) | 30.9 | 0.304 | 0.336 (43/128) |
| 0.9 | 0.755 (37/49) | 13.1 | 0.107 | 0.529 (37/70) |
| 0.95 | 0.327 (16/49) | 3.86 | 0.0357 | 0.593 (16/27) |

### room_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.891 (41/46) | 174 | n/a | 0.247 (41/166) |
| 0.05 | 0.826 (38/46) | 140 | n/a | 0.264 (38/144) |
| 0.1 | 0.783 (36/46) | 116 | n/a | 0.29 (36/124) |
| 0.2 | 0.696 (32/46) | 84.7 | n/a | 0.32 (32/100) |
| 0.3 | 0.674 (31/46) | 62.4 | n/a | 0.36 (31/86) |
| 0.4 | 0.609 (28/46) | 37.9 | n/a | 0.406 (28/69) |
| 0.5 | 0.5 (23/46) | 24.5 | n/a | 0.397 (23/58) |
| 0.6 | 0.457 (21/46) | 20.1 | n/a | 0.42 (21/50) |
| 0.7 | 0.457 (21/46) | 11.1 | n/a | 0.488 (21/43) |
| 0.8 | 0.326 (15/46) | 6.69 | n/a | 0.484 (15/31) |
| 0.9 | 0.196 (9/46) | 2.23 | n/a | 0.6 (9/15) |
| 0.95 | 0.087 (4/46) | 2.23 | n/a | 0.5 (4/8) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test402_20261201_121354_007415` | random | kitchen_mateus | 17 | 1/1 | 80.0, 96.3, 124.9, 139.0, 212.2, 233.1, 250.9, 267.2, 287.1, 311.1, 396.5, 501.7, 534.8, 566.2, 579.7, 618.3, 730.1 |
| `test218_20261122_151816_869563` | walking | room_hugo | 15 | 1/1 | 16.4, 26.5, 36.5, 50.7, 60.8, 82.4, 93.9, 104.0, 138.1, 156.3, 174.3, 227.6, 239.8, 260.9, 271.7 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 15 | 1/1 | 9.9, 24.1, 38.9, 63.2, 136.4, 202.1, 218.5, 262.1, 316.4, 343.3, 360.5, 370.6, 380.7, 392.7, 535.7 |
| `test220_20261122_152816_571072` | random | room_hugo | 12 | 1/1 | 6.5, 18.1, 42.3, 174.1, 211.7, 228.5, 279.2, 292.4, 302.5, 355.7, 365.8, 381.4 |
| `test217_20261122_151426_514936` | walking | room_hugo | 10 | 1/1 | 27.2, 39.7, 78.8, 99.2, 109.3, 128.9, 139.3, 149.8, 165.9, 177.9 |
| `test227_20261124_183834_557085` | random | academy_3 | 10 | 1/1 | 224.2, 235.5, 254.9, 269.6, 303.9, 464.0, 569.1, 583.3, 626.0, 695.3 |
| `test226_20261124_183126_155659` | random | academy_3 | 9 | 1/1 | 5.3, 43.0, 118.1, 141.7, 174.8, 199.5, 217.3, 256.9, 269.8 |
| `test228_20261124_185154_299126` | random | academy_3 | 9 | 1/1 | 5.3, 22.9, 32.9, 88.4, 101.1, 136.6, 345.2, 405.9, 496.6 |
| `test223_20261122_171113_786310` | chores | room_hugo | 8 | 1/1 | 13.7, 65.6, 109.3, 119.3, 208.4, 233.8, 245.3, 288.5 |
| `test207_20261122_124504_680940` | random | room_hugo | 6 | 1/1 | 54.5, 100.9, 152.7, 168.3, 188.9, 216.5 |
| `test224_20261122_172340_777847` | random | room_hugo | 5 | 1/1 | 56.5, 81.2, 155.6, 182.7, 735.2 |
| `test277_20261125_165552_470082` | chores | academy_3 | 4 | 1/1 | 10.6, 24.8, 53.3, 98.5 |
| `test278_20261125_165916_864906` | chores | academy_3 | 4 | 1/1 | 14.0, 25.3, 80.5, 103.5 |
| `test405_20261201_133601_171580` | random | kitchen_mateus | 4 | 1/1 | 140.0, 150.8, 263.6, 279.4 |
| `test229_20261124_190609_733316` | random | academy_3 | 3 | 1/1 | 38.2, 76.1, 113.8 |
| `test580_20261201_191841_067420` | walking | room_rodrigo | 3 | 1/1 | 58.9, 238.9, 298.1 |
| `test113_20261121_194226_505006` | lie_down_fast | room_hugo | 2 | 1/1 | 5.3, 17.8 |
| `test118_20261121_194528_345211` | lie_down_fast | room_hugo | 2 | 1/1 | 8.5, 19.0 |
| `test123_20261121_194954_372417` | sit_abrupt | room_hugo | 2 | 1/1 | 8.9, 19.0 |
| `test131_20261122_103824_511540` | sit_abrupt | room_hugo | 2 | 1/1 | 8.0, 18.1 |

103 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.763 (29/38) | 42 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 1, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 30, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 3} | 0.253 | n/a |
| fold 2/5 | 0 | 0.7 | 0.514 (19/37) | 12.8 | {'bend_pickup': 0, 'crouch_kneel': 3, 'door_pass': 2, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 2, 'fall_forward': 2, 'fall_recovered': 8, 'fall_side_left': 2, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'random': 9, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 2, 'walking': 1} | 0.373 | n/a |
| fold 3/5 | 0 | 0.7 | 0.595 (22/37) | 41.9 | {'bend_pickup': 1, 'chores': 8, 'crouch_kneel': 2, 'door_pass': 2, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 6, 'fall_side_left': 2, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 9, 'sedentary_activity': 0, 'sit_abrupt': 5, 'stand_up_fast': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 16} | 0.272 | n/a |
| fold 4/5 | 0 | 0.7 | 0.789 (30/38) | 59.8 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 4, 'fall_side_left': 1, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 4, 'lying': 0, 'random': 25, 'sit_abrupt': 5, 'sitting': 0, 'stand_up_fast': 0, 'standing': 2, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 12} | 0.285 | n/a |
| fold 5/5 | 0 | 0.7 | 0.658 (25/38) | 21.6 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 7, 'fall_side_left': 2, 'fall_side_right': 2, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'pet': 0, 'random': 17, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 2, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.357 | n/a |
