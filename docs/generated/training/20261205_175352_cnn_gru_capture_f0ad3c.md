# Training run `20261205_175352_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 654 captures, 218 fall events
- Rooms: room_hugo, academy_3, kitchen_mateus, room_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.83 ms; train throughput: 1.91e+04 windows/s
- Augmentation: time stretch 0.2; gain sigma / noise 0.7 / 0.05

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.761 (498/654) | 6.21 over 4.62 h (13.9 h summed over seeds) | 0.75 ± 0.0522 | 1.28 |

Seed spread: models of the same fold differ by 0.0356 in fall recall, 1.23 false alarms per hour and 0.0238 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.382 (250/654) | 353 | 1.87 | 0.0295 (250/8466) |
| 0.05 | 0.911 (596/654) | 107 | 0.764 | 0.188 (596/3173) |
| 0.1 | 0.916 (599/654) | 56.7 | 0.49 | 0.29 (599/2064) |
| 0.2 | 0.893 (584/654) | 32.1 | 0.323 | 0.395 (584/1477) |
| 0.3 | 0.888 (581/654) | 24.1 | 0.268 | 0.452 (581/1284) |
| 0.4 | 0.882 (577/654) | 18.9 | 0.228 | 0.501 (577/1152) |
| 0.5 | 0.862 (564/654) | 15.1 | 0.18 | 0.552 (564/1021) |
| 0.6 | 0.853 (558/654) | 11.9 | 0.153 | 0.599 (558/931) |
| 0.7 | 0.81 (530/654) | 8.81 | 0.13 | 0.641 (530/827) |
| 0.8 | 0.761 (498/654) | 6.21 | 0.105 | 0.689 (498/723) |
| 0.9 | 0.671 (439/654) | 3.25 | 0.0571 | 0.787 (439/558) |
| 0.95 | 0.514 (336/654) | 1.3 | 0.0213 | 0.877 (336/383) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.801 (single models: 0.75).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.349 (76/218) | 356 | 1.88 | 0.0268 (76/2840) |
| 0.05 | 0.917 (200/218) | 118 | 0.808 | 0.177 (200/1128) |
| 0.1 | 0.922 (201/218) | 62.4 | 0.545 | 0.271 (201/743) |
| 0.2 | 0.936 (204/218) | 35.1 | 0.368 | 0.382 (204/534) |
| 0.3 | 0.917 (200/218) | 21.7 | 0.292 | 0.463 (200/432) |
| 0.4 | 0.894 (195/218) | 13.2 | 0.194 | 0.567 (195/344) |
| 0.5 | 0.876 (191/218) | 8.23 | 0.153 | 0.639 (191/299) |
| 0.6 | 0.83 (181/218) | 6.28 | 0.0972 | 0.713 (181/254) |
| 0.7 | 0.794 (173/218) | 4.33 | 0.0716 | 0.772 (173/224) |
| 0.8 | 0.702 (153/218) | 2.17 | 0.0512 | 0.827 (153/185) |
| 0.9 | 0.601 (131/218) | 1.3 | 0.023 | 0.897 (131/146) |
| 0.95 | 0.399 (87/218) | 0.217 | 0.00512 | 0.967 (87/90) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.41 (80/195) | 354 | 1.89 | 0.0351 (80/2280) |
| 0.05 | 0.862 (168/195) | 128 | 0.656 | 0.181 (168/928) |
| 0.1 | 0.877 (171/195) | 77.6 | 0.395 | 0.27 (171/634) |
| 0.2 | 0.872 (170/195) | 48.7 | 0.235 | 0.368 (170/462) |
| 0.3 | 0.892 (174/195) | 39.1 | 0.184 | 0.431 (174/404) |
| 0.4 | 0.887 (173/195) | 33.1 | 0.153 | 0.47 (173/368) |
| 0.5 | 0.897 (175/195) | 26.6 | 0.133 | 0.526 (175/333) |
| 0.6 | 0.892 (174/195) | 22.7 | 0.122 | 0.559 (174/311) |
| 0.7 | 0.831 (162/195) | 18.5 | 0.0918 | 0.596 (162/272) |
| 0.8 | 0.795 (155/195) | 13 | 0.0816 | 0.654 (155/237) |
| 0.9 | 0.744 (145/195) | 7.81 | 0.0442 | 0.763 (145/190) |
| 0.95 | 0.59 (115/195) | 3.12 | 0.0102 | 0.878 (115/131) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.385 (25/65) | 355 | 1.9 | 0.0328 (25/762) |
| 0.05 | 0.862 (56/65) | 142 | 0.704 | 0.167 (56/335) |
| 0.1 | 0.877 (57/65) | 84.4 | 0.439 | 0.25 (57/228) |
| 0.2 | 0.923 (60/65) | 54.7 | 0.306 | 0.349 (60/172) |
| 0.3 | 0.923 (60/65) | 41.4 | 0.224 | 0.414 (60/145) |
| 0.4 | 0.923 (60/65) | 26.6 | 0.143 | 0.526 (60/114) |
| 0.5 | 0.908 (59/65) | 17.2 | 0.102 | 0.615 (59/96) |
| 0.6 | 0.862 (56/65) | 14.8 | 0.051 | 0.683 (56/82) |
| 0.7 | 0.846 (55/65) | 9.37 | 0.0306 | 0.775 (55/71) |
| 0.8 | 0.738 (48/65) | 5.47 | 0.0204 | 0.828 (48/58) |
| 0.9 | 0.662 (43/65) | 3.91 | 0.0102 | 0.878 (43/49) |
| 0.95 | 0.446 (29/65) | 0.781 | 0 | 0.967 (29/30) |

