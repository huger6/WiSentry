# Training run `20261205_195014_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 655 captures, 218 fall events
- Rooms: room_hugo, academy_3, kitchen_mateus, room_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.44 ms; train throughput: 2.01e+04 windows/s
- Augmentation: time stretch 0.2; gain sigma / noise 0.7 / 0.05

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.777 (508/654) | 5.81 over 4.7 h (14.1 h summed over seeds) | 0.76 ± 0.0653 | 1.32 |

Seed spread: models of the same fold differ by 0.0356 in fall recall, 2.13 false alarms per hour and 0.0257 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.372 (243/654) | 355 | 1.87 | 0.0283 (243/8582) |
| 0.05 | 0.893 (584/654) | 109 | 0.763 | 0.181 (584/3220) |
| 0.1 | 0.908 (594/654) | 61.1 | 0.518 | 0.273 (594/2176) |
| 0.2 | 0.898 (587/654) | 33.9 | 0.355 | 0.378 (587/1553) |
| 0.3 | 0.89 (582/654) | 24.6 | 0.288 | 0.44 (582/1322) |
| 0.4 | 0.884 (578/654) | 18.4 | 0.242 | 0.494 (578/1170) |
| 0.5 | 0.861 (563/654) | 14.7 | 0.218 | 0.529 (563/1065) |
| 0.6 | 0.841 (550/654) | 11.8 | 0.182 | 0.571 (550/964) |
| 0.7 | 0.821 (537/654) | 8.79 | 0.144 | 0.624 (537/860) |
| 0.8 | 0.777 (508/654) | 5.81 | 0.106 | 0.689 (508/737) |
| 0.9 | 0.67 (438/654) | 2.91 | 0.0563 | 0.789 (438/555) |
| 0.95 | 0.534 (349/654) | 0.567 | 0.0239 | 0.893 (349/391) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.824 (single models: 0.76).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.326 (71/218) | 357 | 1.88 | 0.0247 (71/2874) |
| 0.05 | 0.89 (194/218) | 124 | 0.831 | 0.165 (194/1177) |
| 0.1 | 0.931 (203/218) | 65.1 | 0.593 | 0.26 (203/780) |
| 0.2 | 0.945 (206/218) | 36.8 | 0.422 | 0.361 (206/571) |
| 0.3 | 0.913 (199/218) | 21.7 | 0.292 | 0.454 (199/438) |
| 0.4 | 0.89 (194/218) | 12.8 | 0.23 | 0.54 (194/359) |
| 0.5 | 0.881 (192/218) | 7.87 | 0.176 | 0.627 (192/306) |
| 0.6 | 0.849 (185/218) | 5.32 | 0.115 | 0.709 (185/261) |
| 0.7 | 0.78 (170/218) | 2.13 | 0.0639 | 0.813 (170/209) |
| 0.8 | 0.706 (154/218) | 1.28 | 0.0512 | 0.842 (154/183) |
| 0.9 | 0.61 (133/218) | 0.851 | 0.0205 | 0.905 (133/147) |
| 0.95 | 0.468 (102/218) | 0 | 0.0102 | 0.962 (102/106) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.415 (81/195) | 354 | 1.89 | 0.0355 (81/2281) |
| 0.05 | 0.831 (162/195) | 131 | 0.629 | 0.174 (162/930) |
| 0.1 | 0.928 (181/195) | 74 | 0.401 | 0.291 (181/623) |
| 0.2 | 0.908 (177/195) | 45.8 | 0.272 | 0.38 (177/466) |
| 0.3 | 0.908 (177/195) | 33.1 | 0.238 | 0.439 (177/403) |
| 0.4 | 0.897 (175/195) | 25.8 | 0.177 | 0.497 (175/352) |
| 0.5 | 0.882 (172/195) | 21.1 | 0.16 | 0.536 (172/321) |
| 0.6 | 0.862 (168/195) | 16.7 | 0.143 | 0.575 (168/292) |
| 0.7 | 0.836 (163/195) | 13.5 | 0.116 | 0.617 (163/264) |
| 0.8 | 0.785 (153/195) | 8.59 | 0.0782 | 0.692 (153/221) |
| 0.9 | 0.697 (136/195) | 3.91 | 0.0476 | 0.805 (136/169) |
| 0.95 | 0.569 (111/195) | 1.04 | 0.0136 | 0.91 (111/122) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.4 (26/65) | 355 | 1.9 | 0.0341 (26/763) |
| 0.05 | 0.831 (54/65) | 139 | 0.684 | 0.165 (54/328) |
| 0.1 | 0.908 (59/65) | 78.9 | 0.48 | 0.262 (59/225) |
| 0.2 | 0.923 (60/65) | 47.7 | 0.337 | 0.353 (60/170) |
| 0.3 | 0.938 (61/65) | 30.5 | 0.224 | 0.452 (61/135) |
| 0.4 | 0.892 (58/65) | 19.5 | 0.153 | 0.542 (58/107) |
| 0.5 | 0.908 (59/65) | 12.5 | 0.133 | 0.648 (59/91) |
| 0.6 | 0.862 (56/65) | 7.81 | 0.0816 | 0.737 (56/76) |
| 0.7 | 0.8 (52/65) | 4.69 | 0.051 | 0.8 (52/65) |
| 0.8 | 0.754 (49/65) | 3.12 | 0.0306 | 0.86 (49/57) |
| 0.9 | 0.677 (44/65) | 1.56 | 0 | 0.936 (44/47) |
| 0.95 | 0.523 (34/65) | 0 | 0 | 1 (34/34) |

