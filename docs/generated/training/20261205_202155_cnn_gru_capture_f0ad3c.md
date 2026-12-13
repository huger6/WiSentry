# Training run `20261205_202155_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 655 captures, 218 fall events
- Rooms: room_hugo, academy_3, kitchen_mateus, room_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.55 ms; train throughput: 2.01e+04 windows/s
- Augmentation: time stretch 0.2; gain sigma / noise 0.7 / 0.2

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.768 (502/654) | 4.75 over 4.7 h (14.1 h summed over seeds) | 0.774 ± 0.0627 | 1.25 |

Seed spread: models of the same fold differ by 0.0294 in fall recall, 1.28 false alarms per hour and 0.0319 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.393 (257/654) | 351 | 1.87 | 0.0301 (257/8536) |
| 0.05 | 0.914 (598/654) | 110 | 0.819 | 0.18 (598/3314) |
| 0.1 | 0.928 (607/654) | 59.2 | 0.556 | 0.275 (607/2204) |
| 0.2 | 0.92 (602/654) | 30.8 | 0.364 | 0.395 (602/1525) |
| 0.3 | 0.907 (593/654) | 20.8 | 0.298 | 0.462 (593/1284) |
| 0.4 | 0.887 (580/654) | 15.9 | 0.251 | 0.51 (580/1137) |
| 0.5 | 0.858 (561/654) | 12.6 | 0.212 | 0.549 (561/1022) |
| 0.6 | 0.829 (542/654) | 10.8 | 0.175 | 0.582 (542/931) |
| 0.7 | 0.804 (526/654) | 7.37 | 0.142 | 0.641 (526/821) |
| 0.8 | 0.768 (502/654) | 4.75 | 0.107 | 0.707 (502/710) |
| 0.9 | 0.665 (435/654) | 1.91 | 0.0571 | 0.812 (435/536) |
| 0.95 | 0.52 (340/654) | 0.213 | 0.0264 | 0.897 (340/379) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.826 (single models: 0.774).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.367 (80/218) | 355 | 1.88 | 0.0279 (80/2864) |
| 0.05 | 0.913 (199/218) | 118 | 0.834 | 0.173 (199/1148) |
| 0.1 | 0.945 (206/218) | 62.1 | 0.598 | 0.267 (206/772) |
| 0.2 | 0.95 (207/218) | 34.2 | 0.409 | 0.373 (207/555) |
| 0.3 | 0.922 (201/218) | 18.9 | 0.297 | 0.474 (201/424) |
| 0.4 | 0.922 (201/218) | 11.5 | 0.233 | 0.565 (201/356) |
| 0.5 | 0.853 (186/218) | 7.23 | 0.182 | 0.624 (186/298) |
| 0.6 | 0.821 (179/218) | 4.47 | 0.136 | 0.696 (179/257) |
| 0.7 | 0.789 (172/218) | 2.98 | 0.0691 | 0.796 (172/216) |
| 0.8 | 0.706 (154/218) | 1.7 | 0.0563 | 0.832 (154/185) |
| 0.9 | 0.61 (133/218) | 0.213 | 0.0307 | 0.905 (133/147) |
| 0.95 | 0.463 (101/218) | 0 | 0.0128 | 0.953 (101/106) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.421 (82/195) | 352 | 1.89 | 0.0361 (82/2273) |
| 0.05 | 0.856 (167/195) | 132 | 0.724 | 0.173 (167/965) |
| 0.1 | 0.877 (171/195) | 76.8 | 0.425 | 0.268 (171/638) |
| 0.2 | 0.908 (177/195) | 44.3 | 0.272 | 0.387 (177/457) |
| 0.3 | 0.908 (177/195) | 31.8 | 0.224 | 0.454 (177/390) |
| 0.4 | 0.892 (174/195) | 25.5 | 0.18 | 0.507 (174/343) |
| 0.5 | 0.882 (172/195) | 20.6 | 0.146 | 0.555 (172/310) |
| 0.6 | 0.841 (164/195) | 18.7 | 0.122 | 0.573 (164/286) |
| 0.7 | 0.826 (161/195) | 13.8 | 0.105 | 0.626 (161/257) |
| 0.8 | 0.785 (153/195) | 10.7 | 0.0714 | 0.692 (153/221) |
| 0.9 | 0.703 (137/195) | 4.43 | 0.0374 | 0.811 (137/169) |
| 0.95 | 0.59 (115/195) | 0 | 0.0136 | 0.95 (115/121) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.415 (27/65) | 355 | 1.9 | 0.0354 (27/763) |
| 0.05 | 0.846 (55/65) | 142 | 0.694 | 0.166 (55/332) |
| 0.1 | 0.908 (59/65) | 77.3 | 0.439 | 0.272 (59/217) |
| 0.2 | 0.954 (62/65) | 46.9 | 0.327 | 0.373 (62/166) |
| 0.3 | 0.923 (60/65) | 35.9 | 0.224 | 0.441 (60/136) |
| 0.4 | 0.938 (61/65) | 21.9 | 0.163 | 0.56 (61/109) |
| 0.5 | 0.862 (56/65) | 15.6 | 0.0918 | 0.636 (56/88) |
| 0.6 | 0.831 (54/65) | 7.81 | 0.0816 | 0.74 (54/73) |
| 0.7 | 0.8 (52/65) | 6.25 | 0.0306 | 0.812 (52/64) |
| 0.8 | 0.754 (49/65) | 4.69 | 0.0306 | 0.831 (49/59) |
| 0.9 | 0.677 (44/65) | 0.781 | 0.0204 | 0.917 (44/48) |
| 0.95 | 0.538 (35/65) | 0 | 0 | 1 (35/35) |