### kitchen_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.513 (80/156) | 351 | 2 | 0.0356 (80/2249) |
| 0.05 | 0.974 (152/156) | 129 | 0.882 | 0.164 (152/925) |
| 0.1 | 0.929 (145/156) | 67.5 | 0.624 | 0.243 (145/596) |
| 0.2 | 0.859 (134/156) | 36 | 0.473 | 0.321 (134/417) |
| 0.3 | 0.821 (128/156) | 26.1 | 0.391 | 0.366 (128/350) |
| 0.4 | 0.808 (126/156) | 19 | 0.326 | 0.417 (126/302) |
| 0.5 | 0.75 (117/156) | 15.4 | 0.233 | 0.466 (117/251) |
| 0.6 | 0.718 (112/156) | 11.5 | 0.186 | 0.519 (112/216) |
| 0.7 | 0.654 (102/156) | 7.82 | 0.154 | 0.567 (102/180) |
| 0.8 | 0.596 (93/156) | 5.47 | 0.118 | 0.62 (93/150) |
| 0.9 | 0.455 (71/156) | 2.35 | 0.0645 | 0.71 (71/100) |
| 0.95 | 0.308 (48/156) | 1.04 | 0.0323 | 0.774 (48/62) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.5 (26/52) | 355 | 2 | 0.0344 (26/756) |
| 0.05 | 0.981 (51/52) | 142 | 0.892 | 0.155 (51/328) |
| 0.1 | 0.962 (50/52) | 75.1 | 0.72 | 0.227 (50/220) |
| 0.2 | 0.923 (48/52) | 37.5 | 0.505 | 0.324 (48/148) |
| 0.3 | 0.885 (46/52) | 16.4 | 0.452 | 0.411 (46/112) |
| 0.4 | 0.788 (41/52) | 10.2 | 0.29 | 0.488 (41/84) |
| 0.5 | 0.731 (38/52) | 9.38 | 0.204 | 0.528 (38/72) |
| 0.6 | 0.673 (35/52) | 6.25 | 0.0968 | 0.648 (35/54) |
| 0.7 | 0.615 (32/52) | 4.69 | 0.0753 | 0.696 (32/46) |
| 0.8 | 0.5 (26/52) | 1.56 | 0.0538 | 0.765 (26/34) |
| 0.9 | 0.365 (19/52) | 0 | 0.0323 | 0.864 (19/22) |
| 0.95 | 0.25 (13/52) | 0 | 0.0108 | 0.929 (13/14) |

