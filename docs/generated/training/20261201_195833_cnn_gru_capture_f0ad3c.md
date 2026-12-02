# Training run `20261201_195833_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 442 captures, 188 fall events
- Rooms: sala_hugo, academy_3, cozinha_mateus, sala_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.32 ms; train throughput: 3.85e+04 windows/s

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.504 (284/564) | 11.5 over 3.92 h (11.8 h summed over seeds) | 0.389 ± 0.0427 | 1.88 |

Seed spread: models of the same fold differ by 0.038 in fall recall, 2.47 false alarms per hour and 0.0298 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.624 (352/564) | 351 | 1.78 | 0.0541 (352/6507) |
| 0.05 | 0.715 (403/564) | 141 | 0.872 | 0.136 (403/2957) |
| 0.1 | 0.716 (404/564) | 85.7 | 0.566 | 0.201 (404/2007) |
| 0.2 | 0.69 (389/564) | 54.3 | 0.375 | 0.271 (389/1437) |
| 0.3 | 0.679 (383/564) | 40.7 | 0.273 | 0.328 (383/1166) |
| 0.4 | 0.66 (372/564) | 32.7 | 0.221 | 0.368 (372/1011) |
| 0.5 | 0.624 (352/564) | 26.6 | 0.174 | 0.4 (352/879) |
| 0.6 | 0.608 (343/564) | 21.7 | 0.143 | 0.443 (343/774) |
| 0.7 | 0.571 (322/564) | 16 | 0.116 | 0.494 (322/652) |
| 0.8 | 0.504 (284/564) | 11.5 | 0.0901 | 0.527 (284/539) |
| 0.9 | 0.392 (221/564) | 4.84 | 0.0616 | 0.621 (221/356) |
| 0.95 | 0.241 (136/564) | 1.27 | 0.036 | 0.705 (136/193) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.461 (single models: 0.389).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.622 (117/188) | 353 | 1.78 | 0.0536 (117/2182) |
| 0.05 | 0.713 (134/188) | 153 | 0.923 | 0.127 (134/1058) |
| 0.1 | 0.766 (144/188) | 99.4 | 0.653 | 0.188 (144/764) |
| 0.2 | 0.777 (146/188) | 57.4 | 0.387 | 0.284 (146/514) |
| 0.3 | 0.745 (140/188) | 34.7 | 0.284 | 0.365 (140/384) |
| 0.4 | 0.702 (132/188) | 24.2 | 0.176 | 0.443 (132/298) |
| 0.5 | 0.654 (123/188) | 17.6 | 0.135 | 0.496 (123/248) |
| 0.6 | 0.569 (107/188) | 11.7 | 0.0991 | 0.552 (107/194) |
| 0.7 | 0.447 (84/188) | 6.63 | 0.0721 | 0.618 (84/136) |
| 0.8 | 0.367 (69/188) | 3.31 | 0.045 | 0.697 (69/99) |
| 0.9 | 0.261 (49/188) | 0.765 | 0.018 | 0.803 (49/61) |
| 0.95 | 0.165 (31/188) | 0.255 | 0.0135 | 0.838 (31/37) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.511 (72/141) | 348 | 1.73 | 0.0415 (72/1733) |
| 0.05 | 0.652 (92/141) | 142 | 0.667 | 0.118 (92/782) |
| 0.1 | 0.645 (91/141) | 82.1 | 0.342 | 0.182 (91/499) |
| 0.2 | 0.652 (92/141) | 51.1 | 0.225 | 0.256 (92/360) |
| 0.3 | 0.652 (92/141) | 40.9 | 0.142 | 0.305 (92/302) |
| 0.4 | 0.638 (90/141) | 32.7 | 0.117 | 0.34 (90/265) |
| 0.5 | 0.667 (94/141) | 27.2 | 0.1 | 0.393 (94/239) |
| 0.6 | 0.667 (94/141) | 23.3 | 0.0917 | 0.427 (94/220) |
| 0.7 | 0.688 (97/141) | 17.6 | 0.0833 | 0.5 (97/194) |
| 0.8 | 0.652 (92/141) | 12.6 | 0.0667 | 0.551 (92/167) |
| 0.9 | 0.61 (86/141) | 5.22 | 0.0417 | 0.705 (86/122) |
| 0.95 | 0.496 (70/141) | 1.65 | 0.0333 | 0.795 (70/88) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.511 (24/47) | 352 | 1.75 | 0.0412 (24/583) |
| 0.05 | 0.66 (31/47) | 154 | 0.65 | 0.111 (31/280) |
| 0.1 | 0.681 (32/47) | 91.4 | 0.4 | 0.173 (32/185) |
| 0.2 | 0.702 (33/47) | 54.4 | 0.225 | 0.254 (33/130) |
| 0.3 | 0.66 (31/47) | 31.3 | 0.175 | 0.326 (31/95) |
| 0.4 | 0.66 (31/47) | 23.1 | 0.1 | 0.408 (31/76) |
| 0.5 | 0.638 (30/47) | 18.9 | 0.075 | 0.441 (30/68) |
| 0.6 | 0.66 (31/47) | 15.6 | 0.075 | 0.517 (31/60) |
| 0.7 | 0.617 (29/47) | 5.77 | 0.05 | 0.707 (29/41) |
| 0.8 | 0.574 (27/47) | 4.12 | 0.025 | 0.75 (27/36) |
| 0.9 | 0.532 (25/47) | 0 | 0 | 0.926 (25/27) |
| 0.95 | 0.447 (21/47) | 0 | 0 | 0.955 (21/22) |