### kitchen_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.558 (87/156) | 345 | 2 | 0.039 (87/2230) |
| 0.05 | 0.968 (151/156) | 131 | 0.943 | 0.158 (151/953) |
| 0.1 | 0.936 (146/156) | 68.5 | 0.692 | 0.233 (146/626) |
| 0.2 | 0.897 (140/156) | 32.8 | 0.516 | 0.329 (140/425) |
| 0.3 | 0.859 (134/156) | 21.4 | 0.427 | 0.384 (134/349) |
| 0.4 | 0.827 (129/156) | 16.7 | 0.344 | 0.427 (129/302) |
| 0.5 | 0.756 (118/156) | 12.5 | 0.29 | 0.459 (118/257) |
| 0.6 | 0.705 (110/156) | 10.7 | 0.24 | 0.485 (110/227) |
| 0.7 | 0.66 (103/156) | 6.52 | 0.186 | 0.551 (103/187) |
| 0.8 | 0.628 (98/156) | 3.65 | 0.133 | 0.636 (98/154) |
| 0.9 | 0.487 (76/156) | 1.3 | 0.0681 | 0.752 (76/101) |
| 0.95 | 0.314 (49/156) | 0.521 | 0.0215 | 0.845 (49/58) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.5 (26/52) | 350 | 2 | 0.0347 (26/750) |
| 0.05 | 0.962 (50/52) | 138 | 0.935 | 0.152 (50/328) |
| 0.1 | 0.981 (51/52) | 72.7 | 0.785 | 0.228 (51/224) |
| 0.2 | 0.923 (48/52) | 39.9 | 0.559 | 0.304 (48/158) |
| 0.3 | 0.865 (45/52) | 18 | 0.398 | 0.405 (45/111) |
| 0.4 | 0.846 (44/52) | 10.2 | 0.333 | 0.473 (44/93) |
| 0.5 | 0.731 (38/52) | 5.47 | 0.258 | 0.528 (38/72) |
| 0.6 | 0.692 (36/52) | 4.69 | 0.204 | 0.571 (36/63) |
| 0.7 | 0.654 (34/52) | 2.35 | 0.0968 | 0.723 (34/47) |
| 0.8 | 0.538 (28/52) | 0.782 | 0.0753 | 0.778 (28/36) |
| 0.9 | 0.385 (20/52) | 0 | 0.043 | 0.833 (20/24) |
| 0.95 | 0.212 (11/52) | 0 | 0.0108 | 0.917 (11/12) |

