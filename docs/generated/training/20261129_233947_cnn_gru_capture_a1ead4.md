# Training run `20261129_233947_cnn_gru_capture_a1ead4`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 268 captures, 98 fall events
- Rooms: sala_hugo, academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.2 ms; train throughput: 1.22e+04 windows/s
- Distillation: each fold also trains one student per seed on the mean probability of its 3 seed models (teacher share 0.7); the final model is a student

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.656 (193/294) | 12.9 over 2.51 h (7.53 h summed over seeds) | 0.568 ± 0.0752 | 1.61 |

Seed spread: models of the same fold differ by 0.0536 in fall recall, 5.07 false alarms per hour and 0.0402 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.517 (152/294) | 351 | 1.68 | 0.038 (152/4001) |
| 0.05 | 0.656 (193/294) | 122 | 0.754 | 0.12 (193/1613) |
| 0.1 | 0.697 (205/294) | 73.2 | 0.498 | 0.188 (205/1093) |
| 0.2 | 0.721 (212/294) | 49 | 0.373 | 0.256 (212/828) |
| 0.3 | 0.721 (212/294) | 37.6 | 0.272 | 0.309 (212/685) |
| 0.4 | 0.738 (217/294) | 30.1 | 0.226 | 0.361 (217/601) |
| 0.5 | 0.718 (211/294) | 25.5 | 0.195 | 0.397 (211/532) |
| 0.6 | 0.724 (213/294) | 21.5 | 0.164 | 0.446 (213/478) |
| 0.7 | 0.701 (206/294) | 17.5 | 0.123 | 0.494 (206/417) |
| 0.8 | 0.656 (193/294) | 12.9 | 0.0921 | 0.548 (193/352) |
| 0.9 | 0.52 (153/294) | 7.3 | 0.057 | 0.614 (153/249) |
| 0.95 | 0.367 (108/294) | 2.66 | 0.0219 | 0.766 (108/141) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.628 (single models: 0.568).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.5 (49/98) | 355 | 1.68 | 0.0365 (49/1343) |
| 0.05 | 0.622 (61/98) | 123 | 0.789 | 0.111 (61/550) |
| 0.1 | 0.684 (67/98) | 79.7 | 0.533 | 0.172 (67/390) |
| 0.2 | 0.745 (73/98) | 52.6 | 0.395 | 0.248 (73/294) |
| 0.3 | 0.765 (75/98) | 39 | 0.316 | 0.307 (75/244) |
| 0.4 | 0.786 (77/98) | 27.9 | 0.224 | 0.393 (77/196) |
| 0.5 | 0.786 (77/98) | 18.3 | 0.132 | 0.5 (77/154) |
| 0.6 | 0.724 (71/98) | 13.1 | 0.118 | 0.546 (71/130) |
| 0.7 | 0.633 (62/98) | 9.56 | 0.0658 | 0.626 (62/99) |
| 0.8 | 0.571 (56/98) | 6.77 | 0.0461 | 0.683 (56/82) |
| 0.9 | 0.418 (41/98) | 2.39 | 0.0263 | 0.788 (41/52) |
| 0.95 | 0.286 (28/98) | 0.398 | 0.00658 | 0.933 (28/30) |

## Distilled students

One student per seed and fold, trained on the same captures as the seed models. Its target is 0.7 × the mean probability of the fold's 3 seed models (computed on the same augmented windows) + 0.3 × the label. Each student is a single network, as the receiver runs it: compare it with the seed models' pooled results and operating points above, and with the seed ensemble it imitates.

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.527 (155/294) | 6.77 over 2.51 h (7.53 h summed over seeds) | 0.611 ± 0.058 | 1.63 |

Seed spread: models of the same fold differ by 0.0918 in fall recall, 2.09 false alarms per hour and 0.0236 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

