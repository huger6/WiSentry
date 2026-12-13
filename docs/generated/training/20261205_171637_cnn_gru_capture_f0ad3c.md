# Training run `20261205_171637_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 654 captures, 218 fall events
- Rooms: room_hugo, academy_3, kitchen_mateus, room_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 3.08 ms; train throughput: 1.97e+04 windows/s
- Augmentation: time stretch 0.2; gain sigma / noise 0.2 / 0.05

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.729 (477/654) | 6.79 over 4.62 h (13.9 h summed over seeds) | 0.721 ± 0.0615 | 1.22 |

Seed spread: models of the same fold differ by 0.0264 in fall recall, 1.17 false alarms per hour and 0.0368 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.356 (233/654) | 354 | 1.88 | 0.0274 (233/8490) |
| 0.05 | 0.864 (565/654) | 60.9 | 0.494 | 0.266 (565/2127) |
| 0.1 | 0.861 (563/654) | 28.3 | 0.287 | 0.415 (563/1357) |
| 0.2 | 0.839 (549/654) | 18.3 | 0.19 | 0.514 (549/1069) |
| 0.3 | 0.823 (538/654) | 14.7 | 0.161 | 0.555 (538/969) |
| 0.4 | 0.812 (531/654) | 12 | 0.137 | 0.598 (531/888) |
| 0.5 | 0.798 (522/654) | 10.8 | 0.122 | 0.623 (522/838) |
| 0.6 | 0.778 (509/654) | 9.24 | 0.111 | 0.646 (509/788) |
| 0.7 | 0.755 (494/654) | 7.58 | 0.101 | 0.669 (494/738) |
| 0.8 | 0.729 (477/654) | 6.79 | 0.087 | 0.69 (477/691) |
| 0.9 | 0.674 (441/654) | 3.97 | 0.0614 | 0.762 (441/579) |
| 0.95 | 0.59 (386/654) | 1.52 | 0.0384 | 0.846 (386/456) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.787 (single models: 0.721).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.33 (72/218) | 356 | 1.88 | 0.0254 (72/2839) |
| 0.05 | 0.885 (193/218) | 63.7 | 0.56 | 0.256 (193/754) |
| 0.1 | 0.917 (200/218) | 33.8 | 0.34 | 0.386 (200/518) |
| 0.2 | 0.894 (195/218) | 21.2 | 0.243 | 0.481 (195/405) |
| 0.3 | 0.872 (190/218) | 14.3 | 0.207 | 0.543 (190/350) |
| 0.4 | 0.844 (184/218) | 8.88 | 0.133 | 0.65 (184/283) |
| 0.5 | 0.817 (178/218) | 6.06 | 0.0946 | 0.718 (178/248) |
| 0.6 | 0.803 (175/218) | 4.11 | 0.0614 | 0.788 (175/222) |
| 0.7 | 0.711 (155/218) | 3.03 | 0.0384 | 0.824 (155/188) |
| 0.8 | 0.624 (136/218) | 2.17 | 0.0384 | 0.834 (136/163) |
| 0.9 | 0.573 (125/218) | 1.52 | 0.023 | 0.874 (125/143) |
| 0.95 | 0.472 (103/218) | 0.433 | 0.0179 | 0.912 (103/113) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.431 (84/195) | 353 | 1.89 | 0.0369 (84/2279) |
| 0.05 | 0.836 (163/195) | 74.5 | 0.364 | 0.269 (163/605) |
| 0.1 | 0.851 (166/195) | 40.9 | 0.201 | 0.404 (166/411) |
| 0.2 | 0.821 (160/195) | 29.2 | 0.122 | 0.485 (160/330) |
| 0.3 | 0.831 (162/195) | 24.2 | 0.0952 | 0.538 (162/301) |
| 0.4 | 0.821 (160/195) | 21.4 | 0.0782 | 0.571 (160/280) |
| 0.5 | 0.805 (157/195) | 19 | 0.0714 | 0.597 (157/263) |
| 0.6 | 0.795 (155/195) | 16.9 | 0.0646 | 0.622 (155/249) |
| 0.7 | 0.774 (151/195) | 14.3 | 0.0578 | 0.648 (151/233) |
| 0.8 | 0.749 (146/195) | 13.5 | 0.051 | 0.655 (146/223) |
| 0.9 | 0.718 (140/195) | 9.11 | 0.034 | 0.737 (140/190) |
| 0.95 | 0.615 (120/195) | 3.91 | 0.0136 | 0.857 (120/140) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.4 (26/65) | 355 | 1.9 | 0.0341 (26/762) |
| 0.05 | 0.877 (57/65) | 78.9 | 0.408 | 0.264 (57/216) |
| 0.1 | 0.877 (57/65) | 49.2 | 0.255 | 0.356 (57/160) |
| 0.2 | 0.908 (59/65) | 34.4 | 0.163 | 0.461 (59/128) |
| 0.3 | 0.908 (59/65) | 25.8 | 0.133 | 0.527 (59/112) |
| 0.4 | 0.846 (55/65) | 17.2 | 0.051 | 0.647 (55/85) |
| 0.5 | 0.846 (55/65) | 12.5 | 0.051 | 0.705 (55/78) |
| 0.6 | 0.831 (54/65) | 8.59 | 0.0306 | 0.771 (54/70) |
| 0.7 | 0.723 (47/65) | 7.03 | 0.0102 | 0.797 (47/59) |
| 0.8 | 0.646 (42/65) | 4.69 | 0.0102 | 0.84 (42/50) |
| 0.9 | 0.615 (40/65) | 3.12 | 0.0102 | 0.87 (40/46) |
| 0.95 | 0.508 (33/65) | 0.781 | 0.0102 | 0.943 (33/35) |

