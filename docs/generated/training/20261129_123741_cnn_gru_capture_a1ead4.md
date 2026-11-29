# Training run `20261129_123741_cnn_gru_capture_a1ead4`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 268 captures, 98 fall events
- Rooms: sala_hugo, academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.95 ms; train throughput: 7.98e+03 windows/s

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.663 (195/294) | 19.1 over 2.51 h (7.53 h summed over seeds) | 0.492 ± 0.0788 | 1.69 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.527 (155/294) | 339 | 1.64 | 0.0399 (155/3887) |
| 0.05 | 0.609 (179/294) | 146 | 0.831 | 0.0958 (179/1868) |
| 0.1 | 0.636 (187/294) | 95.7 | 0.594 | 0.142 (187/1314) |
| 0.2 | 0.65 (191/294) | 66.7 | 0.434 | 0.194 (191/986) |
| 0.3 | 0.663 (195/294) | 55.8 | 0.362 | 0.227 (195/860) |
| 0.4 | 0.653 (192/294) | 45.7 | 0.305 | 0.259 (192/741) |
| 0.5 | 0.656 (193/294) | 37.4 | 0.265 | 0.294 (193/656) |
| 0.6 | 0.677 (199/294) | 30.8 | 0.241 | 0.339 (199/587) |
| 0.7 | 0.67 (197/294) | 25.2 | 0.204 | 0.38 (197/518) |
| 0.8 | 0.663 (195/294) | 19.1 | 0.138 | 0.457 (195/427) |
| 0.9 | 0.534 (157/294) | 10.2 | 0.0702 | 0.553 (157/284) |
| 0.95 | 0.367 (108/294) | 4.91 | 0.0373 | 0.655 (108/165) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.563 (single models: 0.492).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.51 (50/98) | 354 | 1.68 | 0.0373 (50/1341) |
| 0.05 | 0.612 (60/98) | 156 | 0.928 | 0.0901 (60/666) |
| 0.1 | 0.653 (64/98) | 108 | 0.651 | 0.131 (64/489) |
| 0.2 | 0.684 (67/98) | 81.3 | 0.539 | 0.168 (67/398) |
| 0.3 | 0.745 (73/98) | 54.6 | 0.421 | 0.239 (73/305) |
| 0.4 | 0.684 (67/98) | 35.5 | 0.296 | 0.298 (67/225) |
| 0.5 | 0.694 (68/98) | 25.9 | 0.224 | 0.376 (68/181) |
| 0.6 | 0.673 (66/98) | 17.9 | 0.132 | 0.482 (66/137) |
| 0.7 | 0.612 (60/98) | 11.2 | 0.0789 | 0.583 (60/103) |
| 0.8 | 0.541 (53/98) | 6.37 | 0.0329 | 0.707 (53/75) |
| 0.9 | 0.418 (41/98) | 3.19 | 0.00658 | 0.804 (41/51) |
| 0.95 | 0.214 (21/98) | 1.2 | 0.00658 | 0.84 (21/25) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.571 (84/147) | 338 | 1.66 | 0.0497 (84/1691) |
| 0.05 | 0.599 (88/147) | 182 | 0.75 | 0.0938 (88/938) |
| 0.1 | 0.599 (88/147) | 116 | 0.458 | 0.139 (88/632) |
| 0.2 | 0.592 (87/147) | 74.7 | 0.317 | 0.196 (87/444) |
| 0.3 | 0.605 (89/147) | 60.4 | 0.25 | 0.234 (89/381) |
| 0.4 | 0.592 (87/147) | 47.8 | 0.217 | 0.269 (87/323) |
| 0.5 | 0.578 (85/147) | 39.5 | 0.167 | 0.299 (85/284) |
| 0.6 | 0.612 (90/147) | 31.3 | 0.142 | 0.363 (90/248) |
| 0.7 | 0.626 (92/147) | 26.1 | 0.117 | 0.413 (92/223) |
| 0.8 | 0.646 (95/147) | 19.8 | 0.075 | 0.495 (95/192) |
| 0.9 | 0.633 (93/147) | 11.3 | 0.05 | 0.616 (93/151) |
| 0.95 | 0.51 (75/147) | 4.67 | 0.0167 | 0.798 (75/94) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.551 (27/49) | 355 | 1.75 | 0.0458 (27/589) |
| 0.05 | 0.612 (30/49) | 195 | 0.8 | 0.0893 (30/336) |
| 0.1 | 0.612 (30/49) | 132 | 0.5 | 0.126 (30/238) |
| 0.2 | 0.612 (30/49) | 93.9 | 0.425 | 0.162 (30/185) |
| 0.3 | 0.694 (34/49) | 57.7 | 0.225 | 0.26 (34/131) |
| 0.4 | 0.612 (30/49) | 32.9 | 0.175 | 0.337 (30/89) |
| 0.5 | 0.612 (30/49) | 23.1 | 0.125 | 0.417 (30/72) |
| 0.6 | 0.653 (32/49) | 13.2 | 0.075 | 0.582 (32/55) |
| 0.7 | 0.592 (29/49) | 9.06 | 0.025 | 0.674 (29/43) |
| 0.8 | 0.531 (26/49) | 6.59 | 0 | 0.765 (26/34) |
| 0.9 | 0.531 (26/49) | 4.94 | 0 | 0.812 (26/32) |
| 0.95 | 0.388 (19/49) | 1.65 | 0 | 0.905 (19/21) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.483 (71/147) | 341 | 1.64 | 0.0323 (71/2196) |
| 0.05 | 0.619 (91/147) | 113 | 0.86 | 0.0978 (91/930) |
| 0.1 | 0.673 (99/147) | 76.9 | 0.643 | 0.145 (99/682) |
| 0.2 | 0.707 (104/147) | 59.2 | 0.476 | 0.192 (104/542) |
| 0.3 | 0.721 (106/147) | 51.4 | 0.402 | 0.221 (106/479) |
| 0.4 | 0.714 (105/147) | 43.7 | 0.336 | 0.251 (105/418) |
| 0.5 | 0.735 (108/147) | 35.5 | 0.301 | 0.29 (108/372) |
| 0.6 | 0.741 (109/147) | 30.3 | 0.277 | 0.322 (109/339) |
| 0.7 | 0.714 (105/147) | 24.4 | 0.235 | 0.356 (105/295) |
| 0.8 | 0.68 (100/147) | 18.5 | 0.161 | 0.426 (100/235) |
| 0.9 | 0.435 (64/147) | 9.26 | 0.0774 | 0.481 (64/133) |
| 0.95 | 0.224 (33/147) | 5.14 | 0.0446 | 0.465 (33/71) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (23/49) | 353 | 1.66 | 0.0306 (23/752) |
| 0.05 | 0.612 (30/49) | 119 | 0.973 | 0.0909 (30/330) |
| 0.1 | 0.694 (34/49) | 86.4 | 0.705 | 0.135 (34/251) |
| 0.2 | 0.755 (37/49) | 69.4 | 0.58 | 0.174 (37/213) |
| 0.3 | 0.796 (39/49) | 51.7 | 0.491 | 0.224 (39/174) |
| 0.4 | 0.755 (37/49) | 37.8 | 0.339 | 0.272 (37/136) |
| 0.5 | 0.776 (38/49) | 28.5 | 0.259 | 0.349 (38/109) |
| 0.6 | 0.694 (34/49) | 22.4 | 0.152 | 0.415 (34/82) |
| 0.7 | 0.633 (31/49) | 13.1 | 0.0982 | 0.517 (31/60) |
| 0.8 | 0.551 (27/49) | 6.17 | 0.0446 | 0.659 (27/41) |
| 0.9 | 0.306 (15/49) | 1.54 | 0.00893 | 0.789 (15/19) |
| 0.95 | 0.0408 (2/49) | 0.772 | 0.00893 | 0.5 (2/4) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test224_20261122_172340_777847` | random | sala_hugo | 21 | 3/3 | 24.6 ×3, 56.6 ×2, 82.6 ×2, 83.8, 310.1, 351.2, 352.4, 387.2 ×2, 503.1, 597.7 ×2, 662.2, 664.6 ×2, 685.1 ×2 |
| `test278_20261125_165916_864906` | chores | academy_3 | 21 | 3/3 | 7.9 ×2, 26.2 ×3, 37.7 ×3, 49.0, 64.6, 80.8 ×2, 95.5 ×3, 118.4, 119.6, 134.1 ×3, 150.8 |
| `test228_20261124_185154_299126` | random | academy_3 | 20 | 3/3 | 21.2, 28.9, 48.8, 58.9, 128.5 ×3, 140.7, 301.5, 331.7, 344.9, 364.6, 377.8, 446.5, 505.5 ×3, 613.7, 626.0, 632.5 |
| `test220_20261122_152816_571072` | random | sala_hugo | 18 | 3/3 | 5.3, 6.5, 42.1, 52.1, 172.6, 175.3 ×2, 191.3, 195.9, 197.1, 207.7, 217.7, 228.5, 306.1, 357.4, 383.8 ×2, 675.2 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 12 | 3/3 | 78.8, 80.0, 93.4, 108.8, 113.6, 134.9, 156.5, 161.1, 167.1, 170.9, 177.1 ×2 |
| `test230_20261124_190919_746289` | walking | academy_3 | 10 | 3/3 | 5.6, 29.8, 55.9 ×2, 71.1, 127.3, 145.7 ×2, 223.6 ×2 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 7 | 2/3 | 39.7, 50.5, 60.5, 82.5 ×2, 158.5, 246.3 |
| `test227_20261124_183834_557085` | random | academy_3 | 7 | 1/3 | 43.5, 102.5, 135.4, 437.8, 448.9, 530.9, 697.3 |
| `test207_20261122_124504_680940` | random | sala_hugo | 6 | 2/3 | 35.1, 40.4, 101.1, 193.7, 219.2, 230.5 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 4 | 3/3 | 11.3, 69.2, 87.4, 100.1 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 4 | 2/3 | 10.6 ×2, 114.1, 286.6 |
| `test226_20261124_183126_155659` | random | academy_3 | 4 | 1/3 | 20.0, 259.3, 283.7, 299.3 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 3 | 3/3 | 7.4 ×3 |
| `test119_20261121_194559_997632` | lie_down_fast | sala_hugo | 3 | 3/3 | 7.3 ×3 |
| `test129_20261122_103708_215117` | sit_abrupt | sala_hugo | 3 | 3/3 | 7.6 ×3 |
| `test175_20261122_113159_274478` | door_slam | sala_hugo | 3 | 3/3 | 7.1 ×3 |
| `test229_20261124_190609_733316` | random | academy_3 | 3 | 2/3 | 94.6, 115.0, 116.2 |
| `test275_20261125_165217_253153` | fall_recovered | academy_3 | 3 | 2/3 | 6.1, 29.3 ×2 |
| `test277_20261125_165552_470082` | chores | academy_3 | 3 | 2/3 | 17.3, 69.7 ×2 |
| `test56_20261121_181414_099762` | fall_forward | sala_hugo | 3 | 3/3 | 8.0 ×3 |

58 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test220_20261122_152816_571072` | random | sala_hugo | 6 | 5.3, 16.4 ×5, 39.9, 51.4, 172.6 ×4, 175.7, 178.6, 199.5, 213.9, 218.0, 228.2 ×2, 305.5 ×2, 353.7 ×3, 356.9 ×2, 363.9, 381.4 ×2, 383.8 |
| `test224_20261122_172340_777847` | random | sala_hugo | 6 | 24.8, 31.7, 56.7 ×4, 58.9, 82.6, 134.2 ×2, 182.7, 184.6, 359.1, 385.7, 388.4 ×2, 500.8 ×2, 502.9 ×3, 685.1 ×2 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 4 | 9.2, 60.3, 92.5 ×2, 100.1 ×2, 108.8, 121.5, 127.3, 134.9, 136.6, 141.5 ×2, 146.0, 152.0, 160.9, 173.6, 176.9, 179.8 ×2 |
| `test227_20261124_183834_557085` | random | academy_3 | 6 | 21.4, 42.1, 44.9, 144.2 ×2, 175.7, 212.9, 383.1, 384.8, 417.4, 442.9, 456.3, 502.1, 586.4 ×3, 653.1, 716.2 |
| `test278_20261125_165916_864906` | chores | academy_3 | 6 | 7.9 ×4, 26.9, 37.7, 47.3, 69.9 ×2, 79.5 ×2, 84.1, 96.5 ×2, 127.5, 153.2 ×2 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 4 | 46.4, 56.0 ×2, 65.6 ×2, 68.2, 69.4, 81.2, 86.2, 87.7, 95.1 ×2 |
| `test226_20261124_183126_155659` | random | academy_3 | 6 | 5.1, 8.7, 20.5, 26.5, 28.1, 90.8, 106.9, 149.6, 260.5, 284.7 ×2 |
| `test230_20261124_190919_746289` | walking | academy_3 | 3 | 5.5 ×2, 67.7, 81.4 ×2, 146.0, 151.7, 212.0, 239.9 ×2, 299.1 |
| `test277_20261125_165552_470082` | chores | academy_3 | 5 | 9.8 ×2, 21.9, 32.2, 45.7, 60.8, 68.2, 71.3, 85.5, 105.4 |
| `test207_20261122_124504_680940` | random | sala_hugo | 3 | 33.9, 83.8, 145.3, 169.7, 171.7, 195.2, 197.3, 206.5, 239.1 |
| `test231_20261124_191527_935850` | walking | academy_3 | 2 | 21.7, 30.5, 120.8, 143.8, 186.5, 276.8, 284.0, 286.1, 291.7 |
| `test30_20261118_175332_499564` | fall_backward | academy_3 | 8 | 7.5 ×8 |
| `test16_20261118_172302_518072` | fall_from_chair | academy_3 | 7 | 6.8 ×7 |
| `test228_20261124_185154_299126` | random | academy_3 | 3 | 50.7, 102.8, 130.4, 387.7, 390.8, 447.9, 634.4 |
| `test275_20261125_165217_253153` | fall_recovered | academy_3 | 4 | 5.3 ×3, 26.7, 28.7 ×2, 30.1 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 1 | 20.5, 45.2, 49.7, 150.1, 234.5, 236.5 |
| `test274_20261125_165121_747908` | fall_recovered | academy_3 | 6 | 13.5 ×6 |
| `test57_20261121_181511_544289` | fall_forward | sala_hugo | 6 | 8.5 ×6 |
| `test62_20261121_182204_837552` | fall_backward | sala_hugo | 4 | 5.1 ×2, 6.5, 13.5 ×3 |
| `test82_20261121_183839_914213` | fall_side_right | sala_hugo | 5 | 5.6, 13.2 ×5 |