### room_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.326 (47/144) | 356 | 1.66 | 0.02 (47/2347) |
| 0.05 | 1 (144/144) | 91.9 | 0.807 | 0.176 (144/819) |
| 0.1 | 1 (144/144) | 40.6 | 0.577 | 0.279 (144/516) |
| 0.2 | 0.958 (138/144) | 19.1 | 0.375 | 0.399 (138/346) |
| 0.3 | 0.931 (134/144) | 11.9 | 0.324 | 0.457 (134/293) |
| 0.4 | 0.91 (131/144) | 7.98 | 0.301 | 0.494 (131/265) |
| 0.5 | 0.889 (128/144) | 6.77 | 0.265 | 0.522 (128/245) |
| 0.6 | 0.889 (128/144) | 5.56 | 0.208 | 0.579 (128/221) |
| 0.7 | 0.854 (123/144) | 3.63 | 0.182 | 0.618 (123/199) |
| 0.8 | 0.84 (121/144) | 2.18 | 0.143 | 0.68 (121/178) |
| 0.9 | 0.701 (101/144) | 1.21 | 0.0833 | 0.754 (101/134) |
| 0.95 | 0.444 (64/144) | 0.242 | 0.0536 | 0.771 (64/83) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.312 (15/48) | 358 | 1.66 | 0.0191 (15/785) |
| 0.05 | 1 (48/48) | 92.9 | 0.839 | 0.174 (48/276) |
| 0.1 | 1 (48/48) | 42.8 | 0.589 | 0.271 (48/177) |
| 0.2 | 1 (48/48) | 18.9 | 0.42 | 0.393 (48/122) |
| 0.3 | 0.979 (47/48) | 7.98 | 0.348 | 0.485 (47/97) |
| 0.4 | 0.938 (45/48) | 5.08 | 0.277 | 0.542 (45/83) |
| 0.5 | 0.917 (44/48) | 4.35 | 0.241 | 0.571 (44/77) |
| 0.6 | 0.875 (42/48) | 3.63 | 0.17 | 0.636 (42/66) |
| 0.7 | 0.833 (40/48) | 2.18 | 0.125 | 0.702 (40/57) |
| 0.8 | 0.75 (36/48) | 0.726 | 0.0982 | 0.75 (36/48) |
| 0.9 | 0.646 (31/48) | 0 | 0.0536 | 0.838 (31/37) |
| 0.95 | 0.396 (19/48) | 0 | 0.0357 | 0.826 (19/23) |