### cozinha_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.587 (81/138) | 351 | 2 | 0.0464 (81/1747) |
| 0.05 | 0.87 (120/138) | 196 | 1.04 | 0.124 (120/967) |
| 0.1 | 0.848 (117/138) | 129 | 0.652 | 0.176 (117/665) |
| 0.2 | 0.819 (113/138) | 81.9 | 0.371 | 0.252 (113/449) |
| 0.3 | 0.775 (107/138) | 58.4 | 0.243 | 0.313 (107/342) |
| 0.4 | 0.732 (101/138) | 45.6 | 0.186 | 0.357 (101/283) |
| 0.5 | 0.674 (93/138) | 32.8 | 0.124 | 0.415 (93/224) |
| 0.6 | 0.638 (88/138) | 23.8 | 0.105 | 0.473 (88/186) |
| 0.7 | 0.594 (82/138) | 16.9 | 0.0905 | 0.529 (82/155) |
| 0.8 | 0.551 (76/138) | 12.8 | 0.0762 | 0.571 (76/133) |
| 0.9 | 0.399 (55/138) | 5.18 | 0.0571 | 0.655 (55/84) |
| 0.95 | 0.188 (26/138) | 1.04 | 0.0286 | 0.743 (26/35) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.587 (27/46) | 354 | 2 | 0.0462 (27/585) |
| 0.05 | 0.891 (41/46) | 222 | 1.11 | 0.115 (41/355) |
| 0.1 | 0.891 (41/46) | 153 | 0.743 | 0.158 (41/259) |
| 0.2 | 0.87 (40/46) | 85 | 0.414 | 0.253 (40/158) |
| 0.3 | 0.848 (39/46) | 47.7 | 0.229 | 0.371 (39/105) |
| 0.4 | 0.804 (37/46) | 31.1 | 0.129 | 0.474 (37/78) |
| 0.5 | 0.717 (33/46) | 18.7 | 0.0857 | 0.569 (33/58) |
| 0.6 | 0.609 (28/46) | 9.33 | 0.0429 | 0.683 (28/41) |
| 0.7 | 0.478 (22/46) | 7.26 | 0.0429 | 0.667 (22/33) |
| 0.8 | 0.37 (17/46) | 4.15 | 0.0286 | 0.739 (17/23) |
| 0.9 | 0.283 (13/46) | 2.07 | 0.0286 | 0.765 (13/17) |
| 0.95 | 0.087 (4/46) | 0 | 0.0143 | 0.8 (4/5) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.476 (70/147) | 355 | 1.66 | 0.0309 (70/2265) |
| 0.05 | 0.66 (97/147) | 114 | 0.842 | 0.106 (97/912) |
| 0.1 | 0.755 (111/147) | 73.6 | 0.592 | 0.172 (111/646) |
| 0.2 | 0.728 (107/147) | 45.5 | 0.432 | 0.231 (107/463) |
| 0.3 | 0.741 (109/147) | 34 | 0.339 | 0.289 (109/377) |
| 0.4 | 0.741 (109/147) | 28 | 0.28 | 0.33 (109/330) |
| 0.5 | 0.694 (102/147) | 25.2 | 0.232 | 0.346 (102/295) |
| 0.6 | 0.667 (98/147) | 20.8 | 0.185 | 0.384 (98/255) |
| 0.7 | 0.585 (86/147) | 15.4 | 0.143 | 0.42 (86/205) |
| 0.8 | 0.469 (69/147) | 10.3 | 0.107 | 0.445 (69/155) |
| 0.9 | 0.333 (49/147) | 3.86 | 0.0714 | 0.527 (49/93) |
| 0.95 | 0.143 (21/147) | 0.772 | 0.0417 | 0.553 (21/38) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (23/49) | 356 | 1.66 | 0.0304 (23/757) |
| 0.05 | 0.633 (31/49) | 120 | 0.902 | 0.0963 (31/322) |
| 0.1 | 0.837 (41/49) | 79.5 | 0.688 | 0.172 (41/239) |
| 0.2 | 0.898 (44/49) | 48.6 | 0.429 | 0.262 (44/168) |
| 0.3 | 0.857 (42/49) | 34 | 0.357 | 0.313 (42/134) |
| 0.4 | 0.776 (38/49) | 23.1 | 0.232 | 0.384 (38/99) |
| 0.5 | 0.714 (35/49) | 17.7 | 0.188 | 0.417 (35/84) |
| 0.6 | 0.571 (28/49) | 11.6 | 0.143 | 0.444 (28/63) |
| 0.7 | 0.388 (19/49) | 7.72 | 0.0982 | 0.463 (19/41) |
| 0.8 | 0.327 (16/49) | 2.31 | 0.0625 | 0.593 (16/27) |
| 0.9 | 0.143 (7/49) | 0 | 0.0179 | 0.778 (7/9) |
| 0.95 | 0.0612 (3/49) | 0 | 0.0179 | 0.6 (3/5) |

