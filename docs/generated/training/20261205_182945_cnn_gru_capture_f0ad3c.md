# Training run `20261205_182945_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 655 captures, 218 fall events
- Rooms: sala_hugo, academy_3, cozinha_mateus, sala_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.42 ms; train throughput: 1.85e+04 windows/s
- Augmentation: time stretch 0.2; gain sigma / noise 0.7 / 0.2

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.76 (497/654) | 5.25 over 4.7 h (14.1 h summed over seeds) | 0.764 ± 0.0651 | 1.32 |

Seed spread: models of the same fold differ by 0.0447 in fall recall, 0.663 false alarms per hour and 0.0322 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.381 (249/654) | 352 | 1.87 | 0.0291 (249/8546) |
| 0.05 | 0.888 (581/654) | 108 | 0.801 | 0.179 (581/3252) |
| 0.1 | 0.92 (602/654) | 57.2 | 0.531 | 0.282 (602/2136) |
| 0.2 | 0.916 (599/654) | 31.5 | 0.353 | 0.395 (599/1515) |
| 0.3 | 0.893 (584/654) | 22.1 | 0.278 | 0.46 (584/1269) |
| 0.4 | 0.878 (574/654) | 16.7 | 0.237 | 0.508 (574/1131) |
| 0.5 | 0.852 (557/654) | 13.2 | 0.195 | 0.552 (557/1009) |
| 0.6 | 0.83 (543/654) | 9.93 | 0.16 | 0.603 (543/901) |
| 0.7 | 0.809 (529/654) | 7.52 | 0.129 | 0.651 (529/812) |
| 0.8 | 0.76 (497/654) | 5.25 | 0.105 | 0.699 (497/711) |
| 0.9 | 0.645 (422/654) | 2.34 | 0.0588 | 0.796 (422/530) |
| 0.95 | 0.529 (346/654) | 0.567 | 0.0307 | 0.878 (346/394) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.826 (single models: 0.764).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.358 (78/218) | 356 | 1.88 | 0.0272 (78/2869) |
| 0.05 | 0.913 (199/218) | 117 | 0.829 | 0.175 (199/1140) |
| 0.1 | 0.936 (204/218) | 64.9 | 0.581 | 0.263 (204/776) |
| 0.2 | 0.945 (206/218) | 32.8 | 0.384 | 0.387 (206/532) |
| 0.3 | 0.913 (199/218) | 21.9 | 0.289 | 0.461 (199/432) |
| 0.4 | 0.89 (194/218) | 10.8 | 0.21 | 0.574 (194/338) |
| 0.5 | 0.844 (184/218) | 6.38 | 0.161 | 0.648 (184/284) |
| 0.6 | 0.821 (179/218) | 3.83 | 0.123 | 0.716 (179/250) |
| 0.7 | 0.761 (166/218) | 2.34 | 0.0767 | 0.79 (166/210) |
| 0.8 | 0.711 (155/218) | 1.7 | 0.0435 | 0.852 (155/182) |
| 0.9 | 0.601 (131/218) | 0.213 | 0.0256 | 0.916 (131/143) |
| 0.95 | 0.468 (102/218) | 0.213 | 0.0102 | 0.944 (102/108) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.41 (80/195) | 353 | 1.89 | 0.0351 (80/2276) |
| 0.05 | 0.795 (155/195) | 128 | 0.694 | 0.165 (155/937) |
| 0.1 | 0.872 (170/195) | 69.8 | 0.442 | 0.276 (170/617) |
| 0.2 | 0.897 (175/195) | 41.9 | 0.282 | 0.391 (175/448) |
| 0.3 | 0.887 (173/195) | 32 | 0.214 | 0.451 (173/384) |
| 0.4 | 0.877 (171/195) | 26.6 | 0.184 | 0.49 (171/349) |
| 0.5 | 0.846 (165/195) | 21.6 | 0.143 | 0.534 (165/309) |
| 0.6 | 0.841 (164/195) | 16.9 | 0.112 | 0.594 (164/276) |
| 0.7 | 0.826 (161/195) | 14.3 | 0.0816 | 0.639 (161/252) |
| 0.8 | 0.79 (154/195) | 10.9 | 0.0748 | 0.678 (154/227) |
| 0.9 | 0.692 (135/195) | 5.21 | 0.051 | 0.776 (135/174) |
| 0.95 | 0.61 (119/195) | 1.56 | 0.0306 | 0.869 (119/137) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.415 (27/65) | 354 | 1.9 | 0.0355 (27/761) |
| 0.05 | 0.846 (55/65) | 132 | 0.694 | 0.172 (55/319) |
| 0.1 | 0.877 (57/65) | 79.7 | 0.449 | 0.257 (57/222) |
| 0.2 | 0.923 (60/65) | 49.2 | 0.316 | 0.364 (60/165) |
| 0.3 | 0.908 (59/65) | 35.9 | 0.224 | 0.437 (59/135) |
| 0.4 | 0.892 (58/65) | 18.7 | 0.153 | 0.558 (58/104) |
| 0.5 | 0.877 (57/65) | 13.3 | 0.112 | 0.64 (57/89) |
| 0.6 | 0.831 (54/65) | 7.81 | 0.0918 | 0.72 (54/75) |
| 0.7 | 0.785 (51/65) | 4.69 | 0.0408 | 0.823 (51/62) |
| 0.8 | 0.738 (48/65) | 3.91 | 0.0102 | 0.873 (48/55) |
| 0.9 | 0.662 (43/65) | 0.781 | 0.0102 | 0.935 (43/46) |
| 0.95 | 0.554 (36/65) | 0.781 | 0 | 0.947 (36/38) |