### room_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.258 (41/159) | 353 | 2 | 0.0243 (41/1686) |
| 0.05 | 0.855 (136/159) | 72.9 | 0.811 | 0.236 (136/577) |
| 0.1 | 0.918 (146/159) | 47.6 | 0.53 | 0.344 (146/424) |
| 0.2 | 0.925 (147/159) | 26.2 | 0.292 | 0.495 (147/297) |
| 0.3 | 0.931 (148/159) | 17.9 | 0.208 | 0.587 (148/252) |
| 0.4 | 0.918 (146/159) | 12.7 | 0.167 | 0.643 (146/227) |
| 0.5 | 0.899 (143/159) | 9.6 | 0.136 | 0.681 (143/210) |
| 0.6 | 0.881 (140/159) | 7.42 | 0.121 | 0.711 (140/197) |
| 0.7 | 0.874 (139/159) | 4.8 | 0.0871 | 0.781 (139/178) |
| 0.8 | 0.818 (130/159) | 1.31 | 0.072 | 0.828 (130/157) |
| 0.9 | 0.761 (121/159) | 0 | 0.0341 | 0.917 (121/132) |
| 0.95 | 0.704 (112/159) | 0 | 0.0114 | 0.957 (112/117) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.226 (12/53) | 356 | 2 | 0.0212 (12/566) |
| 0.05 | 0.868 (46/53) | 89 | 0.875 | 0.217 (46/212) |
| 0.1 | 0.906 (48/53) | 53.7 | 0.591 | 0.312 (48/154) |
| 0.2 | 0.925 (49/53) | 31.4 | 0.33 | 0.45 (49/109) |
| 0.3 | 0.925 (49/53) | 11.8 | 0.205 | 0.613 (49/80) |
| 0.4 | 0.962 (51/53) | 7.86 | 0.148 | 0.718 (51/71) |
| 0.5 | 0.906 (48/53) | 1.31 | 0.125 | 0.787 (48/61) |
| 0.6 | 0.887 (47/53) | 0 | 0.0795 | 0.855 (47/55) |
| 0.7 | 0.868 (46/53) | 0 | 0.0114 | 0.958 (46/48) |
| 0.8 | 0.774 (41/53) | 0 | 0.0114 | 0.976 (41/42) |
| 0.9 | 0.717 (38/53) | 0 | 0 | 1 (38/38) |
| 0.95 | 0.679 (36/53) | 0 | 0 | 1 (36/36) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 18 | 3/3 | 26.2 ×3, 41.8, 62.0, 67.3, 80.3 ×3, 92.2, 95.8, 119.1 ×2, 134.5 ×3, 150.7 ×2 |
| `test227_20261124_183834_557085` | random | academy_3 | 10 | 3/3 | 38.5, 50.2, 164.0, 231.4, 311.1, 463.5, 514.8 ×3, 551.6 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 7 | 3/3 | 251.1, 266.2, 310.6, 456.8, 583.0 ×2, 776.5 |
| `test224_20261122_172340_777847` | random | room_hugo | 6 | 3/3 | 56.7, 535.4 ×2, 740.9 ×3 |
| `test277_20261125_165552_470082` | chores | academy_3 | 4 | 2/3 | 9.7, 33.2, 40.9, 69.7 |
| `test423_20261201_141859_264270` | lie_down_fast | kitchen_mateus | 4 | 3/3 | 10.0 ×2, 17.6, 20.0 |
| `test110_20261121_194050_742591` | lie_down_fast | room_hugo | 3 | 3/3 | 8.3 ×3 |
| `test111_20261121_194125_145389` | lie_down_fast | room_hugo | 3 | 3/3 | 5.7 ×3 |
| `test115_20261121_194342_030383` | lie_down_fast | room_hugo | 3 | 3/3 | 9.3 ×3 |
| `test116_20261121_194411_306419` | lie_down_fast | room_hugo | 3 | 3/3 | 7.2 ×3 |
| `test122_20261121_194920_414880` | sit_abrupt | room_hugo | 3 | 3/3 | 15.4 ×3 |
| `test125_20261121_195147_494134` | sit_abrupt | room_hugo | 3 | 3/3 | 7.0, 12.2 ×2 |
| `test129_20261122_103708_215117` | sit_abrupt | room_hugo | 3 | 3/3 | 8.1 ×3 |
| `test220_20261122_152816_571072` | random | room_hugo | 3 | 3/3 | 39.9, 289.3, 292.9 |
| `test228_20261124_185154_299126` | random | academy_3 | 3 | 3/3 | 129.1 ×2, 506.5 |
| `test273_20261125_165030_245756` | fall_recovered | academy_3 | 3 | 3/3 | 27.1 ×3 |
| `test292_20261125_175350_836907` | lie_down_fast | academy_3 | 3 | 3/3 | 9.7 ×3 |
| `test307_20261125_180727_442525` | sit_abrupt | academy_3 | 3 | 3/3 | 8.2 ×3 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 3 | 3/3 | 38.9, 94.4, 579.4 |
| `test430_20261201_142426_834974` | lie_down_fast | kitchen_mateus | 3 | 3/3 | 8.4 ×3 |