### kitchen_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.519 (81/156) | 351 | 2 | 0.036 (81/2253) |
| 0.05 | 0.949 (148/156) | 129 | 0.86 | 0.162 (148/916) |
| 0.1 | 0.891 (139/156) | 71.4 | 0.631 | 0.227 (139/611) |
| 0.2 | 0.878 (137/156) | 36.2 | 0.437 | 0.329 (137/416) |
| 0.3 | 0.84 (131/156) | 24.5 | 0.351 | 0.388 (131/338) |
| 0.4 | 0.821 (128/156) | 19.8 | 0.29 | 0.428 (128/299) |
| 0.5 | 0.769 (120/156) | 15.4 | 0.258 | 0.458 (120/262) |
| 0.6 | 0.75 (117/156) | 11.7 | 0.215 | 0.506 (117/231) |
| 0.7 | 0.718 (112/156) | 8.6 | 0.147 | 0.574 (112/195) |
| 0.8 | 0.622 (97/156) | 6.25 | 0.125 | 0.599 (97/162) |
| 0.9 | 0.468 (73/156) | 3.65 | 0.0609 | 0.689 (73/106) |
| 0.95 | 0.333 (52/156) | 0.261 | 0.0323 | 0.825 (52/63) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.442 (23/52) | 356 | 2 | 0.0304 (23/757) |
| 0.05 | 0.981 (51/52) | 155 | 0.935 | 0.147 (51/347) |
| 0.1 | 0.981 (51/52) | 79.7 | 0.753 | 0.221 (51/231) |
| 0.2 | 0.962 (50/52) | 40.7 | 0.538 | 0.316 (50/158) |
| 0.3 | 0.846 (44/52) | 21.1 | 0.312 | 0.415 (44/106) |
| 0.4 | 0.808 (42/52) | 10.9 | 0.237 | 0.506 (42/83) |
| 0.5 | 0.769 (40/52) | 7.04 | 0.183 | 0.571 (40/70) |
| 0.6 | 0.731 (38/52) | 7.04 | 0.14 | 0.603 (38/63) |
| 0.7 | 0.654 (34/52) | 1.56 | 0.0968 | 0.739 (34/46) |
| 0.8 | 0.5 (26/52) | 0.782 | 0.0753 | 0.743 (26/35) |
| 0.9 | 0.327 (17/52) | 0.782 | 0.0323 | 0.81 (17/21) |
| 0.95 | 0.25 (13/52) | 0 | 0.0215 | 0.867 (13/15) |

