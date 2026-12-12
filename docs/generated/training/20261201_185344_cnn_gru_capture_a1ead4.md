# Training run `20261201_185344_cnn_gru_capture_a1ead4`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 266 captures, 96 fall events
- Rooms: room_hugo, academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.43 ms; train throughput: 2.89e+04 windows/s
- Distillation: each fold also trains one student per seed on the mean probability of its 3 seed models (teacher share 0.7); the final model is a student

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.583 (168/288) | 10.4 over 2.51 h (7.53 h summed over seeds) | 0.532 ± 0.138 | 1.65 |

Seed spread: models of the same fold differ by 0.0708 in fall recall, 4.26 false alarms per hour and 0.0437 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.497 (143/288) | 353 | 1.68 | 0.0357 (143/4009) |
| 0.05 | 0.681 (196/288) | 122 | 0.704 | 0.123 (196/1594) |
| 0.1 | 0.705 (203/288) | 71 | 0.45 | 0.194 (203/1044) |
| 0.2 | 0.701 (202/288) | 47.3 | 0.322 | 0.26 (202/776) |
| 0.3 | 0.681 (196/288) | 37.3 | 0.27 | 0.297 (196/661) |
| 0.4 | 0.674 (194/288) | 30.1 | 0.221 | 0.34 (194/570) |
| 0.5 | 0.663 (191/288) | 23.6 | 0.186 | 0.385 (191/496) |
| 0.6 | 0.649 (187/288) | 18.6 | 0.143 | 0.437 (187/428) |
| 0.7 | 0.615 (177/288) | 14.5 | 0.123 | 0.475 (177/373) |
| 0.8 | 0.583 (168/288) | 10.4 | 0.0833 | 0.542 (168/310) |
| 0.9 | 0.51 (147/288) | 5.44 | 0.0461 | 0.665 (147/221) |
| 0.95 | 0.368 (106/288) | 1.59 | 0.0197 | 0.803 (106/132) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.59 (single models: 0.532).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.5 (48/96) | 355 | 1.68 | 0.0358 (48/1342) |
| 0.05 | 0.677 (65/96) | 128 | 0.757 | 0.116 (65/562) |
| 0.1 | 0.771 (74/96) | 78.9 | 0.539 | 0.19 (74/390) |
| 0.2 | 0.812 (78/96) | 51.8 | 0.368 | 0.269 (78/290) |
| 0.3 | 0.802 (77/96) | 36.7 | 0.27 | 0.332 (77/232) |
| 0.4 | 0.698 (67/96) | 23.9 | 0.204 | 0.383 (67/175) |
| 0.5 | 0.667 (64/96) | 16.3 | 0.164 | 0.451 (64/142) |
| 0.6 | 0.594 (57/96) | 13.1 | 0.105 | 0.5 (57/114) |
| 0.7 | 0.542 (52/96) | 6.77 | 0.0592 | 0.619 (52/84) |
| 0.8 | 0.479 (46/96) | 3.98 | 0.0329 | 0.708 (46/65) |
| 0.9 | 0.406 (39/96) | 0.797 | 0.0132 | 0.886 (39/44) |
| 0.95 | 0.292 (28/96) | 0.398 | 0.00658 | 0.933 (28/30) |

## Distilled students

One student per seed and fold, trained on the same captures as the seed models. Its target is 0.7 × the mean probability of the fold's 3 seed models (computed on the same augmented windows) + 0.3 × the label. Each student is a single network, as the receiver runs it: compare it with the seed models' pooled results and operating points above, and with the seed ensemble it imitates.

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.517 (149/288) | 5.05 over 2.51 h (7.53 h summed over seeds) | 0.578 ± 0.131 | 1.59 |

Seed spread: models of the same fold differ by 0.0558 in fall recall, 2.12 false alarms per hour and 0.0115 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