Operating points of the students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.497 (146/294) | 354 | 1.68 | 0.0363 (146/4021) |
| 0.05 | 0.646 (190/294) | 121 | 0.728 | 0.118 (190/1612) |
| 0.1 | 0.718 (211/294) | 71.6 | 0.476 | 0.195 (211/1081) |
| 0.2 | 0.779 (229/294) | 46.1 | 0.349 | 0.287 (229/798) |
| 0.3 | 0.776 (228/294) | 33.2 | 0.259 | 0.353 (228/645) |
| 0.4 | 0.759 (223/294) | 26.6 | 0.171 | 0.414 (223/538) |
| 0.5 | 0.707 (208/294) | 19.1 | 0.136 | 0.471 (208/442) |
| 0.6 | 0.673 (198/294) | 14.3 | 0.0987 | 0.535 (198/370) |
| 0.7 | 0.65 (191/294) | 10.5 | 0.0614 | 0.616 (191/310) |
| 0.8 | 0.527 (155/294) | 6.77 | 0.0417 | 0.671 (155/231) |
| 0.9 | 0.395 (116/294) | 4.12 | 0.0241 | 0.73 (116/159) |
| 0.95 | 0.296 (87/294) | 1.73 | 0.00877 | 0.837 (87/104) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.551 (81/147) | 349 | 1.73 | 0.0465 (81/1741) |
| 0.05 | 0.639 (94/147) | 136 | 0.567 | 0.128 (94/733) |
| 0.1 | 0.653 (96/147) | 78.2 | 0.308 | 0.204 (96/470) |
| 0.2 | 0.694 (102/147) | 48.6 | 0.217 | 0.299 (102/341) |
| 0.3 | 0.687 (101/147) | 32.9 | 0.15 | 0.371 (101/272) |
| 0.4 | 0.707 (104/147) | 25.3 | 0.142 | 0.433 (104/240) |
| 0.5 | 0.707 (104/147) | 20 | 0.117 | 0.491 (104/212) |
| 0.6 | 0.714 (105/147) | 16.2 | 0.0917 | 0.553 (105/190) |
| 0.7 | 0.707 (104/147) | 12.6 | 0.075 | 0.601 (104/173) |
| 0.8 | 0.701 (103/147) | 10.2 | 0.0583 | 0.648 (103/159) |
| 0.9 | 0.687 (101/147) | 6.31 | 0.05 | 0.732 (101/138) |
| 0.95 | 0.612 (90/147) | 2.75 | 0.025 | 0.857 (90/105) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.531 (26/49) | 352 | 1.75 | 0.0444 (26/585) |
| 0.05 | 0.612 (30/49) | 138 | 0.575 | 0.12 (30/249) |
| 0.1 | 0.673 (33/49) | 84 | 0.325 | 0.2 (33/165) |
| 0.2 | 0.694 (34/49) | 51.1 | 0.25 | 0.283 (34/120) |
| 0.3 | 0.735 (36/49) | 32.9 | 0.175 | 0.379 (36/95) |
| 0.4 | 0.714 (35/49) | 21.4 | 0.1 | 0.473 (35/74) |
| 0.5 | 0.735 (36/49) | 13.2 | 0.05 | 0.6 (36/60) |
| 0.6 | 0.735 (36/49) | 9.88 | 0.05 | 0.667 (36/54) |
| 0.7 | 0.694 (34/49) | 7.41 | 0.05 | 0.708 (34/48) |
| 0.8 | 0.673 (33/49) | 6.59 | 0.05 | 0.75 (33/44) |
| 0.9 | 0.653 (32/49) | 4.12 | 0.025 | 0.842 (32/38) |
| 0.95 | 0.531 (26/49) | 0.824 | 0 | 0.963 (26/27) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.517 (76/147) | 351 | 1.73 | 0.0434 (76/1752) |
| 0.05 | 0.633 (93/147) | 132 | 0.492 | 0.128 (93/724) |
| 0.1 | 0.68 (100/147) | 73.8 | 0.233 | 0.223 (100/449) |
| 0.2 | 0.755 (111/147) | 41.2 | 0.158 | 0.363 (111/306) |
| 0.3 | 0.741 (109/147) | 26.9 | 0.108 | 0.452 (109/241) |
| 0.4 | 0.741 (109/147) | 20.9 | 0.075 | 0.522 (109/209) |
| 0.5 | 0.741 (109/147) | 13.7 | 0.0667 | 0.612 (109/178) |
| 0.6 | 0.741 (109/147) | 11 | 0.0417 | 0.673 (109/162) |
| 0.7 | 0.728 (107/147) | 9.06 | 0.0417 | 0.709 (107/151) |
| 0.8 | 0.68 (100/147) | 6.31 | 0.0417 | 0.763 (100/131) |
| 0.9 | 0.633 (93/147) | 4.39 | 0.0333 | 0.823 (93/113) |
| 0.95 | 0.537 (79/147) | 2.2 | 0.0167 | 0.888 (79/89) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.483 (71/147) | 354 | 1.66 | 0.0314 (71/2260) |
| 0.05 | 0.673 (99/147) | 108 | 0.821 | 0.113 (99/880) |
| 0.1 | 0.741 (109/147) | 68.4 | 0.565 | 0.175 (109/623) |
| 0.2 | 0.748 (110/147) | 49.4 | 0.429 | 0.226 (110/487) |
| 0.3 | 0.755 (111/147) | 41.9 | 0.315 | 0.269 (111/413) |
| 0.4 | 0.769 (113/147) | 34.7 | 0.256 | 0.313 (113/361) |
| 0.5 | 0.728 (107/147) | 30.6 | 0.223 | 0.334 (107/320) |
| 0.6 | 0.735 (108/147) | 26.5 | 0.19 | 0.375 (108/288) |
| 0.7 | 0.694 (102/147) | 22.1 | 0.14 | 0.418 (102/244) |
| 0.8 | 0.612 (90/147) | 15.4 | 0.104 | 0.466 (90/193) |
| 0.9 | 0.354 (52/147) | 8.23 | 0.0595 | 0.468 (52/111) |
| 0.95 | 0.122 (18/147) | 2.57 | 0.0208 | 0.5 (18/36) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (23/49) | 357 | 1.66 | 0.0303 (23/758) |
| 0.05 | 0.633 (31/49) | 110 | 0.866 | 0.103 (31/301) |
| 0.1 | 0.694 (34/49) | 75.6 | 0.607 | 0.151 (34/225) |
| 0.2 | 0.796 (39/49) | 54 | 0.446 | 0.224 (39/174) |
| 0.3 | 0.796 (39/49) | 44.8 | 0.366 | 0.262 (39/149) |
| 0.4 | 0.857 (42/49) | 34 | 0.268 | 0.344 (42/122) |
| 0.5 | 0.837 (41/49) | 23.1 | 0.161 | 0.436 (41/94) |
| 0.6 | 0.714 (35/49) | 16.2 | 0.143 | 0.461 (35/76) |
| 0.7 | 0.571 (28/49) | 11.6 | 0.0714 | 0.549 (28/51) |
| 0.8 | 0.469 (23/49) | 6.94 | 0.0446 | 0.605 (23/38) |
| 0.9 | 0.184 (9/49) | 0.772 | 0.0268 | 0.643 (9/14) |
| 0.95 | 0.0408 (2/49) | 0 | 0.00893 | 0.667 (2/3) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.476 (70/147) | 356 | 1.66 | 0.0309 (70/2269) |
| 0.05 | 0.66 (97/147) | 110 | 0.812 | 0.109 (97/888) |
| 0.1 | 0.755 (111/147) | 69.4 | 0.562 | 0.176 (111/632) |
| 0.2 | 0.803 (118/147) | 50.7 | 0.417 | 0.24 (118/492) |
| 0.3 | 0.81 (119/147) | 39.1 | 0.312 | 0.295 (119/404) |
| 0.4 | 0.776 (114/147) | 31.9 | 0.205 | 0.347 (114/329) |
| 0.5 | 0.673 (99/147) | 24.2 | 0.161 | 0.375 (99/264) |
| 0.6 | 0.605 (89/147) | 17.5 | 0.119 | 0.428 (89/208) |
| 0.7 | 0.571 (84/147) | 11.8 | 0.0685 | 0.528 (84/159) |
| 0.8 | 0.374 (55/147) | 7.2 | 0.0417 | 0.55 (55/100) |
| 0.9 | 0.156 (23/147) | 3.86 | 0.0208 | 0.5 (23/46) |
| 0.95 | 0.0544 (8/147) | 1.29 | 0.00595 | 0.533 (8/15) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 20 | 3/3 | 7.8 ×3, 26.3 ×3, 37.7 ×3, 47.8, 64.9, 80.9 ×2, 95.1 ×2, 127.5 ×2, 134.0, 142.9, 152.0 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 16 | 3/3 | 20.5, 36.8, 50.0 ×2, 60.5, 75.2, 82.9, 118.6, 129.2, 157.7 ×2, 167.6, 174.7 ×2, 223.0, 246.3 |
| `test224_20261122_172340_777847` | random | sala_hugo | 16 | 3/3 | 24.3, 28.6, 56.8 ×2, 80.0, 83.5 ×2, 310.1, 352.4 ×2, 597.5 ×2, 664.5 ×2, 685.3 ×2 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 11 | 3/3 | 78.5 ×2, 92.2 ×3, 142.7 ×2, 160.9 ×2, 170.9, 176.9 |
| `test220_20261122_152816_571072` | random | sala_hugo | 10 | 3/3 | 5.3, 6.5, 42.1 ×2, 172.6, 175.4 ×2, 233.3, 384.1, 757.3 |
| `test228_20261124_185154_299126` | random | academy_3 | 5 | 3/3 | 128.7, 345.2, 505.7 ×3 |
| `test230_20261124_190919_746289` | walking | academy_3 | 4 | 3/3 | 55.8 ×3, 223.5 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 3 | 3/3 | 7.2 ×3 |
| `test129_20261122_103708_215117` | sit_abrupt | sala_hugo | 3 | 3/3 | 7.4 ×3 |
| `test175_20261122_113159_274478` | door_slam | sala_hugo | 3 | 3/3 | 7.2 ×3 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 3 | 2/3 | 11.3, 46.9, 85.5 |
| `test277_20261125_165552_470082` | chores | academy_3 | 3 | 3/3 | 69.2 ×2, 114.1 |
| `test331_20261125_182728_593152` | crouch_kneel | academy_3 | 3 | 3/3 | 9.1 ×2, 11.1 |
| `test121_20261121_194721_030172` | lie_down_fast | sala_hugo | 2 | 2/3 | 6.7 ×2 |
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 2 | 2/3 | 15.5 ×2 |
| `test143_20261122_104723_622966` | stumble_recovered | sala_hugo | 2 | 2/3 | 6.7 ×2 |
| `test151_20261122_105651_611559` | crouch_kneel | sala_hugo | 2 | 2/3 | 7.5 ×2 |
| `test179_20261122_113418_437034` | door_slam | sala_hugo | 2 | 2/3 | 10.6, 13.0 |
| `test186_20261122_113922_573988` | door_pass | sala_hugo | 2 | 2/3 | 6.4 ×2 |
| `test207_20261122_124504_680940` | random | sala_hugo | 2 | 2/3 | 40.4, 231.2 |