### kitchen_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.494 (77/156) | 352 | 2 | 0.0342 (77/2254) |
| 0.05 | 0.923 (144/156) | 78.4 | 0.595 | 0.229 (144/630) |
| 0.1 | 0.833 (130/156) | 35.7 | 0.355 | 0.342 (130/380) |
| 0.2 | 0.756 (118/156) | 22.4 | 0.24 | 0.417 (118/283) |
| 0.3 | 0.705 (110/156) | 16.2 | 0.208 | 0.455 (110/242) |
| 0.4 | 0.692 (108/156) | 11.5 | 0.168 | 0.522 (108/207) |
| 0.5 | 0.679 (106/156) | 10.4 | 0.147 | 0.549 (106/193) |
| 0.6 | 0.628 (98/156) | 9.12 | 0.125 | 0.57 (98/172) |
| 0.7 | 0.603 (94/156) | 7.82 | 0.115 | 0.588 (94/160) |
| 0.8 | 0.571 (89/156) | 6.52 | 0.0968 | 0.614 (89/145) |
| 0.9 | 0.481 (75/156) | 3.39 | 0.0753 | 0.67 (75/112) |
| 0.95 | 0.378 (59/156) | 0.782 | 0.0394 | 0.787 (59/75) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.481 (25/52) | 354 | 2 | 0.0331 (25/755) |
| 0.05 | 0.962 (50/52) | 85.2 | 0.72 | 0.216 (50/232) |
| 0.1 | 0.942 (49/52) | 43 | 0.409 | 0.336 (49/146) |
| 0.2 | 0.846 (44/52) | 21.1 | 0.312 | 0.427 (44/103) |
| 0.3 | 0.75 (39/52) | 14.1 | 0.28 | 0.453 (39/86) |
| 0.4 | 0.731 (38/52) | 10.2 | 0.172 | 0.551 (38/69) |
| 0.5 | 0.654 (34/52) | 6.25 | 0.0968 | 0.642 (34/53) |
| 0.6 | 0.615 (32/52) | 4.69 | 0.0538 | 0.727 (32/44) |
| 0.7 | 0.538 (28/52) | 3.13 | 0.0323 | 0.778 (28/36) |
| 0.8 | 0.442 (23/52) | 2.35 | 0.0323 | 0.767 (23/30) |
| 0.9 | 0.404 (21/52) | 1.56 | 0.0215 | 0.808 (21/26) |
| 0.95 | 0.269 (14/52) | 0.782 | 0.0215 | 0.778 (14/18) |