Operating points of the students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.49 (141/288) | 355 | 1.68 | 0.035 (141/4023) |
| 0.05 | 0.667 (192/288) | 147 | 0.833 | 0.102 (192/1875) |
| 0.1 | 0.743 (214/288) | 85.3 | 0.529 | 0.175 (214/1222) |
| 0.2 | 0.771 (222/288) | 52.9 | 0.344 | 0.261 (222/852) |
| 0.3 | 0.785 (226/288) | 38.8 | 0.257 | 0.328 (226/689) |
| 0.4 | 0.753 (217/288) | 27.9 | 0.204 | 0.389 (217/558) |
| 0.5 | 0.715 (206/288) | 21 | 0.173 | 0.436 (206/473) |
| 0.6 | 0.66 (190/288) | 14.5 | 0.14 | 0.49 (190/388) |
| 0.7 | 0.583 (168/288) | 8.9 | 0.107 | 0.553 (168/304) |
| 0.8 | 0.517 (149/288) | 5.05 | 0.0636 | 0.654 (149/228) |
| 0.9 | 0.378 (109/288) | 1.33 | 0.0175 | 0.852 (109/128) |
| 0.95 | 0.247 (71/288) | 0.266 | 0.00219 | 0.959 (71/74) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.525 (74/141) | 348 | 1.72 | 0.0427 (74/1732) |
| 0.05 | 0.645 (91/141) | 119 | 0.575 | 0.134 (91/679) |
| 0.1 | 0.652 (92/141) | 67 | 0.342 | 0.211 (92/437) |
| 0.2 | 0.695 (98/141) | 43.6 | 0.225 | 0.299 (98/328) |
| 0.3 | 0.716 (101/141) | 35.4 | 0.183 | 0.347 (101/291) |
| 0.4 | 0.73 (103/141) | 29.4 | 0.158 | 0.39 (103/264) |
| 0.5 | 0.738 (104/141) | 22.8 | 0.133 | 0.441 (104/236) |
| 0.6 | 0.752 (106/141) | 18.9 | 0.117 | 0.486 (106/218) |
| 0.7 | 0.745 (105/141) | 15.1 | 0.0917 | 0.536 (105/196) |
| 0.8 | 0.745 (105/141) | 10.4 | 0.075 | 0.61 (105/172) |
| 0.9 | 0.716 (101/141) | 4.94 | 0.0333 | 0.754 (101/134) |
| 0.95 | 0.589 (83/141) | 1.37 | 0.0167 | 0.883 (83/94) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.532 (25/47) | 352 | 1.73 | 0.043 (25/582) |
| 0.05 | 0.638 (30/47) | 126 | 0.675 | 0.124 (30/242) |
| 0.1 | 0.723 (34/47) | 74.1 | 0.45 | 0.21 (34/162) |
| 0.2 | 0.787 (37/47) | 51.1 | 0.3 | 0.289 (37/128) |
| 0.3 | 0.787 (37/47) | 37.1 | 0.225 | 0.346 (37/107) |
| 0.4 | 0.745 (35/47) | 18.9 | 0.125 | 0.467 (35/75) |
| 0.5 | 0.766 (36/47) | 15.6 | 0.1 | 0.529 (36/68) |
| 0.6 | 0.745 (35/47) | 11.5 | 0.05 | 0.603 (35/58) |
| 0.7 | 0.702 (33/47) | 7.41 | 0.025 | 0.688 (33/48) |
| 0.8 | 0.66 (31/47) | 4.94 | 0.025 | 0.738 (31/42) |
| 0.9 | 0.617 (29/47) | 0.824 | 0.025 | 0.906 (29/32) |
| 0.95 | 0.532 (25/47) | 0 | 0.025 | 0.962 (25/26) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.511 (72/141) | 351 | 1.73 | 0.0413 (72/1744) |
| 0.05 | 0.667 (94/141) | 159 | 0.65 | 0.111 (94/847) |
| 0.1 | 0.695 (98/141) | 88.9 | 0.308 | 0.186 (98/526) |
| 0.2 | 0.709 (100/141) | 53.5 | 0.15 | 0.279 (100/358) |
| 0.3 | 0.752 (106/141) | 36.8 | 0.133 | 0.367 (106/289) |
| 0.4 | 0.745 (105/141) | 24.7 | 0.108 | 0.449 (105/234) |
| 0.5 | 0.73 (103/141) | 18.4 | 0.0917 | 0.507 (103/203) |
| 0.6 | 0.723 (102/141) | 12.9 | 0.075 | 0.57 (102/179) |
| 0.7 | 0.695 (98/141) | 9.33 | 0.075 | 0.628 (98/156) |
| 0.8 | 0.688 (97/141) | 5.22 | 0.0667 | 0.713 (97/136) |
| 0.9 | 0.617 (87/141) | 1.1 | 0.0333 | 0.906 (87/96) |
| 0.95 | 0.482 (68/141) | 0.275 | 0.00833 | 0.971 (68/70) |