### room_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.319 (46/144) | 356 | 1.66 | 0.0204 (46/2260) |
| 0.05 | 1 (144/144) | 91.6 | 0.804 | 0.182 (144/791) |
| 0.1 | 0.993 (143/144) | 37.8 | 0.545 | 0.298 (143/480) |
| 0.2 | 0.979 (141/144) | 19.8 | 0.384 | 0.404 (141/349) |
| 0.3 | 0.979 (141/144) | 12.9 | 0.33 | 0.465 (141/303) |
| 0.4 | 0.972 (140/144) | 9.27 | 0.295 | 0.507 (140/276) |
| 0.5 | 0.951 (137/144) | 6.69 | 0.244 | 0.557 (137/246) |
| 0.6 | 0.938 (135/144) | 5.15 | 0.211 | 0.597 (135/226) |
| 0.7 | 0.91 (131/144) | 2.57 | 0.19 | 0.639 (131/205) |
| 0.8 | 0.854 (123/144) | 1.8 | 0.155 | 0.676 (123/182) |
| 0.9 | 0.701 (101/144) | 0.515 | 0.0863 | 0.765 (101/132) |
| 0.95 | 0.424 (61/144) | 0.515 | 0.0387 | 0.803 (61/76) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.312 (15/48) | 358 | 1.66 | 0.0198 (15/756) |
| 0.05 | 1 (48/48) | 94.2 | 0.812 | 0.179 (48/268) |
| 0.1 | 1 (48/48) | 38.6 | 0.58 | 0.291 (48/165) |
| 0.2 | 1 (48/48) | 17.8 | 0.438 | 0.397 (48/121) |
| 0.3 | 0.979 (47/48) | 10 | 0.357 | 0.47 (47/100) |
| 0.4 | 0.979 (47/48) | 7.72 | 0.25 | 0.553 (47/85) |
| 0.5 | 0.979 (47/48) | 3.09 | 0.214 | 0.627 (47/75) |
| 0.6 | 0.938 (45/48) | 1.54 | 0.179 | 0.672 (45/67) |
| 0.7 | 0.896 (43/48) | 1.54 | 0.134 | 0.717 (43/60) |
| 0.8 | 0.792 (38/48) | 0.772 | 0.0982 | 0.76 (38/50) |
| 0.9 | 0.625 (30/48) | 0.772 | 0.0446 | 0.833 (30/36) |
| 0.95 | 0.25 (12/48) | 0 | 0.00893 | 0.923 (12/13) |

