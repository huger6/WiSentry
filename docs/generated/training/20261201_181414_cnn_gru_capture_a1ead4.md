# Training run `20261201_181414_cnn_gru_capture_a1ead4`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 266 captures, 96 fall events
- Rooms: sala_hugo, academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.42 ms; train throughput: 3.84e+04 windows/s

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.549 (158/288) | 12.3 over 2.51 h (7.53 h summed over seeds) | 0.515 ± 0.143 | 1.61 |

Seed spread: models of the same fold differ by 0.0697 in fall recall, 2.38 false alarms per hour and 0.0311 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.497 (143/288) | 352 | 1.68 | 0.0357 (143/4001) |
| 0.05 | 0.66 (190/288) | 131 | 0.732 | 0.112 (190/1694) |
| 0.1 | 0.74 (213/288) | 79.5 | 0.502 | 0.185 (213/1149) |
| 0.2 | 0.733 (211/288) | 51.8 | 0.355 | 0.251 (211/840) |
| 0.3 | 0.729 (210/288) | 40.6 | 0.287 | 0.297 (210/707) |
| 0.4 | 0.701 (202/288) | 33.5 | 0.219 | 0.332 (202/609) |
| 0.5 | 0.684 (197/288) | 27.1 | 0.184 | 0.37 (197/532) |
| 0.6 | 0.656 (189/288) | 22 | 0.162 | 0.402 (189/470) |
| 0.7 | 0.635 (183/288) | 17.3 | 0.116 | 0.458 (183/400) |
| 0.8 | 0.549 (158/288) | 12.3 | 0.0789 | 0.508 (158/311) |
| 0.9 | 0.448 (129/288) | 5.44 | 0.0307 | 0.655 (129/197) |
| 0.95 | 0.351 (101/288) | 1.59 | 0.0132 | 0.835 (101/121) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.564 (single models: 0.515).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.5 (48/96) | 355 | 1.68 | 0.0358 (48/1341) |
| 0.05 | 0.667 (64/96) | 140 | 0.77 | 0.107 (64/597) |
| 0.1 | 0.74 (71/96) | 89.2 | 0.539 | 0.171 (71/416) |
| 0.2 | 0.792 (76/96) | 58.6 | 0.342 | 0.251 (76/303) |
| 0.3 | 0.802 (77/96) | 41.4 | 0.289 | 0.31 (77/248) |
| 0.4 | 0.792 (76/96) | 24.7 | 0.204 | 0.411 (76/185) |
| 0.5 | 0.698 (67/96) | 19.5 | 0.125 | 0.453 (67/148) |
| 0.6 | 0.594 (57/96) | 15.1 | 0.112 | 0.471 (57/121) |
| 0.7 | 0.531 (51/96) | 9.16 | 0.0658 | 0.567 (51/90) |
| 0.8 | 0.458 (44/96) | 5.58 | 0.0526 | 0.62 (44/71) |
| 0.9 | 0.406 (39/96) | 1.2 | 0.0132 | 0.867 (39/45) |
| 0.95 | 0.271 (26/96) | 0.398 | 0 | 0.963 (26/27) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.525 (74/141) | 346 | 1.73 | 0.0429 (74/1724) |
| 0.05 | 0.617 (87/141) | 136 | 0.533 | 0.119 (87/734) |
| 0.1 | 0.681 (96/141) | 75.5 | 0.317 | 0.204 (96/470) |
| 0.2 | 0.688 (97/141) | 48.6 | 0.217 | 0.28 (97/347) |
| 0.3 | 0.709 (100/141) | 37.9 | 0.167 | 0.338 (100/296) |
| 0.4 | 0.709 (100/141) | 32.1 | 0.142 | 0.37 (100/270) |
| 0.5 | 0.702 (99/141) | 27.2 | 0.117 | 0.406 (99/244) |
| 0.6 | 0.702 (99/141) | 22.2 | 0.108 | 0.444 (99/223) |
| 0.7 | 0.716 (101/141) | 17.3 | 0.075 | 0.508 (101/199) |
| 0.8 | 0.695 (98/141) | 11.5 | 0.0583 | 0.59 (98/166) |
| 0.9 | 0.681 (96/141) | 4.67 | 0.0167 | 0.762 (96/126) |
| 0.95 | 0.589 (83/141) | 1.92 | 0.0167 | 0.883 (83/94) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.532 (25/47) | 349 | 1.75 | 0.0431 (25/580) |
| 0.05 | 0.617 (29/47) | 145 | 0.575 | 0.111 (29/262) |
| 0.1 | 0.681 (32/47) | 87.3 | 0.325 | 0.186 (32/172) |
| 0.2 | 0.723 (34/47) | 56.8 | 0.2 | 0.266 (34/128) |
| 0.3 | 0.766 (36/47) | 38.7 | 0.175 | 0.343 (36/105) |
| 0.4 | 0.766 (36/47) | 23.1 | 0.15 | 0.45 (36/80) |
| 0.5 | 0.723 (34/47) | 16.5 | 0.075 | 0.515 (34/66) |
| 0.6 | 0.681 (32/47) | 15.6 | 0.075 | 0.508 (32/63) |
| 0.7 | 0.638 (30/47) | 10.7 | 0.025 | 0.6 (30/50) |
| 0.8 | 0.617 (29/47) | 8.24 | 0.025 | 0.644 (29/45) |
| 0.9 | 0.66 (31/47) | 1.65 | 0 | 0.912 (31/34) |
| 0.95 | 0.532 (25/47) | 0.824 | 0 | 0.962 (25/26) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (69/147) | 358 | 1.66 | 0.0303 (69/2277) |
| 0.05 | 0.701 (103/147) | 126 | 0.804 | 0.107 (103/960) |
| 0.1 | 0.796 (117/147) | 83.3 | 0.568 | 0.172 (117/679) |
| 0.2 | 0.776 (114/147) | 54.8 | 0.405 | 0.231 (114/493) |
| 0.3 | 0.748 (110/147) | 43.2 | 0.33 | 0.268 (110/411) |
| 0.4 | 0.694 (102/147) | 34.7 | 0.247 | 0.301 (102/339) |
| 0.5 | 0.667 (98/147) | 27 | 0.208 | 0.34 (98/288) |
| 0.6 | 0.612 (90/147) | 21.9 | 0.182 | 0.364 (90/247) |
| 0.7 | 0.558 (82/147) | 17.2 | 0.131 | 0.408 (82/201) |
| 0.8 | 0.408 (60/147) | 13.1 | 0.0863 | 0.414 (60/145) |
| 0.9 | 0.224 (33/147) | 6.17 | 0.0357 | 0.465 (33/71) |
| 0.95 | 0.122 (18/147) | 1.29 | 0.0119 | 0.667 (18/27) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (23/49) | 360 | 1.66 | 0.0302 (23/761) |
| 0.05 | 0.714 (35/49) | 135 | 0.839 | 0.104 (35/335) |
| 0.1 | 0.796 (39/49) | 91 | 0.616 | 0.16 (39/244) |
| 0.2 | 0.857 (42/49) | 60.2 | 0.393 | 0.24 (42/175) |
| 0.3 | 0.837 (41/49) | 44 | 0.33 | 0.287 (41/143) |
| 0.4 | 0.816 (40/49) | 26.2 | 0.223 | 0.381 (40/105) |
| 0.5 | 0.673 (33/49) | 22.4 | 0.143 | 0.402 (33/82) |
| 0.6 | 0.51 (25/49) | 14.7 | 0.125 | 0.431 (25/58) |
| 0.7 | 0.429 (21/49) | 7.72 | 0.0804 | 0.525 (21/40) |
| 0.8 | 0.306 (15/49) | 3.09 | 0.0625 | 0.577 (15/26) |
| 0.9 | 0.163 (8/49) | 0.772 | 0.0179 | 0.727 (8/11) |
| 0.95 | 0.0204 (1/49) | 0 | 0 | 1 (1/1) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test220_20261122_152816_571072` | random | sala_hugo | 16 | 3/3 | 5.3 ×2, 42.1 ×3, 172.6, 175.9 ×2, 199.5, 228.5 ×2, 309.9, 353.8, 381.4, 384.5 ×2 |
| `test278_20261125_165916_864906` | chores | academy_3 | 14 | 3/3 | 8.0 ×2, 26.8 ×2, 29.8, 47.3, 62.1 ×2, 73.7, 95.9 ×3, 134.3 ×2 |
| `test227_20261124_183834_557085` | random | academy_3 | 12 | 3/3 | 32.8 ×3, 163.6 ×2, 176.0, 212.9 ×2, 267.4, 417.2, 559.0, 560.7 |
| `test207_20261122_124504_680940` | random | sala_hugo | 10 | 3/3 | 6.3 ×3, 54.1, 93.2, 109.0, 169.5, 196.9, 208.4, 230.5 |
| `test224_20261122_172340_777847` | random | sala_hugo | 9 | 2/3 | 29.6, 56.5, 83.6, 314.9, 351.2, 391.3, 599.3, 664.4, 689.3 |
| `test277_20261125_165552_470082` | chores | academy_3 | 8 | 3/3 | 17.3 ×2, 32.5 ×2, 65.3 ×3, 82.4 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 7 | 3/3 | 10.4 ×3, 106.7 ×3, 117.4 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 6 | 3/3 | 55.3, 56.9, 86.2, 99.2, 100.4, 111.4 |
| `test226_20261124_183126_155659` | random | academy_3 | 5 | 3/3 | 8.7, 259.4 ×3, 284.2 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 3 | 3/3 | 7.2 ×3 |
| `test139_20261122_104453_541386` | stumble_recovered | sala_hugo | 3 | 3/3 | 7.1 ×3 |
| `test183_20261122_113742_517666` | door_pass | sala_hugo | 3 | 3/3 | 15.2 ×3 |
| `test184_20261122_113814_559825` | door_pass | sala_hugo | 3 | 3/3 | 7.0, 8.2 ×2 |
| `test260_20261125_163651_943240` | fall_side_right | academy_3 | 3 | 3/3 | 5.3 ×3 |
| `test271_20261125_164846_826550` | fall_recovered | academy_3 | 3 | 3/3 | 27.3 ×3 |
| `test143_20261122_104723_622966` | stumble_recovered | sala_hugo | 2 | 2/3 | 6.1, 8.0 |
| `test175_20261122_113159_274478` | door_slam | sala_hugo | 2 | 2/3 | 7.3 ×2 |
| `test182_20261122_113712_515637` | door_pass | sala_hugo | 2 | 2/3 | 11.2 ×2 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 2 | 2/3 | 160.1, 165.2 |
| `test230_20261124_190919_746289` | walking | academy_3 | 2 | 2/3 | 55.7, 145.7 |

34 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 3 | 37.7, 41.3, 142.6 |
| `test224_20261122_172340_777847` | random | sala_hugo | 2 | 56.7, 298.1 |
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 1 | 15.4 |
| `test141_20261122_104616_022477` | stumble_recovered | sala_hugo | 1 | 13.0 |
| `test144_20261122_104842_885762` | stumble_recovered | sala_hugo | 1 | 6.3 |
| `test154_20261122_110129_664190` | crouch_kneel | sala_hugo | 1 | 19.0 |
| `test190_20261122_114739_789413` | jump_stomp_clap | sala_hugo | 1 | 11.1 |
| `test207_20261122_124504_680940` | random | sala_hugo | 1 | 54.1 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 1 | 49.7 |
| `test227_20261124_183834_557085` | random | academy_3 | 1 | 38.2 |
| `test228_20261124_185154_299126` | random | academy_3 | 1 | 21.2 |
| `test231_20261124_191527_935850` | walking | academy_3 | 1 | 90.5 |
| `test277_20261125_165552_470082` | chores | academy_3 | 1 | 68.2 |

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.35 (7/20) | 16.2 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 0, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'walking': 0} | 0.269 | n/a |
| fold 1/5 | 1 | 0.8 | 0.5 (10/20) | 14.1 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 3, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 0} | 0.33 | n/a |
| fold 1/5 | 2 | 0.8 | 0.4 (8/20) | 12.1 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 3, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'walking': 1} | 0.335 | n/a |
| fold 2/5 | 0 | 0.8 | 0.579 (11/19) | 15.9 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 8, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.474 | n/a |
| fold 2/5 | 1 | 0.8 | 0.474 (9/19) | 15.9 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 8, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.418 | n/a |
| fold 2/5 | 2 | 0.8 | 0.632 (12/19) | 19.8 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 10, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.494 | n/a |
| fold 3/5 | 0 | 0.8 | 0.474 (9/19) | 9.91 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.51 | n/a |
| fold 3/5 | 1 | 0.8 | 0.474 (9/19) | 13.9 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'lie_down_fast': 1, 'lying': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.472 | n/a |
| fold 3/5 | 2 | 0.8 | 0.474 (9/19) | 15.9 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'lie_down_fast': 1, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 4} | 0.487 | n/a |
| fold 4/5 | 0 | 0.8 | 0.842 (16/19) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.734 | n/a |
| fold 4/5 | 1 | 0.8 | 0.789 (15/19) | 1.99 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.74 | n/a |
| fold 4/5 | 2 | 0.8 | 0.632 (12/19) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 1, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.717 | n/a |
| fold 5/5 | 0 | 0.8 | 0.579 (11/19) | 9.93 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.608 | n/a |
| fold 5/5 | 1 | 0.8 | 0.368 (7/19) | 17.9 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 3, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.488 | n/a |
| fold 5/5 | 2 | 0.8 | 0.684 (13/19) | 21.8 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 6, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.647 | n/a |
