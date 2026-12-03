# Training run `20261203_194011_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 656 captures, 219 fall events
- Rooms: sala_hugo, academy_3, cozinha_mateus, sala_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 4.96 ms; train throughput: 2.13e+04 windows/s

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.659 (433/657) | 7.22 over 4.62 h (13.9 h summed over seeds) | 0.613 ± 0.0696 | 1.38 |

Seed spread: models of the same fold differ by 0.0438 in fall recall, 1.94 false alarms per hour and 0.0442 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.444 (292/657) | 350 | 1.87 | 0.0346 (292/8429) |
| 0.05 | 0.814 (535/657) | 94.4 | 0.612 | 0.191 (535/2795) |
| 0.1 | 0.823 (541/657) | 61.8 | 0.418 | 0.267 (541/2024) |
| 0.2 | 0.807 (530/657) | 38 | 0.302 | 0.351 (530/1510) |
| 0.3 | 0.784 (515/657) | 27.4 | 0.241 | 0.409 (515/1259) |
| 0.4 | 0.767 (504/657) | 21.6 | 0.203 | 0.457 (504/1102) |
| 0.5 | 0.752 (494/657) | 17.3 | 0.17 | 0.501 (494/987) |
| 0.6 | 0.721 (474/657) | 13.5 | 0.152 | 0.536 (474/885) |
| 0.7 | 0.691 (454/657) | 9.67 | 0.13 | 0.582 (454/780) |
| 0.8 | 0.659 (433/657) | 7.22 | 0.107 | 0.63 (433/687) |
| 0.9 | 0.556 (365/657) | 4.26 | 0.0742 | 0.698 (365/523) |
| 0.95 | 0.438 (288/657) | 1.88 | 0.0409 | 0.778 (288/370) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.687 (single models: 0.613).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.447 (98/219) | 352 | 1.88 | 0.0347 (98/2826) |
| 0.05 | 0.799 (175/219) | 109 | 0.68 | 0.168 (175/1040) |
| 0.1 | 0.849 (186/219) | 69.3 | 0.512 | 0.244 (186/763) |
| 0.2 | 0.849 (186/219) | 42.4 | 0.353 | 0.333 (186/559) |
| 0.3 | 0.854 (187/219) | 26 | 0.253 | 0.434 (187/431) |
| 0.4 | 0.813 (178/219) | 14.3 | 0.192 | 0.524 (178/340) |
| 0.5 | 0.781 (171/219) | 8.23 | 0.136 | 0.62 (171/276) |
| 0.6 | 0.726 (159/219) | 6.28 | 0.0997 | 0.674 (159/236) |
| 0.7 | 0.648 (142/219) | 3.68 | 0.0716 | 0.736 (142/193) |
| 0.8 | 0.511 (112/219) | 1.95 | 0.046 | 0.789 (112/142) |
| 0.9 | 0.429 (94/219) | 0.65 | 0.0332 | 0.855 (94/110) |
| 0.95 | 0.347 (76/219) | 0.433 | 0.0128 | 0.916 (76/83) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.446 (87/195) | 350 | 1.89 | 0.0384 (87/2264) |
| 0.05 | 0.826 (161/195) | 110 | 0.503 | 0.204 (161/790) |
| 0.1 | 0.826 (161/195) | 69.8 | 0.347 | 0.281 (161/572) |
| 0.2 | 0.795 (155/195) | 44.3 | 0.245 | 0.359 (155/432) |
| 0.3 | 0.8 (156/195) | 32.5 | 0.17 | 0.433 (156/360) |
| 0.4 | 0.779 (152/195) | 26 | 0.143 | 0.483 (152/315) |
| 0.5 | 0.779 (152/195) | 21.4 | 0.116 | 0.528 (152/288) |
| 0.6 | 0.744 (145/195) | 16.9 | 0.109 | 0.558 (145/260) |
| 0.7 | 0.738 (144/195) | 13.5 | 0.0816 | 0.618 (144/233) |
| 0.8 | 0.708 (138/195) | 9.63 | 0.0714 | 0.67 (138/206) |
| 0.9 | 0.651 (127/195) | 6.77 | 0.0442 | 0.734 (127/173) |
| 0.95 | 0.569 (111/195) | 3.39 | 0.0238 | 0.822 (111/135) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.431 (28/65) | 353 | 1.9 | 0.0368 (28/760) |
| 0.05 | 0.785 (51/65) | 127 | 0.592 | 0.172 (51/297) |
| 0.1 | 0.831 (54/65) | 78.9 | 0.459 | 0.249 (54/217) |
| 0.2 | 0.785 (51/65) | 49.2 | 0.276 | 0.327 (51/156) |
| 0.3 | 0.846 (55/65) | 28.1 | 0.184 | 0.466 (55/118) |
| 0.4 | 0.846 (55/65) | 15.6 | 0.133 | 0.579 (55/95) |
| 0.5 | 0.846 (55/65) | 10.2 | 0.0918 | 0.679 (55/81) |
| 0.6 | 0.8 (52/65) | 8.59 | 0.051 | 0.722 (52/72) |
| 0.7 | 0.708 (46/65) | 7.81 | 0.0306 | 0.742 (46/62) |
| 0.8 | 0.631 (41/65) | 4.69 | 0.0102 | 0.82 (41/50) |
| 0.9 | 0.554 (36/65) | 1.56 | 0.0102 | 0.923 (36/39) |
| 0.95 | 0.508 (33/65) | 1.56 | 0 | 0.943 (33/35) |