### room_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.277 (44/159) | 351 | 1.98 | 0.0262 (44/1677) |
| 0.05 | 0.83 (132/159) | 62.4 | 0.708 | 0.25 (132/529) |
| 0.1 | 0.881 (140/159) | 35.8 | 0.386 | 0.395 (140/354) |
| 0.2 | 0.874 (139/159) | 18.8 | 0.186 | 0.558 (139/249) |
| 0.3 | 0.868 (138/159) | 14.8 | 0.152 | 0.608 (138/227) |
| 0.4 | 0.868 (138/159) | 11.3 | 0.121 | 0.67 (138/206) |
| 0.5 | 0.849 (135/159) | 9.6 | 0.0947 | 0.707 (135/191) |
| 0.6 | 0.862 (137/159) | 6.11 | 0.0795 | 0.77 (137/178) |
| 0.7 | 0.849 (135/159) | 4.8 | 0.072 | 0.794 (135/170) |
| 0.8 | 0.799 (127/159) | 3.49 | 0.053 | 0.825 (127/154) |
| 0.9 | 0.767 (122/159) | 1.75 | 0.0265 | 0.897 (122/136) |
| 0.95 | 0.704 (112/159) | 0 | 0 | 0.982 (112/114) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.189 (10/53) | 356 | 2 | 0.0177 (10/566) |
| 0.05 | 0.849 (45/53) | 77.2 | 0.83 | 0.228 (45/197) |
| 0.1 | 0.868 (46/53) | 44.5 | 0.432 | 0.354 (46/130) |
| 0.2 | 0.906 (48/53) | 27.5 | 0.205 | 0.516 (48/93) |
| 0.3 | 0.887 (47/53) | 17 | 0.114 | 0.627 (47/75) |
| 0.4 | 0.887 (47/53) | 5.24 | 0.0795 | 0.77 (47/61) |
| 0.5 | 0.887 (47/53) | 0 | 0.0795 | 0.839 (47/56) |
| 0.6 | 0.849 (45/53) | 0 | 0.0455 | 0.882 (45/51) |
| 0.7 | 0.811 (43/53) | 0 | 0.0341 | 0.915 (43/47) |
| 0.8 | 0.774 (41/53) | 0 | 0.0227 | 0.953 (41/43) |
| 0.9 | 0.736 (39/53) | 0 | 0 | 1 (39/39) |
| 0.95 | 0.623 (33/53) | 0 | 0 | 1 (33/33) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 20 | 3/3 | 5.6, 8.0, 10.4, 26.0 ×2, 41.6, 47.3, 61.5, 79.6 ×3, 95.7 ×3, 118.7 ×2, 125.8, 134.5 ×2, 160.6 |
| `test228_20261124_185154_299126` | random | academy_3 | 10 | 3/3 | 91.0, 129.2 ×3, 239.0 ×2, 379.3, 443.3, 505.5, 632.7 |
| `test227_20261124_183834_557085` | random | academy_3 | 8 | 3/3 | 38.6 ×2, 224.2, 264.1, 310.1, 514.9, 523.5, 586.6 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 8 | 3/3 | 8.9, 38.9, 93.8 ×2, 370.7 ×2, 381.2, 529.0 |
| `test110_20261121_194050_742591` | lie_down_fast | room_hugo | 5 | 3/3 | 7.7 ×3, 17.9 ×2 |
| `test277_20261125_165552_470082` | chores | academy_3 | 5 | 3/3 | 22.1, 26.7, 32.8 ×2, 60.5 |
| `test581_20261201_192539_385554` | walking | room_rodrigo | 5 | 1/3 | 95.1, 108.1, 165.9, 268.4, 281.1 |
| `test787_20261202_153319_044692` | empty_adjacent_activity | kitchen_mateus | 5 | 2/3 | 22.9, 52.6, 54.1, 137.6 ×2 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 4 | 3/3 | 582.8, 776.5 ×3 |
| `test423_20261201_141859_264270` | lie_down_fast | kitchen_mateus | 4 | 3/3 | 9.8 ×3, 19.5 |
| `test113_20261121_194226_505006` | lie_down_fast | room_hugo | 3 | 3/3 | 6.5 ×3 |
| `test115_20261121_194342_030383` | lie_down_fast | room_hugo | 3 | 3/3 | 9.7 ×3 |
| `test116_20261121_194411_306419` | lie_down_fast | room_hugo | 3 | 3/3 | 7.1 ×2, 12.8 |
| `test122_20261121_194920_414880` | sit_abrupt | room_hugo | 3 | 3/3 | 15.3 ×3 |
| `test125_20261121_195147_494134` | sit_abrupt | room_hugo | 3 | 3/3 | 6.3 ×3 |
| `test129_20261122_103708_215117` | sit_abrupt | room_hugo | 3 | 3/3 | 7.6 ×3 |
| `test175_20261122_113159_274478` | door_slam | room_hugo | 3 | 3/3 | 7.1 ×3 |
| `test224_20261122_172340_777847` | random | room_hugo | 3 | 3/3 | 740.8 ×3 |
| `test230_20261124_190919_746289` | walking | academy_3 | 3 | 2/3 | 30.1 ×2, 158.7 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 3 | 3/3 | 9.1 ×2, 10.6 |