### room_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.299 (43/144) | 357 | 1.66 | 0.019 (43/2263) |
| 0.05 | 0.986 (142/144) | 47.4 | 0.521 | 0.277 (142/512) |
| 0.1 | 0.944 (136/144) | 18.5 | 0.354 | 0.411 (136/331) |
| 0.2 | 0.931 (134/144) | 10.6 | 0.259 | 0.506 (134/265) |
| 0.3 | 0.91 (131/144) | 9.27 | 0.223 | 0.537 (131/244) |
| 0.4 | 0.903 (130/144) | 7.21 | 0.205 | 0.57 (130/228) |
| 0.5 | 0.889 (128/144) | 6.69 | 0.185 | 0.59 (128/217) |
| 0.6 | 0.882 (127/144) | 5.66 | 0.182 | 0.602 (127/211) |
| 0.7 | 0.861 (124/144) | 4.12 | 0.164 | 0.633 (124/196) |
| 0.8 | 0.84 (121/144) | 3.35 | 0.14 | 0.669 (121/181) |
| 0.9 | 0.778 (112/144) | 1.54 | 0.104 | 0.732 (112/153) |
| 0.95 | 0.681 (98/144) | 0.772 | 0.0804 | 0.766 (98/128) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.292 (14/48) | 358 | 1.66 | 0.0185 (14/756) |
| 0.05 | 1 (48/48) | 47.1 | 0.562 | 0.271 (48/177) |
| 0.1 | 1 (48/48) | 19.3 | 0.429 | 0.39 (48/123) |
| 0.2 | 0.979 (47/48) | 13.9 | 0.304 | 0.47 (47/100) |
| 0.3 | 0.979 (47/48) | 9.27 | 0.268 | 0.522 (47/90) |
| 0.4 | 0.958 (46/48) | 3.86 | 0.214 | 0.613 (46/75) |
| 0.5 | 0.917 (44/48) | 2.32 | 0.161 | 0.677 (44/65) |
| 0.6 | 0.917 (44/48) | 1.54 | 0.134 | 0.721 (44/61) |
| 0.7 | 0.812 (39/48) | 0.772 | 0.0893 | 0.78 (39/50) |
| 0.8 | 0.708 (34/48) | 0.772 | 0.0893 | 0.756 (34/45) |
| 0.9 | 0.667 (32/48) | 0.772 | 0.0536 | 0.821 (32/39) |
| 0.95 | 0.521 (25/48) | 0 | 0.0357 | 0.862 (25/29) |

