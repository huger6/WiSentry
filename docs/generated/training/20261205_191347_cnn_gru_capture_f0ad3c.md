# Training run `20261205_191347_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 655 captures, 218 fall events
- Rooms: room_hugo, academy_3, kitchen_mateus, room_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.69 ms; train throughput: 1.91e+04 windows/s
- Augmentation: time stretch 0.2; gain sigma / noise 0.2 / 0.05

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.726 (475/654) | 4.4 over 4.7 h (14.1 h summed over seeds) | 0.749 ± 0.0662 | 1.22 |

Seed spread: models of the same fold differ by 0.0558 in fall recall, 1.34 false alarms per hour and 0.043 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.347 (227/654) | 354 | 1.87 | 0.0265 (227/8581) |
| 0.05 | 0.849 (555/654) | 66.5 | 0.552 | 0.243 (555/2284) |
| 0.1 | 0.861 (563/654) | 35.4 | 0.319 | 0.374 (563/1506) |
| 0.2 | 0.824 (539/654) | 21.1 | 0.217 | 0.472 (539/1143) |
| 0.3 | 0.804 (526/654) | 16.1 | 0.183 | 0.521 (526/1010) |
| 0.4 | 0.797 (521/654) | 13 | 0.16 | 0.566 (521/921) |
| 0.5 | 0.794 (519/654) | 10.8 | 0.141 | 0.604 (519/859) |
| 0.6 | 0.778 (509/654) | 8.72 | 0.123 | 0.64 (509/795) |
| 0.7 | 0.765 (500/654) | 6.74 | 0.108 | 0.678 (500/738) |
| 0.8 | 0.726 (475/654) | 4.4 | 0.0895 | 0.725 (475/655) |
| 0.9 | 0.683 (447/654) | 1.99 | 0.0639 | 0.805 (447/555) |
| 0.95 | 0.575 (376/654) | 1.13 | 0.0401 | 0.851 (376/442) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.82 (single models: 0.749).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.321 (70/218) | 357 | 1.88 | 0.0244 (70/2874) |
| 0.05 | 0.858 (187/218) | 77.6 | 0.627 | 0.219 (187/852) |
| 0.1 | 0.885 (193/218) | 44.2 | 0.409 | 0.324 (193/595) |
| 0.2 | 0.89 (194/218) | 25.1 | 0.261 | 0.445 (194/436) |
| 0.3 | 0.89 (194/218) | 14.5 | 0.194 | 0.554 (194/350) |
| 0.4 | 0.844 (184/218) | 7.23 | 0.133 | 0.667 (184/276) |
| 0.5 | 0.798 (174/218) | 2.98 | 0.102 | 0.75 (174/232) |
| 0.6 | 0.766 (167/218) | 1.91 | 0.0742 | 0.807 (167/207) |
| 0.7 | 0.688 (150/218) | 1.28 | 0.046 | 0.862 (150/174) |
| 0.8 | 0.633 (138/218) | 0.425 | 0.0281 | 0.914 (138/151) |
| 0.9 | 0.569 (124/218) | 0.213 | 0.0205 | 0.932 (124/133) |
| 0.95 | 0.459 (100/218) | 0 | 0.0128 | 0.952 (100/105) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.415 (81/195) | 353 | 1.89 | 0.0356 (81/2277) |
| 0.05 | 0.815 (159/195) | 78.4 | 0.466 | 0.246 (159/647) |
| 0.1 | 0.836 (163/195) | 44 | 0.241 | 0.376 (163/434) |
| 0.2 | 0.821 (160/195) | 29.2 | 0.167 | 0.466 (160/343) |
| 0.3 | 0.815 (159/195) | 23.4 | 0.15 | 0.511 (159/311) |
| 0.4 | 0.805 (157/195) | 20.1 | 0.136 | 0.545 (157/288) |
| 0.5 | 0.81 (158/195) | 18.2 | 0.116 | 0.581 (158/272) |
| 0.6 | 0.795 (155/195) | 15.1 | 0.0952 | 0.618 (155/251) |
| 0.7 | 0.795 (155/195) | 13 | 0.068 | 0.662 (155/234) |
| 0.8 | 0.779 (152/195) | 8.85 | 0.0578 | 0.724 (152/210) |
| 0.9 | 0.749 (146/195) | 4.17 | 0.0442 | 0.825 (146/177) |
| 0.95 | 0.641 (125/195) | 2.08 | 0.0306 | 0.874 (125/143) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.415 (27/65) | 355 | 1.9 | 0.0354 (27/763) |
| 0.05 | 0.846 (55/65) | 88.3 | 0.52 | 0.23 (55/239) |
| 0.1 | 0.846 (55/65) | 57.8 | 0.327 | 0.311 (55/177) |
| 0.2 | 0.892 (58/65) | 35.9 | 0.245 | 0.42 (58/138) |
| 0.3 | 0.923 (60/65) | 26.6 | 0.153 | 0.531 (60/113) |
| 0.4 | 0.908 (59/65) | 14.8 | 0.0918 | 0.656 (59/90) |
| 0.5 | 0.815 (53/65) | 7.81 | 0.0612 | 0.746 (53/71) |
| 0.6 | 0.815 (53/65) | 3.91 | 0.051 | 0.828 (53/64) |
| 0.7 | 0.708 (46/65) | 3.12 | 0.0306 | 0.868 (46/53) |
| 0.8 | 0.662 (43/65) | 0.781 | 0.0102 | 0.956 (43/45) |
| 0.9 | 0.631 (41/65) | 0 | 0.0102 | 0.976 (41/42) |
| 0.95 | 0.508 (33/65) | 0 | 0.0102 | 0.971 (33/34) |