### cozinha_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.551 (86/156) | 347 | 2 | 0.0385 (86/2235) |
| 0.05 | 0.974 (152/156) | 131 | 0.907 | 0.162 (152/939) |
| 0.1 | 0.923 (144/156) | 69.1 | 0.659 | 0.234 (144/615) |
| 0.2 | 0.891 (139/156) | 36.2 | 0.491 | 0.323 (139/431) |
| 0.3 | 0.833 (130/156) | 22.4 | 0.391 | 0.383 (130/339) |
| 0.4 | 0.808 (126/156) | 15.9 | 0.333 | 0.43 (126/293) |
| 0.5 | 0.756 (118/156) | 11.5 | 0.276 | 0.472 (118/250) |
| 0.6 | 0.712 (111/156) | 9.38 | 0.229 | 0.502 (111/221) |
| 0.7 | 0.673 (105/156) | 6.78 | 0.179 | 0.553 (105/190) |
| 0.8 | 0.622 (97/156) | 4.43 | 0.14 | 0.618 (97/157) |
| 0.9 | 0.455 (71/156) | 1.56 | 0.0681 | 0.74 (71/96) |
| 0.95 | 0.314 (49/156) | 0.521 | 0.0358 | 0.803 (49/61) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.481 (25/52) | 352 | 2 | 0.0332 (25/752) |
| 0.05 | 0.981 (51/52) | 142 | 0.957 | 0.152 (51/336) |
| 0.1 | 0.981 (51/52) | 79 | 0.796 | 0.218 (51/234) |
| 0.2 | 0.942 (49/52) | 33.6 | 0.527 | 0.333 (49/147) |
| 0.3 | 0.827 (43/52) | 21.9 | 0.398 | 0.377 (43/114) |
| 0.4 | 0.788 (41/52) | 9.38 | 0.29 | 0.494 (41/83) |
| 0.5 | 0.673 (35/52) | 4.69 | 0.226 | 0.547 (35/64) |
| 0.6 | 0.673 (35/52) | 1.56 | 0.172 | 0.636 (35/55) |
| 0.7 | 0.635 (33/52) | 1.56 | 0.118 | 0.688 (33/48) |
| 0.8 | 0.558 (29/52) | 1.56 | 0.0753 | 0.744 (29/39) |
| 0.9 | 0.423 (22/52) | 0 | 0.0215 | 0.917 (22/24) |
| 0.95 | 0.25 (13/52) | 0 | 0.0108 | 0.929 (13/14) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.34 (49/144) | 356 | 1.66 | 0.0209 (49/2349) |
| 0.05 | 0.993 (143/144) | 86.4 | 0.795 | 0.182 (143/787) |
| 0.1 | 0.993 (143/144) | 40.2 | 0.539 | 0.288 (143/497) |
| 0.2 | 0.965 (139/144) | 20.8 | 0.36 | 0.399 (139/348) |
| 0.3 | 0.944 (136/144) | 14 | 0.312 | 0.453 (136/300) |
| 0.4 | 0.931 (134/144) | 9.92 | 0.274 | 0.502 (134/267) |
| 0.5 | 0.91 (131/144) | 7.5 | 0.238 | 0.541 (131/242) |
| 0.6 | 0.903 (130/144) | 4.6 | 0.199 | 0.602 (130/216) |
| 0.7 | 0.882 (127/144) | 3.39 | 0.176 | 0.635 (127/200) |
| 0.8 | 0.819 (118/144) | 2.42 | 0.143 | 0.67 (118/176) |
| 0.9 | 0.674 (97/144) | 1.21 | 0.0833 | 0.746 (97/130) |
| 0.95 | 0.472 (68/144) | 0 | 0.0446 | 0.819 (68/83) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.312 (15/48) | 359 | 1.66 | 0.0191 (15/786) |
| 0.05 | 1 (48/48) | 95.8 | 0.839 | 0.171 (48/280) |
| 0.1 | 1 (48/48) | 45 | 0.545 | 0.277 (48/173) |
| 0.2 | 0.979 (47/48) | 19.6 | 0.402 | 0.395 (47/119) |
| 0.3 | 0.979 (47/48) | 10.9 | 0.339 | 0.47 (47/100) |
| 0.4 | 0.958 (46/48) | 5.81 | 0.241 | 0.568 (46/81) |
| 0.5 | 0.938 (45/48) | 2.9 | 0.205 | 0.625 (45/72) |
| 0.6 | 0.938 (45/48) | 2.9 | 0.161 | 0.672 (45/67) |
| 0.7 | 0.833 (40/48) | 2.18 | 0.107 | 0.727 (40/55) |
| 0.8 | 0.771 (37/48) | 0.726 | 0.0714 | 0.804 (37/46) |
| 0.9 | 0.583 (28/48) | 0 | 0.0625 | 0.8 (28/35) |
| 0.95 | 0.417 (20/48) | 0 | 0.0268 | 0.87 (20/23) |