### room_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.182 (29/159) | 354 | 2 | 0.0171 (29/1694) |
| 0.05 | 0.73 (116/159) | 31.9 | 0.5 | 0.305 (116/380) |
| 0.1 | 0.824 (131/159) | 11.3 | 0.227 | 0.557 (131/235) |
| 0.2 | 0.862 (137/159) | 6.11 | 0.125 | 0.717 (137/191) |
| 0.3 | 0.849 (135/159) | 5.67 | 0.106 | 0.742 (135/182) |
| 0.4 | 0.836 (133/159) | 5.24 | 0.0833 | 0.769 (133/173) |
| 0.5 | 0.824 (131/159) | 4.36 | 0.072 | 0.794 (131/165) |
| 0.6 | 0.811 (129/159) | 2.62 | 0.0568 | 0.827 (129/156) |
| 0.7 | 0.786 (125/159) | 1.75 | 0.053 | 0.839 (125/149) |
| 0.8 | 0.761 (121/159) | 1.75 | 0.0492 | 0.852 (121/142) |
| 0.9 | 0.717 (114/159) | 0.436 | 0.0227 | 0.919 (114/124) |
| 0.95 | 0.686 (109/159) | 0 | 0.0114 | 0.965 (109/113) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.132 (7/53) | 356 | 2 | 0.0124 (7/566) |
| 0.05 | 0.717 (38/53) | 30.1 | 0.557 | 0.295 (38/129) |
| 0.1 | 0.868 (46/53) | 17 | 0.25 | 0.517 (46/89) |
| 0.2 | 0.849 (45/53) | 11.8 | 0.182 | 0.608 (45/74) |
| 0.3 | 0.849 (45/53) | 3.93 | 0.136 | 0.726 (45/62) |
| 0.4 | 0.849 (45/53) | 1.31 | 0.0795 | 0.833 (45/54) |
| 0.5 | 0.849 (45/53) | 1.31 | 0.0568 | 0.865 (45/52) |
| 0.6 | 0.849 (45/53) | 0 | 0.0114 | 0.957 (45/47) |
| 0.7 | 0.774 (41/53) | 0 | 0.0114 | 0.953 (41/43) |
| 0.8 | 0.698 (37/53) | 0 | 0.0114 | 0.974 (37/38) |
| 0.9 | 0.604 (32/53) | 0 | 0 | 1 (32/32) |
| 0.95 | 0.585 (31/53) | 0 | 0 | 1 (31/31) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 19 | 3/3 | 8.0, 13.0, 26.9, 41.8 ×2, 46.1, 79.7 ×3, 92.1 ×3, 104.0, 123.9, 125.5 ×2, 135.1 ×2, 142.9 |
| `test227_20261124_183834_557085` | random | academy_3 | 14 | 3/3 | 21.2, 32.9 ×3, 134.7, 164.0, 172.1, 224.2, 270.3 ×2, 575.5 ×2, 586.4, 605.1 |
| `test787_20261202_153319_044692` | empty_adjacent_activity | kitchen_mateus | 9 | 3/3 | 9.7, 21.7, 53.9 ×3, 137.8 ×3, 169.8 |
| `test228_20261124_185154_299126` | random | academy_3 | 8 | 3/3 | 5.3, 112.1, 128.7, 391.0 ×2, 443.3 ×2, 513.9 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 8 | 3/3 | 9.2, 77.8, 93.7 ×3, 131.1, 160.9, 370.9 |
| `test277_20261125_165552_470082` | chores | academy_3 | 7 | 3/3 | 26.2, 32.5, 38.5, 65.8, 69.7, 82.9, 114.3 |
| `test224_20261122_172340_777847` | random | room_hugo | 5 | 3/3 | 30.3, 535.0, 741.0 ×3 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 5 | 3/3 | 582.9 ×2, 776.5 ×3 |
| `test122_20261121_194920_414880` | sit_abrupt | room_hugo | 4 | 3/3 | 8.0, 15.3 ×2, 18.1 |
| `test220_20261122_152816_571072` | random | room_hugo | 4 | 2/3 | 42.1, 278.7, 298.1, 421.0 |
| `test273_20261125_165030_245756` | fall_recovered | academy_3 | 4 | 3/3 | 6.8, 27.1 ×3 |
| `test110_20261121_194050_742591` | lie_down_fast | room_hugo | 3 | 3/3 | 7.8 ×3 |
| `test114_20261121_194311_446702` | lie_down_fast | room_hugo | 3 | 3/3 | 15.4 ×3 |
| `test116_20261121_194411_306419` | lie_down_fast | room_hugo | 3 | 3/3 | 7.3 ×2, 12.5 |
| `test125_20261121_195147_494134` | sit_abrupt | room_hugo | 3 | 3/3 | 6.3 ×3 |
| `test151_20261122_105651_611559` | crouch_kneel | room_hugo | 3 | 3/3 | 6.8, 8.0 ×2 |
| `test175_20261122_113159_274478` | door_slam | room_hugo | 3 | 3/3 | 6.8 ×3 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 3 | 3/3 | 9.0 ×3 |
| `test387_20261201_113542_554761` | fall_recovered | kitchen_mateus | 3 | 3/3 | 27.7 ×3 |
| `test423_20261201_141859_264270` | lie_down_fast | kitchen_mateus | 3 | 3/3 | 8.7, 10.4 ×2 |