### kitchen_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.519 (81/156) | 351 | 2 | 0.0359 (81/2254) |
| 0.05 | 0.91 (142/156) | 84.4 | 0.642 | 0.214 (142/665) |
| 0.1 | 0.853 (133/156) | 44.8 | 0.409 | 0.308 (133/432) |
| 0.2 | 0.756 (118/156) | 25.5 | 0.301 | 0.379 (118/311) |
| 0.3 | 0.705 (110/156) | 18.2 | 0.247 | 0.425 (110/259) |
| 0.4 | 0.699 (109/156) | 14.6 | 0.211 | 0.474 (109/230) |
| 0.5 | 0.692 (108/156) | 11.5 | 0.194 | 0.512 (108/211) |
| 0.6 | 0.66 (103/156) | 9.38 | 0.165 | 0.542 (103/190) |
| 0.7 | 0.641 (100/156) | 7.56 | 0.158 | 0.565 (100/177) |
| 0.8 | 0.577 (90/156) | 4.69 | 0.129 | 0.608 (90/148) |
| 0.9 | 0.506 (79/156) | 1.56 | 0.0753 | 0.731 (79/108) |
| 0.95 | 0.404 (63/156) | 0.782 | 0.043 | 0.797 (63/79) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.442 (23/52) | 356 | 2 | 0.0304 (23/757) |
| 0.05 | 0.962 (50/52) | 106 | 0.71 | 0.192 (50/260) |
| 0.1 | 0.904 (47/52) | 55.5 | 0.538 | 0.27 (47/174) |
| 0.2 | 0.865 (45/52) | 31.3 | 0.344 | 0.372 (45/121) |
| 0.3 | 0.827 (43/52) | 14.1 | 0.28 | 0.473 (43/91) |
| 0.4 | 0.731 (38/52) | 7.04 | 0.161 | 0.594 (38/64) |
| 0.5 | 0.712 (37/52) | 2.35 | 0.118 | 0.698 (37/53) |
| 0.6 | 0.615 (32/52) | 2.35 | 0.086 | 0.727 (32/44) |
| 0.7 | 0.538 (28/52) | 0.782 | 0.086 | 0.757 (28/37) |
| 0.8 | 0.423 (22/52) | 0 | 0.0645 | 0.786 (22/28) |
| 0.9 | 0.346 (18/52) | 0 | 0.043 | 0.818 (18/22) |
| 0.95 | 0.288 (15/52) | 0 | 0.0215 | 0.882 (15/17) |