### sala_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.214 (34/159) | 353 | 1.98 | 0.0202 (34/1686) |
| 0.05 | 0.824 (131/159) | 76.4 | 0.818 | 0.222 (131/589) |
| 0.1 | 0.912 (145/159) | 46.7 | 0.485 | 0.356 (145/407) |
| 0.2 | 0.918 (146/159) | 25.3 | 0.277 | 0.507 (146/288) |
| 0.3 | 0.912 (145/159) | 19.2 | 0.186 | 0.589 (145/246) |
| 0.4 | 0.899 (143/159) | 14 | 0.148 | 0.644 (143/222) |
| 0.5 | 0.899 (143/159) | 12.2 | 0.114 | 0.688 (143/208) |
| 0.6 | 0.868 (138/159) | 8.73 | 0.0909 | 0.734 (138/188) |
| 0.7 | 0.855 (136/159) | 4.8 | 0.0682 | 0.8 (136/170) |
| 0.8 | 0.805 (128/159) | 2.18 | 0.053 | 0.848 (128/151) |
| 0.9 | 0.748 (119/159) | 0.873 | 0.0265 | 0.915 (119/130) |
| 0.95 | 0.692 (110/159) | 0 | 0.00758 | 0.973 (110/113) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.208 (11/53) | 361 | 2 | 0.0193 (11/570) |
| 0.05 | 0.849 (45/53) | 86.4 | 0.83 | 0.22 (45/205) |
| 0.1 | 0.906 (48/53) | 52.4 | 0.545 | 0.327 (48/147) |
| 0.2 | 0.943 (50/53) | 27.5 | 0.284 | 0.495 (50/101) |
| 0.3 | 0.943 (50/53) | 18.3 | 0.182 | 0.602 (50/83) |
| 0.4 | 0.925 (49/53) | 9.17 | 0.148 | 0.7 (49/70) |
| 0.5 | 0.887 (47/53) | 3.93 | 0.0909 | 0.797 (47/59) |
| 0.6 | 0.849 (45/53) | 2.62 | 0.0568 | 0.849 (45/53) |
| 0.7 | 0.792 (42/53) | 0 | 0.0341 | 0.933 (42/45) |
| 0.8 | 0.774 (41/53) | 0 | 0.0114 | 0.976 (41/42) |
| 0.9 | 0.717 (38/53) | 0 | 0 | 1 (38/38) |
| 0.95 | 0.623 (33/53) | 0 | 0 | 1 (33/33) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 16 | 3/3 | 26.1 ×2, 41.8, 45.9, 61.7, 67.3, 79.7 ×3, 95.6, 119.3, 125.8, 134.2 ×2, 150.8 ×2 |
| `test227_20261124_183834_557085` | random | academy_3 | 14 | 3/3 | 33.2, 38.5, 81.2, 150.3, 164.0, 231.4, 406.4, 514.7 ×2, 524.7, 551.7 ×3, 586.4 |
| `test403_20261201_123149_651536` | random | cozinha_mateus | 7 | 3/3 | 8.5, 72.8, 94.1, 263.1, 364.1, 370.9, 579.4 |
| `test224_20261122_172340_777847` | random | sala_hugo | 5 | 3/3 | 56.7, 535.1 ×2, 740.7 ×2 |
| `test228_20261124_185154_299126` | random | academy_3 | 5 | 3/3 | 111.9, 128.7, 135.9, 513.4, 633.2 |
| `test402_20261201_121354_007415` | random | cozinha_mateus | 5 | 3/3 | 266.2, 310.6, 582.9 ×2, 776.3 |
| `test220_20261122_152816_571072` | random | sala_hugo | 4 | 3/3 | 39.9, 289.0, 293.0 ×2 |
| `test277_20261125_165552_470082` | chores | academy_3 | 4 | 3/3 | 32.7 ×2, 38.7, 70.9 |
| `test423_20261201_141859_264270` | lie_down_fast | cozinha_mateus | 4 | 3/3 | 9.8 ×2, 16.6, 19.5 |
| `test110_20261121_194050_742591` | lie_down_fast | sala_hugo | 3 | 3/3 | 8.1 ×3 |
| `test111_20261121_194125_145389` | lie_down_fast | sala_hugo | 3 | 3/3 | 5.7 ×3 |
| `test115_20261121_194342_030383` | lie_down_fast | sala_hugo | 3 | 3/3 | 9.3 ×3 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 3 | 3/3 | 7.3 ×3 |
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 3 | 3/3 | 15.4 ×3 |
| `test125_20261121_195147_494134` | sit_abrupt | sala_hugo | 3 | 3/3 | 7.1 ×2, 12.3 |
| `test129_20261122_103708_215117` | sit_abrupt | sala_hugo | 3 | 3/3 | 7.8 ×3 |
| `test175_20261122_113159_274478` | door_slam | sala_hugo | 3 | 3/3 | 6.8 ×3 |
| `test273_20261125_165030_245756` | fall_recovered | academy_3 | 3 | 3/3 | 27.1 ×3 |
| `test292_20261125_175350_836907` | lie_down_fast | academy_3 | 3 | 3/3 | 9.7 ×3 |
| `test387_20261201_113542_554761` | fall_recovered | cozinha_mateus | 3 | 3/3 | 27.8 ×3 |