### cozinha_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.609 (95/156) | 343 | 2 | 0.0427 (95/2224) |
| 0.05 | 0.91 (142/156) | 109 | 0.717 | 0.179 (142/795) |
| 0.1 | 0.853 (133/156) | 71.1 | 0.477 | 0.237 (133/561) |
| 0.2 | 0.782 (122/156) | 44.6 | 0.351 | 0.299 (122/408) |
| 0.3 | 0.724 (113/156) | 30.5 | 0.276 | 0.352 (113/321) |
| 0.4 | 0.705 (110/156) | 21.9 | 0.244 | 0.404 (110/272) |
| 0.5 | 0.679 (106/156) | 17.5 | 0.204 | 0.445 (106/238) |
| 0.6 | 0.635 (99/156) | 12.2 | 0.179 | 0.485 (99/204) |
| 0.7 | 0.571 (89/156) | 6.52 | 0.151 | 0.546 (89/163) |
| 0.8 | 0.551 (86/156) | 4.95 | 0.118 | 0.601 (86/143) |
| 0.9 | 0.404 (63/156) | 3.13 | 0.0753 | 0.649 (63/97) |
| 0.95 | 0.25 (39/156) | 1.56 | 0.0358 | 0.709 (39/55) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.577 (30/52) | 345 | 2 | 0.0404 (30/743) |
| 0.05 | 0.962 (50/52) | 127 | 0.806 | 0.166 (50/302) |
| 0.1 | 0.942 (49/52) | 80.5 | 0.559 | 0.229 (49/214) |
| 0.2 | 0.904 (47/52) | 48.5 | 0.419 | 0.305 (47/154) |
| 0.3 | 0.865 (45/52) | 29.7 | 0.312 | 0.388 (45/116) |
| 0.4 | 0.75 (39/52) | 12.5 | 0.247 | 0.481 (39/81) |
| 0.5 | 0.712 (37/52) | 3.91 | 0.151 | 0.627 (37/59) |
| 0.6 | 0.615 (32/52) | 3.91 | 0.118 | 0.653 (32/49) |
| 0.7 | 0.5 (26/52) | 0.782 | 0.0645 | 0.765 (26/34) |
| 0.8 | 0.231 (12/52) | 0.782 | 0.043 | 0.706 (12/17) |
| 0.9 | 0.192 (10/52) | 0.782 | 0.0215 | 0.769 (10/13) |
| 0.95 | 0.135 (7/52) | 0 | 0.0108 | 0.875 (7/8) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.483 (71/147) | 356 | 1.66 | 0.0313 (71/2270) |
| 0.05 | 0.769 (113/147) | 88.7 | 0.705 | 0.148 (113/761) |
| 0.1 | 0.782 (115/147) | 59.9 | 0.536 | 0.203 (115/567) |
| 0.2 | 0.789 (116/147) | 37.3 | 0.408 | 0.274 (116/423) |
| 0.3 | 0.755 (111/147) | 27.5 | 0.354 | 0.308 (111/360) |
| 0.4 | 0.728 (107/147) | 24.7 | 0.307 | 0.331 (107/323) |
| 0.5 | 0.707 (104/147) | 19.3 | 0.268 | 0.366 (104/284) |
| 0.6 | 0.68 (100/147) | 15.7 | 0.241 | 0.394 (100/254) |
| 0.7 | 0.626 (92/147) | 11.8 | 0.22 | 0.413 (92/223) |
| 0.8 | 0.558 (82/147) | 8.74 | 0.185 | 0.441 (82/186) |
| 0.9 | 0.374 (55/147) | 3.6 | 0.143 | 0.466 (55/118) |
| 0.95 | 0.19 (28/147) | 1.29 | 0.0833 | 0.452 (28/62) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.49 (24/49) | 358 | 1.66 | 0.0316 (24/759) |
| 0.05 | 0.796 (39/49) | 94.9 | 0.768 | 0.144 (39/271) |
| 0.1 | 0.837 (41/49) | 65.6 | 0.607 | 0.196 (41/209) |
| 0.2 | 0.857 (42/49) | 41.7 | 0.473 | 0.263 (42/160) |
| 0.3 | 0.816 (40/49) | 29.3 | 0.393 | 0.31 (40/129) |
| 0.4 | 0.755 (37/49) | 19.3 | 0.304 | 0.359 (37/103) |
| 0.5 | 0.714 (35/49) | 14.7 | 0.241 | 0.412 (35/85) |
| 0.6 | 0.633 (31/49) | 9.26 | 0.188 | 0.477 (31/65) |
| 0.7 | 0.531 (26/49) | 4.63 | 0.161 | 0.51 (26/51) |
| 0.8 | 0.429 (21/49) | 1.54 | 0.107 | 0.583 (21/36) |
| 0.9 | 0.245 (12/49) | 0 | 0.0804 | 0.571 (12/21) |
| 0.95 | 0.102 (5/49) | 0 | 0.0357 | 0.556 (5/9) |