### room_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.292 (42/144) | 359 | 1.66 | 0.0178 (42/2358) |
| 0.05 | 0.986 (142/144) | 47.2 | 0.536 | 0.266 (142/533) |
| 0.1 | 0.951 (137/144) | 21 | 0.339 | 0.396 (137/346) |
| 0.2 | 0.91 (131/144) | 12.1 | 0.244 | 0.489 (131/268) |
| 0.3 | 0.882 (127/144) | 9.43 | 0.211 | 0.529 (127/240) |
| 0.4 | 0.861 (124/144) | 7.74 | 0.188 | 0.564 (124/220) |
| 0.5 | 0.847 (122/144) | 6.29 | 0.167 | 0.595 (122/205) |
| 0.6 | 0.84 (121/144) | 4.84 | 0.152 | 0.63 (121/192) |
| 0.7 | 0.826 (119/144) | 2.9 | 0.143 | 0.665 (119/179) |
| 0.8 | 0.764 (110/144) | 1.94 | 0.122 | 0.692 (110/159) |
| 0.9 | 0.701 (101/144) | 0.968 | 0.0982 | 0.732 (101/138) |
| 0.95 | 0.556 (80/144) | 0.726 | 0.0595 | 0.777 (80/103) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.292 (14/48) | 359 | 1.66 | 0.0178 (14/787) |
| 0.05 | 1 (48/48) | 50.1 | 0.625 | 0.251 (48/191) |
| 0.1 | 0.979 (47/48) | 23.9 | 0.402 | 0.367 (47/128) |
| 0.2 | 0.938 (45/48) | 12.3 | 0.25 | 0.489 (45/92) |
| 0.3 | 0.917 (44/48) | 8.71 | 0.232 | 0.53 (44/83) |
| 0.4 | 0.875 (42/48) | 2.9 | 0.205 | 0.609 (42/69) |
| 0.5 | 0.833 (40/48) | 0.726 | 0.179 | 0.656 (40/61) |
| 0.6 | 0.833 (40/48) | 0.726 | 0.125 | 0.727 (40/55) |
| 0.7 | 0.792 (38/48) | 0.726 | 0.0625 | 0.826 (38/46) |
| 0.8 | 0.75 (36/48) | 0.726 | 0.0357 | 0.878 (36/41) |
| 0.9 | 0.604 (29/48) | 0.726 | 0.0268 | 0.879 (29/33) |
| 0.95 | 0.438 (21/48) | 0 | 0.0179 | 0.913 (21/23) |