### room_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.306 (44/144) | 358 | 1.66 | 0.0187 (44/2355) |
| 0.05 | 1 (144/144) | 88.1 | 0.789 | 0.181 (144/794) |
| 0.1 | 0.979 (141/144) | 43.3 | 0.524 | 0.279 (141/506) |
| 0.2 | 0.938 (135/144) | 21 | 0.393 | 0.378 (135/357) |
| 0.3 | 0.938 (135/144) | 15.5 | 0.324 | 0.435 (135/310) |
| 0.4 | 0.924 (133/144) | 10.2 | 0.292 | 0.484 (133/275) |
| 0.5 | 0.917 (132/144) | 8.22 | 0.268 | 0.516 (132/256) |
| 0.6 | 0.896 (129/144) | 7.26 | 0.226 | 0.549 (129/235) |
| 0.7 | 0.875 (126/144) | 5.32 | 0.196 | 0.589 (126/214) |
| 0.8 | 0.861 (124/144) | 3.39 | 0.158 | 0.649 (124/191) |
| 0.9 | 0.715 (103/144) | 0.968 | 0.0833 | 0.763 (103/135) |
| 0.95 | 0.465 (67/144) | 0.242 | 0.0387 | 0.827 (67/81) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.292 (14/48) | 359 | 1.66 | 0.0178 (14/786) |
| 0.05 | 1 (48/48) | 98.7 | 0.857 | 0.167 (48/288) |
| 0.1 | 1 (48/48) | 41.4 | 0.58 | 0.279 (48/172) |
| 0.2 | 0.979 (47/48) | 21.8 | 0.464 | 0.362 (47/130) |
| 0.3 | 0.958 (46/48) | 16.7 | 0.348 | 0.426 (46/108) |
| 0.4 | 0.938 (45/48) | 7.26 | 0.277 | 0.523 (45/86) |
| 0.5 | 0.938 (45/48) | 2.9 | 0.241 | 0.592 (45/76) |
| 0.6 | 0.917 (44/48) | 1.45 | 0.188 | 0.657 (44/67) |
| 0.7 | 0.854 (41/48) | 1.45 | 0.0982 | 0.759 (41/54) |
| 0.8 | 0.812 (39/48) | 0.726 | 0.0893 | 0.78 (39/50) |
| 0.9 | 0.667 (32/48) | 0.726 | 0.0446 | 0.842 (32/38) |
| 0.95 | 0.375 (18/48) | 0 | 0.0179 | 0.9 (18/20) |

