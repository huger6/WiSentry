# Training run `20261129_143328_cnn_gru_capture_a1ead4`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 268 captures, 98 fall events
- Rooms: sala_hugo, academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.45 ms; train throughput: 1.89e+04 windows/s

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.684 (201/294) | 25.8 over 2.51 h (7.53 h summed over seeds) | 0.512 ± 0.084 | 1.77 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.517 (152/294) | 344 | 1.65 | 0.0387 (152/3925) |
| 0.05 | 0.616 (181/294) | 166 | 0.932 | 0.0869 (181/2083) |
| 0.1 | 0.653 (192/294) | 121 | 0.678 | 0.122 (192/1570) |
| 0.2 | 0.673 (198/294) | 89 | 0.52 | 0.162 (198/1223) |
| 0.3 | 0.704 (207/294) | 76.6 | 0.445 | 0.191 (207/1086) |
| 0.4 | 0.687 (202/294) | 65.5 | 0.395 | 0.209 (202/967) |
| 0.5 | 0.694 (204/294) | 57 | 0.36 | 0.233 (204/875) |
| 0.6 | 0.711 (209/294) | 49.3 | 0.318 | 0.265 (209/790) |
| 0.7 | 0.714 (210/294) | 38.5 | 0.261 | 0.314 (210/669) |
| 0.8 | 0.684 (201/294) | 25.8 | 0.211 | 0.376 (201/535) |
| 0.9 | 0.65 (191/294) | 14.2 | 0.132 | 0.5 (191/382) |
| 0.95 | 0.469 (138/294) | 3.59 | 0.0482 | 0.711 (138/194) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.589 (single models: 0.512).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.49 (48/98) | 357 | 1.68 | 0.0356 (48/1348) |
| 0.05 | 0.561 (55/98) | 182 | 1.03 | 0.0725 (55/759) |
| 0.1 | 0.643 (63/98) | 138 | 0.809 | 0.106 (63/594) |
| 0.2 | 0.684 (67/98) | 103 | 0.586 | 0.144 (67/465) |
| 0.3 | 0.755 (74/98) | 76.5 | 0.526 | 0.192 (74/385) |
| 0.4 | 0.806 (79/98) | 56.6 | 0.382 | 0.26 (79/304) |
| 0.5 | 0.755 (74/98) | 45 | 0.303 | 0.291 (74/254) |
| 0.6 | 0.745 (73/98) | 29.1 | 0.224 | 0.378 (73/193) |
| 0.7 | 0.612 (60/98) | 19.1 | 0.151 | 0.426 (60/141) |
| 0.8 | 0.612 (60/98) | 10.8 | 0.0987 | 0.561 (60/107) |
| 0.9 | 0.52 (51/98) | 1.99 | 0.0329 | 0.81 (51/63) |
| 0.95 | 0.316 (31/98) | 0 | 0 | 1 (31/31) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.551 (81/147) | 349 | 1.73 | 0.0466 (81/1739) |
| 0.05 | 0.605 (89/147) | 192 | 0.883 | 0.0886 (89/1004) |
| 0.1 | 0.605 (89/147) | 137 | 0.575 | 0.12 (89/739) |
| 0.2 | 0.605 (89/147) | 97.2 | 0.433 | 0.159 (89/558) |
| 0.3 | 0.639 (94/147) | 82.6 | 0.383 | 0.19 (94/494) |
| 0.4 | 0.612 (90/147) | 70.6 | 0.35 | 0.205 (90/439) |
| 0.5 | 0.633 (93/147) | 59.6 | 0.308 | 0.24 (93/387) |
| 0.6 | 0.653 (96/147) | 51.6 | 0.292 | 0.271 (96/354) |
| 0.7 | 0.673 (99/147) | 39.3 | 0.217 | 0.337 (99/294) |
| 0.8 | 0.667 (98/147) | 25 | 0.175 | 0.419 (98/234) |
| 0.9 | 0.66 (97/147) | 15.4 | 0.108 | 0.542 (97/179) |
| 0.95 | 0.592 (87/147) | 4.67 | 0.0333 | 0.77 (87/113) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.51 (25/49) | 354 | 1.75 | 0.0425 (25/588) |
| 0.05 | 0.571 (28/49) | 203 | 0.925 | 0.0784 (28/357) |
| 0.1 | 0.612 (30/49) | 153 | 0.625 | 0.11 (30/273) |
| 0.2 | 0.592 (29/49) | 111 | 0.4 | 0.139 (29/208) |
| 0.3 | 0.694 (34/49) | 79.9 | 0.375 | 0.205 (34/166) |
| 0.4 | 0.714 (35/49) | 60.1 | 0.325 | 0.259 (35/135) |
| 0.5 | 0.694 (34/49) | 46.1 | 0.3 | 0.301 (34/113) |
| 0.6 | 0.714 (35/49) | 28.8 | 0.225 | 0.407 (35/86) |
| 0.7 | 0.592 (29/49) | 21.4 | 0.125 | 0.446 (29/65) |
| 0.8 | 0.592 (29/49) | 11.5 | 0.125 | 0.58 (29/50) |
| 0.9 | 0.551 (27/49) | 2.47 | 0.025 | 0.871 (27/31) |
| 0.95 | 0.469 (23/49) | 0 | 0 | 1 (23/23) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.483 (71/147) | 339 | 1.62 | 0.0325 (71/2186) |
| 0.05 | 0.626 (92/147) | 142 | 0.949 | 0.0853 (92/1079) |
| 0.1 | 0.701 (103/147) | 105 | 0.714 | 0.124 (103/831) |
| 0.2 | 0.741 (109/147) | 81.3 | 0.551 | 0.164 (109/665) |
| 0.3 | 0.769 (113/147) | 71 | 0.467 | 0.191 (113/592) |
| 0.4 | 0.762 (112/147) | 60.7 | 0.411 | 0.212 (112/528) |
| 0.5 | 0.755 (111/147) | 54.5 | 0.378 | 0.227 (111/488) |
| 0.6 | 0.769 (113/147) | 47.1 | 0.327 | 0.259 (113/436) |
| 0.7 | 0.755 (111/147) | 37.8 | 0.277 | 0.296 (111/375) |
| 0.8 | 0.701 (103/147) | 26.5 | 0.223 | 0.342 (103/301) |
| 0.9 | 0.639 (94/147) | 13.1 | 0.14 | 0.463 (94/203) |
| 0.95 | 0.347 (51/147) | 2.57 | 0.0536 | 0.63 (51/81) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (23/49) | 359 | 1.66 | 0.0303 (23/760) |
| 0.05 | 0.551 (27/49) | 161 | 1.07 | 0.0672 (27/402) |
| 0.1 | 0.673 (33/49) | 123 | 0.875 | 0.103 (33/321) |
| 0.2 | 0.776 (38/49) | 94.9 | 0.652 | 0.148 (38/257) |
| 0.3 | 0.816 (40/49) | 73.3 | 0.58 | 0.183 (40/219) |
| 0.4 | 0.898 (44/49) | 53.2 | 0.402 | 0.26 (44/169) |
| 0.5 | 0.816 (40/49) | 44 | 0.304 | 0.284 (40/141) |
| 0.6 | 0.776 (38/49) | 29.3 | 0.223 | 0.355 (38/107) |
| 0.7 | 0.633 (31/49) | 17 | 0.161 | 0.408 (31/76) |
| 0.8 | 0.633 (31/49) | 10 | 0.0893 | 0.544 (31/57) |
| 0.9 | 0.49 (24/49) | 1.54 | 0.0357 | 0.75 (24/32) |
| 0.95 | 0.163 (8/49) | 0 | 0 | 1 (8/8) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test228_20261124_185154_299126` | random | academy_3 | 29 | 3/3 | 16.4, 29.1, 35.8 ×2, 46.4, 47.6, 72.1 ×2, 90.3, 103.5, 127.3 ×3, 140.9 ×2, 301.5, 357.8 ×3, 377.6, 443.5 ×3, 505.1 ×3, 625.3, 626.7 ×2 |
| `test220_20261122_152816_571072` | random | sala_hugo | 25 | 3/3 | 5.3, 6.5, 39.7 ×2, 50.9, 172.4, 175.4 ×2, 182.5, 191.1, 206.7, 217.5, 228.5, 283.0, 293.1, 309.2, 353.8 ×2, 377.6, 381.4, 537.4, 675.1 ×2, 837.2, 892.4 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 23 | 3/3 | 20.9, 32.2, 36.1, 39.7, 42.3, 50.0, 54.5, 60.1, 74.5, 82.3 ×2, 98.2, 117.7, 129.2, 158.2 ×2, 168.5, 174.3, 206.9, 223.7, 230.2, 234.3, 240.3 |
| `test224_20261122_172340_777847` | random | sala_hugo | 16 | 3/3 | 24.5, 31.5, 56.7 ×2, 79.7, 83.1 ×2, 182.5, 270.5, 310.1, 350.5, 503.8, 597.9, 599.6, 664.6, 689.6 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 14 | 3/3 | 78.5 ×2, 92.6 ×2, 96.5, 141.2 ×2, 152.2, 159.9, 161.1, 166.4, 170.9 ×2, 177.2 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 13 | 3/3 | 10.5 ×3, 85.5, 106.6, 108.5, 113.8, 118.3 ×2, 128.2, 197.6, 217.5, 286.1 |
| `test278_20261125_165916_864906` | chores | academy_3 | 13 | 2/3 | 8.0, 13.0, 26.6 ×2, 37.7, 45.9, 65.6, 79.7, 95.5 ×2, 127.3, 133.7, 158.7 |
| `test226_20261124_183126_155659` | random | academy_3 | 11 | 3/3 | 8.5 ×2, 20.0, 144.8, 179.3, 214.6, 258.9 ×2, 268.9, 284.3 ×2 |
| `test207_20261122_124504_680940` | random | sala_hugo | 10 | 2/3 | 6.5, 33.2, 40.6, 100.9, 169.5, 191.3, 193.7, 208.9, 219.9, 223.7 |
| `test227_20261124_183834_557085` | random | academy_3 | 10 | 3/3 | 21.2, 38.5, 40.9, 135.4, 417.4, 459.2, 515.6, 554.5, 586.4, 697.5 |
| `test277_20261125_165552_470082` | chores | academy_3 | 8 | 3/3 | 9.9, 17.2 ×2, 32.5 ×2, 65.6, 68.5 ×2 |
| `test229_20261124_190609_733316` | random | academy_3 | 7 | 3/3 | 12.8, 48.8, 67.0, 91.7, 115.3 ×3 |
| `test230_20261124_190919_746289` | walking | academy_3 | 5 | 2/3 | 55.6 ×2, 212.0, 223.5, 261.2 |
| `test119_20261121_194559_997632` | lie_down_fast | sala_hugo | 4 | 3/3 | 6.9 ×3, 18.5 |
| `test129_20261122_103708_215117` | sit_abrupt | sala_hugo | 3 | 3/3 | 7.4 ×3 |
| `test132_20261122_103902_648382` | sit_abrupt | sala_hugo | 3 | 2/3 | 9.2 ×2, 20.0 |
| `test139_20261122_104453_541386` | stumble_recovered | sala_hugo | 3 | 3/3 | 6.9 ×3 |
| `test143_20261122_104723_622966` | stumble_recovered | sala_hugo | 3 | 3/3 | 6.1 ×2, 8.0 |
| `test261_20261125_163803_193793` | fall_forward | academy_3 | 3 | 3/3 | 5.3, 6.5 ×2 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 3 | 3/3 | 9.5 ×3 |

89 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.95 (19/20) | 39.8 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'drop_object': 0, 'empty_room': 1, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'pet': 0, 'random': 18, 'sedentary_activity': 1, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.476 | n/a |
| fold 1/5 | 1 | 0.8 | 0.75 (15/20) | 19.9 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 9, 'sedentary_activity': 1, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.511 | n/a |
| fold 1/5 | 2 | 0.8 | 0.9 (18/20) | 17.9 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 9, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.451 | n/a |
| fold 2/5 | 0 | 0.8 | 0.7 (14/20) | 16.2 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 2, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'walking': 6} | 0.655 | n/a |
| fold 2/5 | 1 | 0.8 | 0.55 (11/20) | 24.2 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 4, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 6, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'walking': 6} | 0.541 | n/a |
| fold 2/5 | 2 | 0.8 | 0.75 (15/20) | 14.1 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 2, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'random': 2, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'walking': 5} | 0.712 | n/a |
| fold 3/5 | 0 | 0.8 | 0.65 (13/20) | 17.9 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 2, 'fall_recovered': 1, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 2} | 0.509 | n/a |
| fold 3/5 | 1 | 0.8 | 0.7 (14/20) | 53.6 | {'bend_pickup': 1, 'chores': 8, 'crouch_kneel': 3, 'door_pass': 3, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 2, 'fall_recovered': 2, 'fall_side_left': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 7, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 4, 'vigorous': 0, 'walking': 12} | 0.484 | n/a |
| fold 3/5 | 2 | 0.8 | 0.8 (16/20) | 43.7 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 2, 'door_pass': 3, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 2, 'fall_recovered': 3, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 1, 'random': 2, 'sedentary_activity': 2, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 5, 'vigorous': 0, 'walking': 9} | 0.552 | n/a |
| fold 4/5 | 0 | 0.8 | 0.368 (7/19) | 3.95 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 1, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'lie_down_fast': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.419 | n/a |
| fold 4/5 | 1 | 0.8 | 0.789 (15/19) | 43.5 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 3, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_from_chair': 0, 'fall_recovered': 4, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 5, 'random': 22, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.523 | n/a |
| fold 4/5 | 2 | 0.8 | 0.579 (11/19) | 23.7 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_from_chair': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 1, 'random': 12, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.388 | n/a |
| fold 5/5 | 0 | 0.8 | 0.474 (9/19) | 3.97 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.482 | n/a |
| fold 5/5 | 1 | 0.8 | 0.789 (15/19) | 35.7 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 2, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 10, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.565 | n/a |
| fold 5/5 | 2 | 0.8 | 0.474 (9/19) | 27.8 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 4, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 3} | 0.416 | n/a |