### room_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.145 (23/159) | 354 | 2 | 0.0136 (23/1692) |
| 0.05 | 0.704 (112/159) | 51.5 | 0.576 | 0.255 (112/439) |
| 0.1 | 0.818 (130/159) | 31 | 0.284 | 0.442 (130/294) |
| 0.2 | 0.818 (130/159) | 16.6 | 0.152 | 0.588 (130/221) |
| 0.3 | 0.818 (130/159) | 12.2 | 0.117 | 0.65 (130/200) |
| 0.4 | 0.824 (131/159) | 8.29 | 0.0985 | 0.716 (131/183) |
| 0.5 | 0.824 (131/159) | 5.67 | 0.0795 | 0.766 (131/171) |
| 0.6 | 0.818 (130/159) | 3.93 | 0.072 | 0.802 (130/162) |
| 0.7 | 0.792 (126/159) | 1.75 | 0.0568 | 0.851 (126/148) |
| 0.8 | 0.774 (123/159) | 0.873 | 0.0417 | 0.891 (123/138) |
| 0.9 | 0.761 (121/159) | 0.873 | 0.0303 | 0.917 (121/132) |
| 0.95 | 0.679 (108/159) | 0.873 | 0.0227 | 0.923 (108/117) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.113 (6/53) | 357 | 2 | 0.0106 (6/567) |
| 0.05 | 0.642 (34/53) | 62.8 | 0.659 | 0.21 (34/162) |
| 0.1 | 0.83 (44/53) | 39.3 | 0.375 | 0.379 (44/116) |
| 0.2 | 0.868 (46/53) | 19.6 | 0.205 | 0.541 (46/85) |
| 0.3 | 0.887 (47/53) | 5.24 | 0.102 | 0.746 (47/63) |
| 0.4 | 0.849 (45/53) | 2.62 | 0.0568 | 0.849 (45/53) |
| 0.5 | 0.83 (44/53) | 0 | 0.0341 | 0.936 (44/47) |
| 0.6 | 0.792 (42/53) | 0 | 0.0227 | 0.955 (42/44) |
| 0.7 | 0.717 (38/53) | 0 | 0 | 1 (38/38) |
| 0.8 | 0.698 (37/53) | 0 | 0 | 1 (37/37) |
| 0.9 | 0.679 (36/53) | 0 | 0 | 1 (36/36) |
| 0.95 | 0.585 (31/53) | 0 | 0 | 1 (31/31) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 13 | 3/3 | 6.3, 12.3, 25.7, 41.7 ×2, 79.8 ×3, 95.8 ×2, 125.6, 134.7, 142.6 |
| `test227_20261124_183834_557085` | random | academy_3 | 10 | 3/3 | 21.4, 134.7, 152.2, 164.7, 224.5, 327.2, 514.6, 524.5, 551.8, 631.7 |
| `test277_20261125_165552_470082` | chores | academy_3 | 6 | 2/3 | 9.7, 32.7 ×2, 65.1, 68.7, 94.6 |
| `test224_20261122_172340_777847` | random | room_hugo | 5 | 3/3 | 31.0, 535.3 ×3, 740.7 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 5 | 3/3 | 209.6, 266.5, 583.0 ×2, 776.8 |
| `test110_20261121_194050_742591` | lie_down_fast | room_hugo | 4 | 3/3 | 7.5 ×2, 8.7, 17.6 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 4 | 2/3 | 93.7, 255.9, 365.1, 411.4 |
| `test477_20261201_152110_802749` | walking | kitchen_mateus | 4 | 2/3 | 24.1, 61.5, 189.7, 332.9 |
| `test111_20261121_194125_145389` | lie_down_fast | room_hugo | 3 | 3/3 | 5.8 ×3 |
| `test116_20261121_194411_306419` | lie_down_fast | room_hugo | 3 | 3/3 | 7.3 ×3 |
| `test125_20261121_195147_494134` | sit_abrupt | room_hugo | 3 | 3/3 | 7.5, 12.3 ×2 |
| `test228_20261124_185154_299126` | random | academy_3 | 3 | 3/3 | 128.9, 390.8, 443.3 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 3 | 3/3 | 9.1 ×3 |
| `test405_20261201_133601_171580` | random | kitchen_mateus | 3 | 3/3 | 43.0, 343.3 ×2 |
| `test423_20261201_141859_264270` | lie_down_fast | kitchen_mateus | 3 | 3/3 | 10.1, 11.6, 17.8 |
| `test430_20261201_142426_834974` | lie_down_fast | kitchen_mateus | 3 | 3/3 | 8.6 ×3 |
| `test446_20261201_144430_443087` | sit_abrupt | kitchen_mateus | 3 | 3/3 | 8.2 ×2, 10.9 |
| `test452_20261201_145254_282964` | stumble_recovered | kitchen_mateus | 3 | 3/3 | 7.6 ×3 |
| `test454_20261201_145408_283311` | stumble_recovered | kitchen_mateus | 3 | 3/3 | 8.3 ×3 |
| `test460_20261201_145916_012101` | crouch_kneel | kitchen_mateus | 3 | 3/3 | 8.1 ×2, 9.9 |