### sala_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.935 (129/138) | 343 | n/a | 0.169 (129/762) |
| 0.05 | 0.681 (94/138) | 92.1 | n/a | 0.318 (94/296) |
| 0.1 | 0.616 (85/138) | 37.9 | n/a | 0.431 (85/197) |
| 0.2 | 0.558 (77/138) | 29 | n/a | 0.467 (77/165) |
| 0.3 | 0.543 (75/138) | 21.5 | n/a | 0.517 (75/145) |
| 0.4 | 0.522 (72/138) | 18.6 | n/a | 0.541 (72/133) |
| 0.5 | 0.457 (63/138) | 15.6 | n/a | 0.521 (63/121) |
| 0.6 | 0.457 (63/138) | 14.9 | n/a | 0.558 (63/113) |
| 0.7 | 0.413 (57/138) | 11.1 | n/a | 0.582 (57/98) |
| 0.8 | 0.341 (47/138) | 8.92 | n/a | 0.56 (47/84) |
| 0.9 | 0.225 (31/138) | 5.94 | n/a | 0.544 (31/57) |
| 0.95 | 0.138 (19/138) | 2.23 | n/a | 0.594 (19/32) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.935 (43/46) | 348 | n/a | 0.167 (43/257) |
| 0.05 | 0.674 (31/46) | 95.8 | n/a | 0.307 (31/101) |
| 0.1 | 0.652 (30/46) | 62.4 | n/a | 0.37 (30/81) |
| 0.2 | 0.63 (29/46) | 31.2 | n/a | 0.5 (29/58) |
| 0.3 | 0.609 (28/46) | 17.8 | n/a | 0.56 (28/50) |
| 0.4 | 0.565 (26/46) | 15.6 | n/a | 0.578 (26/45) |
| 0.5 | 0.543 (25/46) | 11.1 | n/a | 0.658 (25/38) |
| 0.6 | 0.435 (20/46) | 6.69 | n/a | 0.667 (20/30) |
| 0.7 | 0.304 (14/46) | 4.46 | n/a | 0.667 (14/21) |
| 0.8 | 0.196 (9/46) | 2.23 | n/a | 0.692 (9/13) |
| 0.9 | 0.087 (4/46) | 2.23 | n/a | 0.5 (4/8) |
| 0.95 | 0.0652 (3/46) | 2.23 | n/a | 0.6 (3/5) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 16 | 3/3 | 8.0 ×2, 32.2, 38.7, 42.4 ×2, 80.7 ×3, 96.1, 118.4, 134.5, 142.7 ×2, 152.9 ×2 |
| `test220_20261122_152816_571072` | random | sala_hugo | 15 | 3/3 | 5.3, 39.7, 50.5 ×2, 154.4, 172.6, 196.4 ×2, 282.3, 289.3, 353.8, 384.5 ×2, 419.1 ×2 |
| `test402_20261201_121354_007415` | random | cozinha_mateus | 12 | 3/3 | 205.3, 251.2 ×2, 285.7 ×3, 296.2, 311.2 ×2, 353.8, 615.3 ×2 |
| `test403_20261201_123149_651536` | random | cozinha_mateus | 11 | 3/3 | 14.2, 24.3, 38.2 ×3, 370.9, 392.5 ×3, 523.7, 573.4 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 8 | 3/3 | 11.1 ×2, 53.1, 106.6, 119.1 ×2, 209.3, 215.6 |
| `test227_20261124_183834_557085` | random | academy_3 | 8 | 3/3 | 32.6 ×2, 50.0, 267.2, 415.3, 560.5, 682.1 ×2 |
| `test277_20261125_165552_470082` | chores | academy_3 | 8 | 3/3 | 17.1, 22.1, 32.8 ×2, 60.5, 68.7, 107.8, 115.5 |
| `test405_20261201_133601_171580` | random | cozinha_mateus | 8 | 3/3 | 263.3, 272.7, 284.5, 328.9, 349.5, 407.6, 418.1 ×2 |
| `test582_20261201_193318_728012` | standing | sala_rodrigo | 8 | 3/3 | 41.3 ×2, 72.7 ×3, 109.3, 120.1 ×2 |
| `test226_20261124_183126_155659` | random | academy_3 | 6 | 3/3 | 5.3 ×3, 259.5 ×2, 285.2 |
| `test110_20261121_194050_742591` | lie_down_fast | sala_hugo | 5 | 3/3 | 7.8 ×3, 17.9 ×2 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 5 | 3/3 | 8.0 ×2, 51.2, 174.3, 175.7 |
| `test224_20261122_172340_777847` | random | sala_hugo | 4 | 2/3 | 56.9 ×2, 182.7, 698.5 |
| `test271_20261125_164846_826550` | fall_recovered | academy_3 | 4 | 3/3 | 7.0, 26.9 ×3 |
| `test423_20261201_141859_264270` | lie_down_fast | cozinha_mateus | 4 | 3/3 | 9.4 ×3, 20.0 |
| `test581_20261201_192539_385554` | walking | sala_rodrigo | 4 | 2/3 | 165.7, 203.8, 255.4, 262.9 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 3 | 3/3 | 6.9 ×3 |
| `test132_20261122_103902_648382` | sit_abrupt | sala_hugo | 3 | 3/3 | 7.0, 16.9, 19.7 |
| `test207_20261122_124504_680940` | random | sala_hugo | 3 | 3/3 | 168.8, 206.7, 216.1 |
| `test228_20261124_185154_299126` | random | academy_3 | 3 | 2/3 | 129.9, 345.7, 505.5 |