### room_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.233 (37/159) | 356 | 1.99 | 0.0219 (37/1693) |
| 0.05 | 0.818 (130/159) | 78.6 | 0.777 | 0.224 (130/580) |
| 0.1 | 0.836 (133/159) | 54.6 | 0.523 | 0.305 (133/436) |
| 0.2 | 0.868 (138/159) | 33.2 | 0.311 | 0.439 (138/314) |
| 0.3 | 0.874 (139/159) | 27.1 | 0.231 | 0.513 (139/271) |
| 0.4 | 0.893 (142/159) | 18.8 | 0.201 | 0.582 (142/244) |
| 0.5 | 0.874 (139/159) | 14.8 | 0.178 | 0.615 (139/226) |
| 0.6 | 0.855 (136/159) | 12.2 | 0.133 | 0.66 (136/206) |
| 0.7 | 0.855 (136/159) | 7.42 | 0.106 | 0.727 (136/187) |
| 0.8 | 0.843 (134/159) | 4.8 | 0.0492 | 0.822 (134/163) |
| 0.9 | 0.792 (126/159) | 3.49 | 0.0265 | 0.869 (126/145) |
| 0.95 | 0.748 (119/159) | 0.873 | 0.00758 | 0.952 (119/125) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.151 (8/53) | 359 | 2 | 0.0141 (8/568) |
| 0.05 | 0.774 (41/53) | 94.3 | 0.852 | 0.192 (41/214) |
| 0.1 | 0.849 (45/53) | 60.2 | 0.568 | 0.296 (45/152) |
| 0.2 | 0.925 (49/53) | 39.3 | 0.341 | 0.434 (49/113) |
| 0.3 | 0.906 (48/53) | 17 | 0.273 | 0.539 (48/89) |
| 0.4 | 0.925 (49/53) | 14.4 | 0.25 | 0.59 (49/83) |
| 0.5 | 0.906 (48/53) | 10.5 | 0.136 | 0.696 (48/69) |
| 0.6 | 0.887 (47/53) | 5.24 | 0.0341 | 0.855 (47/55) |
| 0.7 | 0.811 (43/53) | 0 | 0 | 0.977 (43/44) |
| 0.8 | 0.755 (40/53) | 0 | 0 | 0.976 (40/41) |
| 0.9 | 0.755 (40/53) | 0 | 0 | 0.976 (40/41) |
| 0.95 | 0.698 (37/53) | 0 | 0 | 1 (37/37) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 9 | 3/3 | 19.5, 32.6 ×2, 79.5 ×3, 125.6, 134.5, 142.6 |
| `test227_20261124_183834_557085` | random | academy_3 | 8 | 3/3 | 38.5 ×3, 328.4, 514.6, 551.6 ×2, 587.3 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 8 | 3/3 | 8.7 ×2, 77.6, 93.9, 135.4, 176.7, 370.9, 529.3 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 7 | 3/3 | 266.2, 456.8, 582.9 ×3, 776.5 ×2 |
| `test110_20261121_194050_742591` | lie_down_fast | room_hugo | 6 | 3/3 | 7.8 ×3, 17.9 ×3 |
| `test224_20261122_172340_777847` | random | room_hugo | 6 | 3/3 | 359.8, 535.4 ×2, 740.8 ×3 |
| `test581_20261201_192539_385554` | walking | room_rodrigo | 6 | 3/3 | 82.4, 107.8, 203.5 ×2, 245.6, 281.6 |
| `test423_20261201_141859_264270` | lie_down_fast | kitchen_mateus | 5 | 3/3 | 9.1 ×2, 11.6, 19.1 ×2 |
| `test580_20261201_191841_067420` | walking | room_rodrigo | 5 | 2/3 | 161.9 ×2, 193.7, 219.7, 266.0 |
| `test787_20261202_153319_044692` | empty_adjacent_activity | kitchen_mateus | 5 | 3/3 | 20.0, 52.4, 53.8, 137.2 ×2 |
| `test228_20261124_185154_299126` | random | academy_3 | 4 | 3/3 | 112.1, 128.7 ×3 |
| `test277_20261125_165552_470082` | chores | academy_3 | 4 | 3/3 | 9.7, 32.5 ×2, 42.5 |
| `test477_20261201_152110_802749` | walking | kitchen_mateus | 4 | 1/3 | 61.5, 138.8, 158.0, 333.2 |
| `test111_20261121_194125_145389` | lie_down_fast | room_hugo | 3 | 3/3 | 5.7 ×3 |
| `test116_20261121_194411_306419` | lie_down_fast | room_hugo | 3 | 3/3 | 7.6 ×3 |
| `test122_20261121_194920_414880` | sit_abrupt | room_hugo | 3 | 3/3 | 8.2, 15.3 ×2 |
| `test125_20261121_195147_494134` | sit_abrupt | room_hugo | 3 | 3/3 | 6.3 ×2, 12.3 |
| `test129_20261122_103708_215117` | sit_abrupt | room_hugo | 3 | 3/3 | 8.0 ×3 |
| `test151_20261122_105651_611559` | crouch_kneel | room_hugo | 3 | 3/3 | 7.7 ×3 |
| `test158_20261122_111614_861835` | bend_pickup | room_hugo | 3 | 3/3 | 6.5 ×3 |