37 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test224_20261122_172340_777847` | random | sala_hugo | 5 | 5.1, 56.6 ×4, 500.7, 686.2 ×2 |
| `test220_20261122_152816_571072` | random | sala_hugo | 3 | 16.4, 172.5 ×2 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 2 | 131.6, 179.8 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 1 | 108.3, 128.5 |
| `test227_20261124_183834_557085` | random | academy_3 | 2 | 38.2, 551.6 |
| `test277_20261125_165552_470082` | chores | academy_3 | 2 | 9.9, 45.7 |
| `test278_20261125_165916_864906` | chores | academy_3 | 2 | 8.0, 96.1 |
| `test118_20261121_194528_345211` | lie_down_fast | sala_hugo | 1 | 18.5 |
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 1 | 15.4 |
| `test152_20261122_105721_496673` | crouch_kneel | sala_hugo | 1 | 5.1 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 1 | 44.7 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 1 | 230.7 |
| `test226_20261124_183126_155659` | random | academy_3 | 1 | 22.1 |
| `test230_20261124_190919_746289` | walking | academy_3 | 1 | 211.7 |
| `test292_20261125_175350_836907` | lie_down_fast | academy_3 | 1 | 11.6 |
| `test296_20261125_175645_943357` | lie_down_fast | academy_3 | 1 | 12.1 |

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.75 (15/20) | 5.97 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.635 | n/a |
| fold 1/5 | 1 | 0.8 | 0.5 (10/20) | 1.99 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.65 | n/a |
| fold 1/5 | 2 | 0.8 | 0.7 (14/20) | 3.98 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.575 | n/a |
| fold 2/5 | 0 | 0.8 | 0.7 (14/20) | 12.1 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'walking': 6} | 0.627 | n/a |
| fold 2/5 | 1 | 0.8 | 0.7 (14/20) | 2.02 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 1} | 0.653 | n/a |
| fold 2/5 | 2 | 0.8 | 0.55 (11/20) | 16.2 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 7} | 0.54 | n/a |
| fold 3/5 | 0 | 0.8 | 0.7 (14/20) | 3.97 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.684 | n/a |
| fold 3/5 | 1 | 0.8 | 0.7 (14/20) | 19.9 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 1, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 6} | 0.611 | n/a |
| fold 3/5 | 2 | 0.8 | 0.7 (14/20) | 21.9 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 2, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 9} | 0.562 | n/a |
| fold 4/5 | 0 | 0.8 | 0.579 (11/19) | 5.93 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'lie_down_fast': 1, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.496 | n/a |
| fold 4/5 | 1 | 0.8 | 0.579 (11/19) | 7.91 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 2, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.463 | n/a |
| fold 4/5 | 2 | 0.8 | 0.579 (11/19) | 9.89 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 2, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.414 | n/a |
| fold 5/5 | 0 | 0.8 | 0.789 (15/19) | 25.8 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'pet': 0, 'random': 5, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.557 | n/a |
| fold 5/5 | 1 | 0.8 | 0.579 (11/19) | 17.9 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 4, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.486 | n/a |
| fold 5/5 | 2 | 0.8 | 0.737 (14/19) | 37.7 | {'bend_pickup': 0, 'chores': 9, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 7, 'sit_abrupt': 1, 'sitting': 1, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.568 | n/a |
| fold 1/5 | 1000 (student) | 0.8 | 0.45 (9/20) | 1.99 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.683 | n/a |
| fold 1/5 | 1001 (student) | 0.8 | 0.4 (8/20) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.683 | n/a |
| fold 1/5 | 1002 (student) | 0.8 | 0.5 (10/20) | 1.99 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.717 | n/a |
| fold 2/5 | 1000 (student) | 0.8 | 0.4 (8/20) | 4.04 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 2} | 0.561 | n/a |
| fold 2/5 | 1001 (student) | 0.8 | 0.65 (13/20) | 10.1 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'walking': 5} | 0.63 | n/a |
| fold 2/5 | 1002 (student) | 0.8 | 0.45 (9/20) | 0 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 0} | 0.672 | n/a |
| fold 3/5 | 1000 (student) | 0.8 | 0.45 (9/20) | 11.9 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 4} | 0.601 | n/a |
| fold 3/5 | 1001 (student) | 0.8 | 0.8 (16/20) | 11.9 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.626 | n/a |
| fold 3/5 | 1002 (student) | 0.8 | 0.85 (17/20) | 7.95 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 2, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 2} | 0.569 | n/a |
| fold 4/5 | 1000 (student) | 0.8 | 0.316 (6/19) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'lie_down_fast': 1, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.495 | n/a |
| fold 4/5 | 1001 (student) | 0.8 | 0.474 (9/19) | 3.95 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 1, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.549 | n/a |
| fold 4/5 | 1002 (student) | 0.8 | 0.263 (5/19) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 1, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.559 | n/a |
| fold 5/5 | 1000 (student) | 0.8 | 0.684 (13/19) | 17.9 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.607 | n/a |
| fold 5/5 | 1001 (student) | 0.8 | 0.579 (11/19) | 13.9 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 3, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.6 | n/a |
| fold 5/5 | 1002 (student) | 0.8 | 0.632 (12/19) | 15.9 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.611 | n/a |