78 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test228_20261124_185154_299126` | random | academy_3 | 6 | 41.6, 48.5, 111.8 ×2, 129.2 ×3, 380.0, 390.8, 424.4, 767.1 |
| `test787_20261202_153319_044692` | empty_adjacent_activity | cozinha_mateus | 6 | 23.3 ×4, 27.4, 53.4, 138.1 ×3, 145.0 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 5 | 70.9 ×4, 73.3 ×3, 74.5 |
| `test227_20261124_183834_557085` | random | academy_3 | 5 | 38.5, 50.9 ×2, 81.2, 150.1, 514.4, 631.5 ×2 |
| `test220_20261122_152816_571072` | random | sala_hugo | 4 | 10.6, 56.5, 288.8, 297.7 ×3, 422.0 |
| `test423_20261201_141859_264270` | lie_down_fast | cozinha_mateus | 6 | 11.8 ×4, 15.4, 19.7 ×2 |
| `test769_20261202_152005_889974` | door_pass | cozinha_mateus | 7 | 8.2 ×7 |
| `test114_20261121_194311_446702` | lie_down_fast | sala_hugo | 6 | 14.8 ×6 |
| `test754_20261202_191938_465005` | door_pass | academy_3 | 6 | 14.1 ×6 |
| `test113_20261121_194226_505006` | lie_down_fast | sala_hugo | 4 | 7.1 ×3, 14.0 ×2 |
| `test125_20261121_195147_494134` | sit_abrupt | sala_hugo | 5 | 12.1 ×5 |
| `test164_20261122_112006_278360` | bend_pickup | sala_hugo | 5 | 16.8 ×5 |
| `test277_20261125_165552_470082` | chores | academy_3 | 4 | 9.7, 68.2, 70.6, 113.1, 116.0 |
| `test403_20261201_123149_651536` | random | cozinha_mateus | 4 | 15.9, 48.5, 60.8, 93.4 |
| `test110_20261121_194050_742591` | lie_down_fast | sala_hugo | 2 | 7.0, 10.4, 17.3 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 3 | 16.4, 126.3, 292.4 |
| `test226_20261124_183126_155659` | random | academy_3 | 2 | 84.3, 281.3, 284.0 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 3 | 11.3 ×3 |
| `test405_20261201_133601_171580` | random | cozinha_mateus | 3 | 54.1, 150.3, 263.3 |
| `test762_20261202_151336_524021` | drop_object | cozinha_mateus | 3 | 5.3 ×3 |

56 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.682 (30/44) | 2.14 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.76 | n/a |
| fold 1/5 | 1 | 0.8 | 0.818 (36/44) | 3.21 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 6, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 4, 'vigorous': 0, 'walking': 1} | 0.755 | n/a |
| fold 1/5 | 2 | 0.8 | 0.636 (28/44) | 2.14 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 4, 'vigorous': 0, 'walking': 0} | 0.656 | n/a |
| fold 2/5 | 0 | 0.8 | 0.75 (33/44) | 1.07 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.809 | n/a |
| fold 2/5 | 1 | 0.8 | 0.705 (31/44) | 5.33 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.846 | n/a |
| fold 2/5 | 2 | 0.8 | 0.682 (30/44) | 2.13 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.801 | n/a |
| fold 3/5 | 0 | 0.8 | 0.698 (30/43) | 4.25 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 2, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 1} | 0.71 | n/a |
| fold 3/5 | 1 | 0.8 | 0.791 (34/43) | 4.25 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 3, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.801 | n/a |
| fold 3/5 | 2 | 0.8 | 0.674 (29/43) | 4.25 | {'bend_pickup': 1, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 2} | 0.681 | n/a |
| fold 4/5 | 0 | 0.8 | 0.907 (39/43) | 2.12 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.843 | n/a |
| fold 4/5 | 1 | 0.8 | 0.837 (36/43) | 3.18 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 1, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.842 | n/a |
| fold 4/5 | 2 | 0.8 | 0.86 (37/43) | 2.12 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.833 | n/a |
| fold 5/5 | 0 | 0.8 | 0.773 (34/44) | 14.9 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'random': 7, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.688 | n/a |
| fold 5/5 | 1 | 0.8 | 0.75 (33/44) | 13.8 | {'bend_pickup': 1, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 2, 'lie_down_fast': 3, 'lying': 0, 'random': 8, 'sedentary_activity': 0, 'sit_abrupt': 4, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.676 | n/a |
| fold 5/5 | 2 | 0.8 | 0.841 (37/44) | 13.8 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 4, 'lying': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.763 | n/a |