71 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test220_20261122_152816_571072` | random | room_hugo | 2 | 289.0 ×2 |
| `test278_20261125_165916_864906` | chores | academy_3 | 2 | 5.3, 8.7 |
| `test423_20261201_141859_264270` | lie_down_fast | kitchen_mateus | 2 | 19.9 ×2 |
| `test754_20261202_191938_465005` | door_pass | academy_3 | 2 | 14.1 ×2 |
| `test110_20261121_194050_742591` | lie_down_fast | room_hugo | 1 | 10.6 |
| `test116_20261121_194411_306419` | lie_down_fast | room_hugo | 1 | 12.5 |
| `test129_20261122_103708_215117` | sit_abrupt | room_hugo | 1 | 9.9 |
| `test207_20261122_124504_680940` | random | room_hugo | 1 | 206.7 |
| `test218_20261122_151816_869563` | walking | room_hugo | 1 | 70.9 |
| `test223_20261122_171113_786310` | chores | room_hugo | 1 | 108.3 |
| `test227_20261124_183834_557085` | random | academy_3 | 1 | 212.9 |
| `test228_20261124_185154_299126` | random | academy_3 | 1 | 111.9 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 1 | 11.6 |
| `test329_20261125_182607_439055` | crouch_kneel | academy_3 | 1 | 13.5 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 1 | 93.4 |
| `test432_20261201_142622_937937` | lie_down_fast | kitchen_mateus | 1 | 7.3 |
| `test592_20261201_201357_775742` | lie_down_fast | room_rodrigo | 1 | 9.4 |
| `test634_20261201_210956_460287` | vigorous | room_rodrigo | 1 | 44.2 |
| `test760_20261202_192239_490651` | door_pass | academy_3 | 1 | 13.7 |
| `test769_20261202_152005_889974` | door_pass | kitchen_mateus | 1 | 8.2 |

2 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.705 (31/44) | 3.21 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 1} | 0.778 | n/a |
| fold 1/5 | 1 | 0.8 | 0.682 (30/44) | 4.28 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 3} | 0.729 | n/a |
| fold 1/5 | 2 | 0.8 | 0.614 (27/44) | 3.21 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 3, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.668 | n/a |
| fold 2/5 | 0 | 0.8 | 0.727 (32/44) | 2.13 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.753 | n/a |
| fold 2/5 | 1 | 0.8 | 0.705 (31/44) | 2.13 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.763 | n/a |
| fold 2/5 | 2 | 0.8 | 0.864 (38/44) | 3.2 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 3, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.853 | n/a |
| fold 3/5 | 0 | 0.8 | 0.698 (30/43) | 6.37 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 1, 'door_pass': 3, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.719 | n/a |
| fold 3/5 | 1 | 0.8 | 0.674 (29/43) | 1.06 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.716 | n/a |
| fold 3/5 | 2 | 0.8 | 0.605 (26/43) | 4.25 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 1} | 0.657 | n/a |
| fold 4/5 | 0 | 0.8 | 0.884 (38/43) | 2.12 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 1, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.848 | n/a |
| fold 4/5 | 1 | 0.8 | 0.884 (38/43) | 3.18 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.805 | n/a |
| fold 4/5 | 2 | 0.8 | 0.698 (30/43) | 1.06 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.803 | n/a |
| fold 5/5 | 0 | 0.8 | 0.75 (33/44) | 12.7 | {'bend_pickup': 1, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 6, 'lying': 0, 'random': 7, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.726 | n/a |
| fold 5/5 | 1 | 0.8 | 0.75 (33/44) | 6.37 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.8 | n/a |
| fold 5/5 | 2 | 0.8 | 0.659 (29/44) | 10.6 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.617 | n/a |