### room_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (69/147) | 358 | 1.66 | 0.0303 (69/2277) |
| 0.05 | 0.714 (105/147) | 124 | 0.75 | 0.115 (105/915) |
| 0.1 | 0.755 (111/147) | 74.8 | 0.488 | 0.183 (111/607) |
| 0.2 | 0.707 (104/147) | 50.7 | 0.357 | 0.232 (104/448) |
| 0.3 | 0.646 (95/147) | 39.1 | 0.301 | 0.257 (95/370) |
| 0.4 | 0.619 (91/147) | 30.9 | 0.244 | 0.297 (91/306) |
| 0.5 | 0.592 (87/147) | 24.4 | 0.205 | 0.335 (87/260) |
| 0.6 | 0.551 (81/147) | 18.3 | 0.152 | 0.386 (81/210) |
| 0.7 | 0.49 (72/147) | 13.9 | 0.134 | 0.407 (72/177) |
| 0.8 | 0.429 (63/147) | 10.3 | 0.0863 | 0.457 (63/138) |
| 0.9 | 0.313 (46/147) | 5.92 | 0.0506 | 0.529 (46/87) |
| 0.95 | 0.156 (23/147) | 1.8 | 0.0208 | 0.605 (23/38) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (23/49) | 359 | 1.66 | 0.0303 (23/760) |
| 0.05 | 0.714 (35/49) | 130 | 0.786 | 0.109 (35/320) |
| 0.1 | 0.816 (40/49) | 83.3 | 0.571 | 0.175 (40/228) |
| 0.2 | 0.837 (41/49) | 52.5 | 0.393 | 0.253 (41/162) |
| 0.3 | 0.816 (40/49) | 36.3 | 0.286 | 0.32 (40/125) |
| 0.4 | 0.653 (32/49) | 28.5 | 0.232 | 0.32 (32/100) |
| 0.5 | 0.571 (28/49) | 17 | 0.188 | 0.378 (28/74) |
| 0.6 | 0.449 (22/49) | 14.7 | 0.125 | 0.393 (22/56) |
| 0.7 | 0.388 (19/49) | 6.17 | 0.0714 | 0.528 (19/36) |
| 0.8 | 0.306 (15/49) | 3.09 | 0.0357 | 0.652 (15/23) |
| 0.9 | 0.204 (10/49) | 0.772 | 0.00893 | 0.833 (10/12) |
| 0.95 | 0.0612 (3/49) | 0.772 | 0 | 0.75 (3/4) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (69/147) | 359 | 1.66 | 0.0303 (69/2279) |
| 0.05 | 0.667 (98/147) | 136 | 0.899 | 0.0953 (98/1028) |
| 0.1 | 0.789 (116/147) | 81.8 | 0.607 | 0.167 (116/696) |
| 0.2 | 0.83 (122/147) | 52.2 | 0.414 | 0.247 (122/494) |
| 0.3 | 0.816 (120/147) | 40.6 | 0.301 | 0.3 (120/400) |
| 0.4 | 0.762 (112/147) | 30.9 | 0.238 | 0.346 (112/324) |
| 0.5 | 0.701 (103/147) | 23.4 | 0.202 | 0.381 (103/270) |
| 0.6 | 0.599 (88/147) | 15.9 | 0.164 | 0.421 (88/209) |
| 0.7 | 0.476 (70/147) | 8.49 | 0.119 | 0.473 (70/148) |
| 0.8 | 0.354 (52/147) | 4.89 | 0.0625 | 0.565 (52/92) |
| 0.9 | 0.15 (22/147) | 1.54 | 0.0119 | 0.688 (22/32) |
| 0.95 | 0.0204 (3/147) | 0.257 | 0 | 0.75 (3/4) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 15 | 3/3 | 8.0 ×3, 26.9 ×2, 45.9, 48.3, 62.7 ×2, 73.7, 95.7 ×3, 134.1 ×2 |
| `test220_20261122_152816_571072` | random | room_hugo | 13 | 3/3 | 5.3 ×2, 41.8, 175.8 ×3, 191.6, 228.4 ×2, 309.5 ×2, 354.1, 383.8 |
| `test224_20261122_172340_777847` | random | room_hugo | 8 | 2/3 | 29.3, 56.7, 314.9, 352.1, 391.3, 599.3, 664.1, 689.6 |
| `test223_20261122_171113_786310` | chores | room_hugo | 7 | 3/3 | 10.3 ×3, 106.5 ×2, 117.3 ×2 |
| `test226_20261124_183126_155659` | random | academy_3 | 7 | 3/3 | 8.6 ×2, 221.3, 259.3 ×2, 284.3 ×2 |
| `test227_20261124_183834_557085` | random | academy_3 | 6 | 3/3 | 32.6 ×2, 175.7, 212.9, 325.3, 560.7 |
| `test277_20261125_165552_470082` | chores | academy_3 | 6 | 3/3 | 16.9, 32.5, 65.6, 82.4 ×3 |
| `test207_20261122_124504_680940` | random | room_hugo | 5 | 3/3 | 6.1 ×2, 54.3, 197.1, 219.9 |
| `test116_20261121_194411_306419` | lie_down_fast | room_hugo | 3 | 3/3 | 7.1 ×3 |
| `test208_20261122_125107_579025` | walking | room_hugo | 3 | 3/3 | 55.5, 86.2, 99.2 |
| `test218_20261122_151816_869563` | walking | room_hugo | 3 | 2/3 | 82.6 ×2, 166.9 |
| `test260_20261125_163651_943240` | fall_side_right | academy_3 | 3 | 3/3 | 5.3 ×3 |
| `test331_20261125_182728_593152` | crouch_kneel | academy_3 | 3 | 3/3 | 8.9 ×3 |
| `test129_20261122_103708_215117` | sit_abrupt | room_hugo | 2 | 2/3 | 7.7 ×2 |
| `test139_20261122_104453_541386` | stumble_recovered | room_hugo | 2 | 2/3 | 7.3 ×2 |
| `test143_20261122_104723_622966` | stumble_recovered | room_hugo | 2 | 2/3 | 7.9 ×2 |
| `test184_20261122_113814_559825` | door_pass | room_hugo | 2 | 2/3 | 7.6 ×2 |
| `test230_20261124_190919_746289` | walking | academy_3 | 2 | 2/3 | 55.7, 145.5 |
| `test259_20261125_163555_960224` | fall_side_right | academy_3 | 2 | 2/3 | 5.6 ×2 |
| `test265_20261125_164318_655506` | fall_recovered | academy_3 | 2 | 2/3 | 24.8 ×2 |