77 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test114_20261121_194311_446702` | lie_down_fast | room_hugo | 3 | 6.1, 15.1 ×2 |
| `test116_20261121_194411_306419` | lie_down_fast | room_hugo | 2 | 12.7 ×2 |
| `test125_20261121_195147_494134` | sit_abrupt | room_hugo | 2 | 12.3 ×2 |
| `test207_20261122_124504_680940` | random | room_hugo | 2 | 144.3, 187.3 |
| `test224_20261122_172340_777847` | random | room_hugo | 2 | 56.7, 660.1 |
| `test228_20261124_185154_299126` | random | academy_3 | 2 | 129.9, 239.8 |
| `test229_20261124_190609_733316` | random | academy_3 | 2 | 54.5, 108.3 |
| `test113_20261121_194226_505006` | lie_down_fast | room_hugo | 1 | 7.0 |
| `test129_20261122_103708_215117` | sit_abrupt | room_hugo | 1 | 9.9 |
| `test208_20261122_125107_579025` | walking | room_hugo | 1 | 55.3 |
| `test405_20261201_133601_171580` | random | kitchen_mateus | 1 | 265.3 |
| `test424_20261201_141928_557114` | lie_down_fast | kitchen_mateus | 1 | 19.7 |
| `test432_20261201_142622_937937` | lie_down_fast | kitchen_mateus | 1 | 7.3 |
| `test580_20261201_191841_067420` | walking | room_rodrigo | 1 | 194.0 |
| `test765_20261202_151824_614691` | door_pass | kitchen_mateus | 1 | 15.4 |
| `test771_20261202_152058_715591` | door_pass | kitchen_mateus | 1 | 14.2 |

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.614 (27/44) | 3.24 | {'bend_pickup': 2, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'lying': 0, 'pet': 1, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.664 | n/a |
| fold 1/5 | 1 | 0.8 | 0.705 (31/44) | 3.24 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.65 | n/a |
| fold 1/5 | 2 | 0.8 | 0.659 (29/44) | 2.16 | {'bend_pickup': 1, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.771 | n/a |
| fold 2/5 | 0 | 0.8 | 0.795 (35/44) | 5.4 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 1, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.811 | n/a |
| fold 2/5 | 1 | 0.8 | 0.818 (36/44) | 3.24 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.741 | n/a |
| fold 2/5 | 2 | 0.8 | 0.841 (37/44) | 4.32 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.816 | n/a |
| fold 3/5 | 0 | 0.8 | 0.744 (32/43) | 2.17 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'random': 2, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.797 | n/a |
| fold 3/5 | 1 | 0.8 | 0.674 (29/43) | 3.26 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 3, 'sit_abrupt': 4, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.735 | n/a |
| fold 3/5 | 2 | 0.8 | 0.698 (30/43) | 1.09 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.743 | n/a |
| fold 4/5 | 0 | 0.8 | 0.791 (34/43) | 13 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 2, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.635 | n/a |
| fold 4/5 | 1 | 0.8 | 0.744 (32/43) | 14.1 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 4, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.691 | n/a |
| fold 4/5 | 2 | 0.8 | 0.767 (33/43) | 16.3 | {'bend_pickup': 0, 'chores': 10, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 3, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.628 | n/a |
| fold 5/5 | 0 | 0.8 | 0.705 (31/44) | 13 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 1, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 1, 'pet': 0, 'random': 8, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 1} | 0.714 | n/a |
| fold 5/5 | 1 | 0.8 | 0.727 (32/44) | 7.58 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 6, 'lying': 0, 'pet': 0, 'random': 7, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.758 | n/a |
| fold 5/5 | 2 | 0.8 | 0.659 (29/44) | 9.74 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 8, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 1} | 0.659 | n/a |