88 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test227_20261124_183834_557085` | random | academy_3 | 6 | 81.1 ×3, 150.1, 171.4, 514.4 |
| `test754_20261202_191938_465005` | door_pass | academy_3 | 6 | 8.0, 14.0 ×5 |
| `test114_20261121_194311_446702` | lie_down_fast | room_hugo | 5 | 14.8 ×5 |
| `test787_20261202_153319_044692` | empty_adjacent_activity | kitchen_mateus | 3 | 23.4, 54.3 ×2, 112.4, 137.8 |
| `test125_20261121_195147_494134` | sit_abrupt | room_hugo | 4 | 12.1 ×4 |
| `test220_20261122_152816_571072` | random | room_hugo | 4 | 289.0, 297.8 ×2, 422.0 |
| `test228_20261124_185154_299126` | random | academy_3 | 3 | 111.9, 578.5, 621.7, 633.7 |
| `test404_20261201_125630_045479` | sitting | kitchen_mateus | 4 | 66.4 ×4 |
| `test423_20261201_141859_264270` | lie_down_fast | kitchen_mateus | 4 | 15.7 ×4 |
| `test182_20261122_113712_515637` | door_pass | room_hugo | 3 | 5.1 ×2, 14.5 |
| `test207_20261122_124504_680940` | random | room_hugo | 3 | 199.0, 206.2, 226.1 |
| `test223_20261122_171113_786310` | chores | room_hugo | 2 | 16.4, 140.0, 180.3 |
| `test224_20261122_172340_777847` | random | room_hugo | 2 | 32.7, 660.1, 741.2 |
| `test226_20261124_183126_155659` | random | academy_3 | 3 | 84.3, 123.7, 279.7 |
| `test278_20261125_165916_864906` | chores | academy_3 | 3 | 8.0, 45.9, 134.9 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 3 | 363.9, 483.2, 546.5 |
| `test765_20261202_151824_614691` | door_pass | kitchen_mateus | 3 | 15.3 ×3 |
| `test767_20261202_151920_388842` | door_pass | kitchen_mateus | 3 | 8.6 ×2, 14.9 |
| `test771_20261202_152058_715591` | door_pass | kitchen_mateus | 3 | 7.7, 14.2 ×2 |
| `test110_20261121_194050_742591` | lie_down_fast | room_hugo | 2 | 17.5 ×2 |

48 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.659 (29/44) | 1.08 | {'bend_pickup': 2, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.737 | n/a |
| fold 1/5 | 1 | 0.8 | 0.818 (36/44) | 1.08 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 5, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.759 | n/a |
| fold 1/5 | 2 | 0.8 | 0.75 (33/44) | 3.24 | {'bend_pickup': 1, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 1} | 0.773 | n/a |
| fold 2/5 | 0 | 0.8 | 0.841 (37/44) | 5.4 | {'bend_pickup': 2, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 1, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.807 | n/a |
| fold 2/5 | 1 | 0.8 | 0.864 (38/44) | 7.56 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 4, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 1, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 5} | 0.771 | n/a |
| fold 2/5 | 2 | 0.8 | 0.818 (36/44) | 6.48 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 1, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.792 | n/a |
| fold 3/5 | 0 | 0.8 | 0.791 (34/43) | 2.17 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 3, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 0, 'sit_abrupt': 4, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.77 | n/a |
| fold 3/5 | 1 | 0.8 | 0.721 (31/43) | 2.17 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 3, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 1, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.775 | n/a |
| fold 3/5 | 2 | 0.8 | 0.767 (33/43) | 3.26 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 3, 'sit_abrupt': 4, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.828 | n/a |
| fold 4/5 | 0 | 0.8 | 0.698 (30/43) | 15.2 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 3, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'pet': 1, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.683 | n/a |
| fold 4/5 | 1 | 0.8 | 0.791 (34/43) | 9.77 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 1, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.612 | n/a |
| fold 4/5 | 2 | 0.8 | 0.698 (30/43) | 13 | {'bend_pickup': 0, 'chores': 9, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 2, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.703 | n/a |
| fold 5/5 | 0 | 0.8 | 0.75 (33/44) | 6.49 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'lying': 0, 'pet': 0, 'random': 3, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 2} | 0.772 | n/a |
| fold 5/5 | 1 | 0.8 | 0.75 (33/44) | 6.49 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 5, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 1} | 0.716 | n/a |
| fold 5/5 | 2 | 0.8 | 0.705 (31/44) | 9.74 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 8, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'walking': 0} | 0.755 | n/a |