98 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.85 (17/20) | 25.9 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 13, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.575 | n/a |
| fold 1/5 | 1 | 0.8 | 0.85 (17/20) | 15.9 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 7, 'sedentary_activity': 1, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.464 | n/a |
| fold 1/5 | 2 | 0.8 | 0.8 (16/20) | 5.97 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.533 | n/a |
| fold 2/5 | 0 | 0.8 | 0.75 (15/20) | 22.2 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 7, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 4} | 0.564 | n/a |
| fold 2/5 | 1 | 0.8 | 0.65 (13/20) | 16.2 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 2, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 8} | 0.595 | n/a |
| fold 2/5 | 2 | 0.8 | 0.75 (15/20) | 8.08 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 4} | 0.677 | n/a |
| fold 3/5 | 0 | 0.8 | 0.8 (16/20) | 21.9 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 2, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 4, 'sedentary_activity': 1, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.445 | n/a |
| fold 3/5 | 1 | 0.8 | 0.4 (8/20) | 1.99 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.462 | n/a |
| fold 3/5 | 2 | 0.8 | 0.7 (14/20) | 13.9 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 5} | 0.504 | n/a |
| fold 4/5 | 0 | 0.8 | 0.526 (10/19) | 7.91 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'lie_down_fast': 2, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.417 | n/a |
| fold 4/5 | 1 | 0.8 | 0.632 (12/19) | 35.6 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 3, 'drop_object': 0, 'empty_adjacent_activity': 1, 'fall_backward': 1, 'fall_forward': 1, 'fall_from_chair': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 3, 'random': 17, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0} | 0.47 | n/a |
| fold 4/5 | 2 | 0.8 | 0.421 (8/19) | 5.93 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 1, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.403 | n/a |
| fold 5/5 | 0 | 0.8 | 0.526 (10/19) | 29.8 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 8, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.391 | n/a |
| fold 5/5 | 1 | 0.8 | 0.474 (9/19) | 21.8 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 4, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.464 | n/a |
| fold 5/5 | 2 | 0.8 | 0.789 (15/19) | 53.6 | {'bend_pickup': 0, 'chores': 10, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 1, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 4, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 9, 'sit_abrupt': 2, 'sitting': 1, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 7} | 0.42 | n/a |