### sala_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.245 (39/159) | 348 | 1.97 | 0.0233 (39/1671) |
| 0.05 | 0.748 (119/159) | 54.1 | 0.504 | 0.265 (119/449) |
| 0.1 | 0.83 (132/159) | 35.8 | 0.284 | 0.407 (132/324) |
| 0.2 | 0.862 (137/159) | 17.5 | 0.178 | 0.555 (137/247) |
| 0.3 | 0.849 (135/159) | 13.1 | 0.14 | 0.619 (135/218) |
| 0.4 | 0.849 (135/159) | 8.29 | 0.0947 | 0.703 (135/192) |
| 0.5 | 0.83 (132/159) | 6.98 | 0.0682 | 0.746 (132/177) |
| 0.6 | 0.818 (130/159) | 6.11 | 0.0568 | 0.778 (130/167) |
| 0.7 | 0.811 (129/159) | 4.8 | 0.0492 | 0.801 (129/161) |
| 0.8 | 0.799 (127/159) | 4.36 | 0.0341 | 0.836 (127/152) |
| 0.9 | 0.755 (120/159) | 3.06 | 0.0189 | 0.889 (120/135) |
| 0.95 | 0.692 (110/159) | 0.873 | 0.0114 | 0.932 (110/118) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.302 (16/53) | 354 | 2 | 0.0284 (16/564) |
| 0.05 | 0.66 (35/53) | 73.3 | 0.534 | 0.206 (35/170) |
| 0.1 | 0.792 (42/53) | 40.6 | 0.398 | 0.341 (42/123) |
| 0.2 | 0.868 (46/53) | 22.3 | 0.216 | 0.517 (46/89) |
| 0.3 | 0.887 (47/53) | 10.5 | 0.0909 | 0.691 (47/68) |
| 0.4 | 0.887 (47/53) | 6.55 | 0.0568 | 0.77 (47/61) |
| 0.5 | 0.83 (44/53) | 1.31 | 0.0341 | 0.863 (44/51) |
| 0.6 | 0.83 (44/53) | 1.31 | 0.0227 | 0.88 (44/50) |
| 0.7 | 0.83 (44/53) | 0 | 0.0114 | 0.957 (44/46) |
| 0.8 | 0.717 (38/53) | 0 | 0.0114 | 0.974 (38/39) |
| 0.9 | 0.679 (36/53) | 0 | 0.0114 | 0.973 (36/37) |
| 0.95 | 0.585 (31/53) | 0 | 0 | 1 (31/31) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 14 | 3/3 | 19.7, 21.7, 25.0, 45.7, 47.8, 79.9 ×2, 92.0, 95.8, 123.2 ×2, 125.6, 134.6 ×2 |
| `test220_20261122_152816_571072` | random | sala_hugo | 10 | 3/3 | 5.3, 39.7, 55.0, 154.6, 172.4, 228.8, 289.0, 291.4, 310.6, 383.8 |
| `test405_20261201_133601_171580` | random | cozinha_mateus | 9 | 3/3 | 159.2, 241.0, 271.0, 284.9, 330.3, 381.9, 418.1 ×3 |
| `test277_20261125_165552_470082` | chores | academy_3 | 8 | 3/3 | 10.6, 21.7, 32.3 ×2, 60.5, 68.8 ×2, 70.6 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 7 | 3/3 | 70.4, 78.4 ×2, 98.7, 136.6, 160.1 ×2 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 7 | 3/3 | 20.7, 50.2, 82.9, 165.8 ×2, 175.7, 270.3 |
| `test227_20261124_183834_557085` | random | academy_3 | 7 | 2/3 | 134.9, 472.9, 514.7 ×2, 524.7, 569.2 ×2 |
| `test581_20261201_192539_385554` | walking | sala_rodrigo | 7 | 3/3 | 82.9, 96.1, 137.8 ×2, 203.6, 245.3, 256.4 |
| `test228_20261124_185154_299126` | random | academy_3 | 6 | 3/3 | 5.3, 112.1, 129.2, 443.3, 447.9, 505.0 |
| `test110_20261121_194050_742591` | lie_down_fast | sala_hugo | 5 | 3/3 | 7.7 ×3, 17.9 ×2 |
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 5 | 3/3 | 6.7 ×2, 15.4, 16.7 ×2 |
| `test224_20261122_172340_777847` | random | sala_hugo | 4 | 2/3 | 56.5, 358.9, 535.5, 698.5 |
| `test403_20261201_123149_651536` | random | cozinha_mateus | 4 | 3/3 | 14.0, 365.3, 442.7 ×2 |
| `test111_20261121_194125_145389` | lie_down_fast | sala_hugo | 3 | 3/3 | 5.8 ×2, 7.3 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 3 | 3/3 | 7.0 ×3 |
| `test120_20261121_194634_861110` | lie_down_fast | sala_hugo | 3 | 3/3 | 5.8 ×3 |
| `test125_20261121_195147_494134` | sit_abrupt | sala_hugo | 3 | 3/3 | 6.4 ×3 |
| `test131_20261122_103824_511540` | sit_abrupt | sala_hugo | 3 | 2/3 | 7.0 ×2, 17.3 |
| `test139_20261122_104453_541386` | stumble_recovered | sala_hugo | 3 | 3/3 | 7.2 ×3 |
| `test146_20261122_105345_111747` | crouch_kneel | sala_hugo | 3 | 3/3 | 6.7 ×3 |