88 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test227_20261124_183834_557085` | random | academy_3 | 6 | 38.5, 81.2, 150.1, 171.7, 311.1, 514.4, 604.9 ×2 |
| `test228_20261124_185154_299126` | random | academy_3 | 5 | 66.8, 89.8, 128.9, 239.6 ×2, 380.0, 443.3 |
| `test218_20261122_151816_869563` | walking | room_hugo | 3 | 70.9 ×3, 73.3, 74.5 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 4 | 142.6, 458.7, 469.3, 516.5, 711.7 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 4 | 209.3, 236.9, 262.4, 342.8, 579.4 |
| `test754_20261202_191938_465005` | door_pass | academy_3 | 5 | 14.0 ×5 |
| `test787_20261202_153319_044692` | empty_adjacent_activity | kitchen_mateus | 3 | 23.6, 37.3, 48.6, 97.5, 107.1 |
| `test110_20261121_194050_742591` | lie_down_fast | room_hugo | 4 | 10.6, 17.4 ×3 |
| `test220_20261122_152816_571072` | random | room_hugo | 3 | 56.5 ×2, 298.1, 384.8 |
| `test226_20261124_183126_155659` | random | academy_3 | 2 | 123.4, 197.6, 219.9, 279.7 |
| `test769_20261202_152005_889974` | door_pass | kitchen_mateus | 4 | 8.3 ×4 |
| `test114_20261121_194311_446702` | lie_down_fast | room_hugo | 3 | 15.2 ×3 |
| `test229_20261124_190609_733316` | random | academy_3 | 2 | 25.0, 29.3, 54.5 |
| `test277_20261125_165552_470082` | chores | academy_3 | 3 | 38.5, 68.2, 70.6 |
| `test278_20261125_165916_864906` | chores | academy_3 | 2 | 41.6, 80.9, 125.8 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 3 | 11.4 ×3 |
| `test432_20261201_142622_937937` | lie_down_fast | kitchen_mateus | 3 | 7.2 ×3 |
| `test565_20261201_182452_532200` | pet | room_rodrigo | 2 | 131.1, 340.4, 341.8 |
| `test762_20261202_151336_524021` | drop_object | kitchen_mateus | 3 | 5.3 ×2, 8.7 |
| `test113_20261121_194226_505006` | lie_down_fast | room_hugo | 1 | 7.0, 14.0 |

45 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.773 (34/44) | 2.14 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.747 | n/a |
| fold 1/5 | 1 | 0.8 | 0.795 (35/44) | 7.48 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 3, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 4} | 0.735 | n/a |
| fold 1/5 | 2 | 0.8 | 0.682 (30/44) | 1.07 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 0} | 0.667 | n/a |
| fold 2/5 | 0 | 0.8 | 0.705 (31/44) | 3.2 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 3, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.794 | n/a |
| fold 2/5 | 1 | 0.8 | 0.795 (35/44) | 4.26 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 3} | 0.809 | n/a |
| fold 2/5 | 2 | 0.8 | 0.886 (39/44) | 3.2 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 1} | 0.857 | n/a |
| fold 3/5 | 0 | 0.8 | 0.698 (30/43) | 1.06 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.666 | n/a |
| fold 3/5 | 1 | 0.8 | 0.767 (33/43) | 6.37 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 2, 'door_slam': 3, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'walking': 2} | 0.76 | n/a |
| fold 3/5 | 2 | 0.8 | 0.698 (30/43) | 6.37 | {'bend_pickup': 1, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 3} | 0.665 | n/a |
| fold 4/5 | 0 | 0.8 | 0.884 (38/43) | 5.3 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 2, 'sit_abrupt': 2, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.843 | n/a |
| fold 4/5 | 1 | 0.8 | 0.884 (38/43) | 4.24 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.825 | n/a |
| fold 4/5 | 2 | 0.8 | 0.86 (37/43) | 2.12 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.856 | n/a |
| fold 5/5 | 0 | 0.8 | 0.75 (33/44) | 12.7 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 4, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 6, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.716 | n/a |
| fold 5/5 | 1 | 0.8 | 0.75 (33/44) | 18 | {'bend_pickup': 1, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 4, 'lying': 1, 'random': 9, 'sedentary_activity': 1, 'sit_abrupt': 2, 'stand_up_fast': 1, 'standing': 1, 'stumble_recovered': 0, 'vigorous': 0} | 0.723 | n/a |
| fold 5/5 | 2 | 0.8 | 0.727 (32/44) | 9.55 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'lying': 1, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.739 | n/a |