78 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test220_20261122_152816_571072` | random | sala_hugo | 4 | 16.1, 42.1, 172.6, 289.0, 292.9, 297.9 ×2, 305.3, 384.8 |
| `test227_20261124_183834_557085` | random | academy_3 | 4 | 171.7 ×2, 212.9, 222.3, 491.6, 604.9 |
| `test224_20261122_172340_777847` | random | sala_hugo | 3 | 58.9, 298.1, 305.8, 385.7, 653.1 |
| `test477_20261201_152110_802749` | walking | cozinha_mateus | 4 | 181.7 ×3, 526.6, 538.9 |
| `test403_20261201_123149_651536` | random | cozinha_mateus | 3 | 38.0, 489.9, 526.6, 598.6 |
| `test405_20261201_133601_171580` | random | cozinha_mateus | 2 | 365.8, 377.1, 409.5 ×2 |
| `test174_20261122_113128_077978` | door_slam | sala_hugo | 3 | 7.0 ×3 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 3 | 109.3, 128.5 ×2 |
| `test226_20261124_183126_155659` | random | academy_3 | 3 | 5.8 ×2, 73.3 |
| `test143_20261122_104723_622966` | stumble_recovered | sala_hugo | 1 | 8.0, 9.7 |
| `test207_20261122_124504_680940` | random | sala_hugo | 2 | 21.4 ×2 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 1 | 111.9, 145.3 |
| `test230_20261124_190919_746289` | walking | academy_3 | 2 | 146.0, 267.2 |
| `test278_20261125_165916_864906` | chores | academy_3 | 2 | 7.7, 123.4 |
| `test111_20261121_194125_145389` | lie_down_fast | sala_hugo | 1 | 10.1 |
| `test115_20261121_194342_030383` | lie_down_fast | sala_hugo | 1 | 9.9 |
| `test184_20261122_113814_559825` | door_pass | sala_hugo | 1 | 19.3 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 1 | 106.4 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 1 | 44.0 |
| `test228_20261124_185154_299126` | random | academy_3 | 1 | 109.7 |

7 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.526 (20/38) | 10.2 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 2, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 7, 'pet': 1, 'random': 7, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.3 | n/a |
| fold 1/5 | 1 | 0.8 | 0.605 (23/38) | 15.3 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 2, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'pet': 0, 'random': 11, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 1, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.37 | n/a |
| fold 1/5 | 2 | 0.8 | 0.579 (22/38) | 8.92 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 2, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'pet': 0, 'random': 7, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.393 | n/a |
| fold 2/5 | 0 | 0.8 | 0.432 (16/37) | 3.85 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 1, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 1} | 0.402 | n/a |
| fold 2/5 | 1 | 0.8 | 0.405 (15/37) | 1.28 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 2, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 1} | 0.393 | n/a |
| fold 2/5 | 2 | 0.8 | 0.378 (14/37) | 3.85 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 2, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 1} | 0.439 | n/a |
| fold 3/5 | 0 | 0.8 | 0.568 (21/37) | 22.9 | {'bend_pickup': 0, 'chores': 12, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.379 | n/a |
| fold 3/5 | 1 | 0.8 | 0.568 (21/37) | 15.2 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 1, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 3} | 0.402 | n/a |
| fold 3/5 | 2 | 0.8 | 0.541 (20/37) | 17.8 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 1, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 3} | 0.44 | n/a |
| fold 4/5 | 0 | 0.8 | 0.5 (19/38) | 16.5 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 7, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 2, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 2} | 0.431 | n/a |
| fold 4/5 | 1 | 0.8 | 0.632 (24/38) | 20.4 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 7, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 4, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 1} | 0.432 | n/a |
| fold 4/5 | 2 | 0.8 | 0.447 (17/38) | 11.5 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 5, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 2, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.391 | n/a |
| fold 5/5 | 0 | 0.8 | 0.474 (18/38) | 10.2 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 3, 'fall_forward': 0, 'fall_recovered': 4, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 6, 'sit_abrupt': 0, 'sitting': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.3 | n/a |
| fold 5/5 | 1 | 0.8 | 0.395 (15/38) | 6.36 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 3} | 0.35 | n/a |
| fold 5/5 | 2 | 0.8 | 0.5 (19/38) | 7.64 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 4, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 4, 'sit_abrupt': 1, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.411 | n/a |