94 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test228_20261124_185154_299126` | random | academy_3 | 3 | 129.9, 427.5, 443.3, 447.9, 494.0, 575.6 |
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 3 | 15.4 ×3 |
| `test227_20261124_183834_557085` | random | academy_3 | 3 | 514.6, 521.6, 551.6 |
| `test769_20261202_152005_889974` | door_pass | cozinha_mateus | 3 | 8.4 ×3 |
| `test139_20261122_104453_541386` | stumble_recovered | sala_hugo | 2 | 8.0 ×2 |
| `test174_20261122_113128_077978` | door_slam | sala_hugo | 2 | 7.0 ×2 |
| `test220_20261122_152816_571072` | random | sala_hugo | 2 | 172.1, 357.2 |
| `test226_20261124_183126_155659` | random | academy_3 | 1 | 5.1, 196.4 |
| `test402_20261201_121354_007415` | random | cozinha_mateus | 2 | 142.9, 596.0 |
| `test580_20261201_191841_067420` | walking | sala_rodrigo | 2 | 16.9, 287.1 |
| `test736_20261202_190320_973552` | bend_pickup | academy_3 | 2 | 5.1, 6.5 |
| `test115_20261121_194342_030383` | lie_down_fast | sala_hugo | 1 | 11.6 |
| `test129_20261122_103708_215117` | sit_abrupt | sala_hugo | 1 | 9.9 |
| `test130_20261122_103749_737270` | sit_abrupt | sala_hugo | 1 | 17.6 |
| `test150_20261122_105602_965643` | crouch_kneel | sala_hugo | 1 | 10.4 |
| `test182_20261122_113712_515637` | door_pass | sala_hugo | 1 | 13.5 |
| `test188_20261122_114034_980621` | door_pass | sala_hugo | 1 | 14.9 |
| `test189_20261122_114659_570054` | jump_stomp_clap | sala_hugo | 1 | 20.0 |
| `test207_20261122_124504_680940` | random | sala_hugo | 1 | 98.9 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 1 | 105.4 |

19 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.558 (24/43) | 15.1 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 3, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'random': 9, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 5} | 0.469 | n/a |
| fold 1/5 | 1 | 0.8 | 0.698 (30/43) | 8.64 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 2, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 5} | 0.587 | n/a |
| fold 1/5 | 2 | 0.8 | 0.651 (28/43) | 9.72 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 3, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'random': 3, 'sedentary_activity': 2, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 4} | 0.546 | n/a |
| fold 2/5 | 0 | 0.8 | 0.682 (30/44) | 11.9 | {'bend_pickup': 1, 'chores': 9, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.597 | n/a |
| fold 2/5 | 1 | 0.8 | 0.636 (28/44) | 10.9 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 0, 'door_pass': 2, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 4, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.562 | n/a |
| fold 2/5 | 2 | 0.8 | 0.682 (30/44) | 13 | {'bend_pickup': 1, 'chores': 6, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 3} | 0.633 | n/a |
| fold 3/5 | 0 | 0.8 | 0.659 (29/44) | 3.25 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'walking': 0} | 0.667 | n/a |
| fold 3/5 | 1 | 0.8 | 0.568 (25/44) | 6.49 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 6, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.547 | n/a |
| fold 3/5 | 2 | 0.8 | 0.614 (27/44) | 5.41 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 4, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.629 | n/a |
| fold 4/5 | 0 | 0.8 | 0.705 (31/44) | 5.39 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 1, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 5, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.64 | n/a |
| fold 4/5 | 1 | 0.8 | 0.818 (36/44) | 2.16 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.735 | n/a |
| fold 4/5 | 2 | 0.8 | 0.705 (31/44) | 2.16 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.725 | n/a |
| fold 5/5 | 0 | 0.8 | 0.568 (25/44) | 1.09 | {'bend_pickup': 1, 'crouch_kneel': 3, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 6, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.546 | n/a |
| fold 5/5 | 1 | 0.8 | 0.682 (30/44) | 4.34 | {'bend_pickup': 0, 'crouch_kneel': 3, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.66 | n/a |
| fold 5/5 | 2 | 0.8 | 0.659 (29/44) | 8.68 | {'bend_pickup': 1, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.648 | n/a |