39 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test277_20261125_165552_470082` | chores | academy_3 | 2 | 9.4, 38.5 |
| `test143_20261122_104723_622966` | stumble_recovered | room_hugo | 1 | 8.5 |
| `test191_20261122_114817_748361` | jump_stomp_clap | room_hugo | 1 | 8.2 |
| `test217_20261122_151426_514936` | walking | room_hugo | 1 | 166.6 |
| `test223_20261122_171113_786310` | chores | room_hugo | 1 | 281.6 |

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.55 (11/20) | 24.2 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 0, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 3, 'sedentary_activity': 1, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 2, 'walking': 1} | 0.317 | n/a |
| fold 1/5 | 1 | 0.8 | 0.5 (10/20) | 8.08 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 0} | 0.377 | n/a |
| fold 1/5 | 2 | 0.8 | 0.4 (8/20) | 16.2 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 1, 'walking': 2} | 0.252 | n/a |
| fold 2/5 | 0 | 0.8 | 0.684 (13/19) | 19.8 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 10, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0} | 0.449 | n/a |
| fold 2/5 | 1 | 0.8 | 0.474 (9/19) | 7.93 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 4, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.428 | n/a |
| fold 2/5 | 2 | 0.8 | 0.579 (11/19) | 7.93 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 4, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.54 | n/a |
| fold 3/5 | 0 | 0.8 | 0.474 (9/19) | 3.96 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'lie_down_fast': 1, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.546 | n/a |
| fold 3/5 | 1 | 0.8 | 0.632 (12/19) | 9.91 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.628 | n/a |
| fold 3/5 | 2 | 0.8 | 0.579 (11/19) | 5.95 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'lie_down_fast': 1, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.574 | n/a |
| fold 4/5 | 0 | 0.8 | 0.737 (14/19) | 1.99 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.694 | n/a |
| fold 4/5 | 1 | 0.8 | 0.684 (13/19) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 1, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.734 | n/a |
| fold 4/5 | 2 | 0.8 | 0.579 (11/19) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 1, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.672 | n/a |
| fold 5/5 | 0 | 0.8 | 0.579 (11/19) | 9.93 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.615 | n/a |
| fold 5/5 | 1 | 0.8 | 0.579 (11/19) | 15.9 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.508 | n/a |
| fold 5/5 | 2 | 0.8 | 0.737 (14/19) | 23.8 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 6, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.646 | n/a |
| fold 1/5 | 1000 (student) | 0.8 | 0.25 (5/20) | 6.06 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 0} | 0.371 | n/a |
| fold 1/5 | 1001 (student) | 0.8 | 0.5 (10/20) | 14.1 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 2, 'walking': 0} | 0.358 | n/a |
| fold 1/5 | 1002 (student) | 0.8 | 0.4 (8/20) | 16.2 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 3, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 1} | 0.343 | n/a |
| fold 2/5 | 1000 (student) | 0.8 | 0.421 (8/19) | 3.96 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 2, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.517 | n/a |
| fold 2/5 | 1001 (student) | 0.8 | 0.474 (9/19) | 1.98 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.517 | n/a |
| fold 2/5 | 1002 (student) | 0.8 | 0.474 (9/19) | 3.96 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 2, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.524 | n/a |
| fold 3/5 | 1000 (student) | 0.8 | 0.421 (8/19) | 1.98 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.621 | n/a |
| fold 3/5 | 1001 (student) | 0.8 | 0.526 (10/19) | 5.95 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.63 | n/a |
| fold 3/5 | 1002 (student) | 0.8 | 0.368 (7/19) | 5.95 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.616 | n/a |
| fold 4/5 | 1000 (student) | 0.8 | 0.789 (15/19) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.75 | n/a |
| fold 4/5 | 1001 (student) | 0.8 | 0.737 (14/19) | 1.99 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.729 | n/a |
| fold 4/5 | 1002 (student) | 0.8 | 0.684 (13/19) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.739 | n/a |
| fold 5/5 | 1000 (student) | 0.8 | 0.526 (10/19) | 1.99 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.647 | n/a |
| fold 5/5 | 1001 (student) | 0.8 | 0.632 (12/19) | 7.94 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.616 | n/a |
| fold 5/5 | 1002 (student) | 0.8 | 0.579 (11/19) | 3.97 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.684 | n/a |