81 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test227_20261124_183834_557085` | random | academy_3 | 6 | 38.7 ×2, 50.9, 81.2, 171.4, 213.1 ×2, 231.4, 514.6, 521.6, 631.0 |
| `test220_20261122_152816_571072` | random | room_hugo | 7 | 39.9, 56.5, 288.8 ×4, 293.1, 297.7, 304.1 |
| `test113_20261121_194226_505006` | lie_down_fast | room_hugo | 4 | 7.1 ×3, 14.0 ×4 |
| `test228_20261124_185154_299126` | random | academy_3 | 6 | 48.5, 128.9 ×3, 380.0 ×2, 581.3 |
| `test218_20261122_151816_869563` | walking | room_hugo | 5 | 70.9 ×3, 73.3 ×2, 79.5 |
| `test223_20261122_171113_786310` | chores | room_hugo | 3 | 16.4, 37.7, 189.7, 238.9, 292.5 ×2 |
| `test277_20261125_165552_470082` | chores | academy_3 | 4 | 9.7, 32.5 ×2, 38.5, 61.3, 113.1 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 5 | 48.5, 77.6, 237.7, 410.9, 529.0, 579.4 |
| `test423_20261201_141859_264270` | lie_down_fast | kitchen_mateus | 5 | 11.6 ×4, 15.4, 19.7 |
| `test114_20261121_194311_446702` | lie_down_fast | room_hugo | 5 | 14.8 ×5 |
| `test125_20261121_195147_494134` | sit_abrupt | room_hugo | 5 | 12.1 ×5 |
| `test230_20261124_190919_746289` | walking | academy_3 | 4 | 122.1 ×3, 158.7, 161.1 |
| `test771_20261202_152058_715591` | door_pass | kitchen_mateus | 5 | 7.7 ×3, 14.2 ×2 |
| `test182_20261122_113712_515637` | door_pass | room_hugo | 4 | 5.1 ×3, 14.7 |
| `test207_20261122_124504_680940` | random | room_hugo | 4 | 167.8, 206.3 ×3 |
| `test224_20261122_172340_777847` | random | room_hugo | 4 | 31.0, 296.0, 582.1, 741.2 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 4 | 10.1, 11.5 ×3 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 4 | 142.6 ×2, 228.3, 590.0 |
| `test754_20261202_191938_465005` | door_pass | academy_3 | 4 | 14.1 ×4 |
| `test769_20261202_152005_889974` | door_pass | kitchen_mateus | 4 | 8.3 ×3, 15.4 |

65 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.705 (31/44) | 3.21 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'lying': 0, 'pet': 0, 'random': 3, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.707 | n/a |
| fold 1/5 | 1 | 0.8 | 0.727 (32/44) | 5.34 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 5, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 3} | 0.722 | n/a |
| fold 1/5 | 2 | 0.8 | 0.659 (29/44) | 2.14 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 3, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 1} | 0.652 | n/a |
| fold 2/5 | 0 | 0.8 | 0.773 (34/44) | 2.13 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.802 | n/a |
| fold 2/5 | 1 | 0.8 | 0.75 (33/44) | 1.07 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.839 | n/a |
| fold 2/5 | 2 | 0.8 | 0.75 (33/44) | 2.13 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.824 | n/a |
| fold 3/5 | 0 | 0.8 | 0.698 (30/43) | 5.31 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'walking': 0} | 0.766 | n/a |
| fold 3/5 | 1 | 0.8 | 0.814 (35/43) | 3.19 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 3, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 2, 'lie_down_fast': 1, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.815 | n/a |
| fold 3/5 | 2 | 0.8 | 0.651 (28/43) | 1.06 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.683 | n/a |
| fold 4/5 | 0 | 0.8 | 0.86 (37/43) | 5.3 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 1, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.825 | n/a |
| fold 4/5 | 1 | 0.8 | 0.884 (38/43) | 3.18 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 1, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.835 | n/a |
| fold 4/5 | 2 | 0.8 | 0.884 (38/43) | 2.12 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.841 | n/a |
| fold 5/5 | 0 | 0.8 | 0.75 (33/44) | 12.7 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.695 | n/a |
| fold 5/5 | 1 | 0.8 | 0.818 (36/44) | 12.7 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 2, 'lie_down_fast': 4, 'lying': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 1, 'standing': 1, 'stumble_recovered': 0, 'vigorous': 0} | 0.785 | n/a |
| fold 5/5 | 2 | 0.8 | 0.795 (35/44) | 9.55 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 2, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.822 | n/a |
