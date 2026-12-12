# Training run `20261201_201153_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 442 captures, 188 fall events
- Rooms: room_hugo, academy_3, kitchen_mateus, room_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 4.98 ms; train throughput: 2.68e+04 windows/s

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.512 (289/564) | 12.6 over 3.92 h (11.8 h summed over seeds) | 0.386 ± 0.067 | 1.6 |

Seed spread: models of the same fold differ by 0.0344 in fall recall, 2.52 false alarms per hour and 0.0371 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.622 (351/564) | 351 | 1.78 | 0.0539 (351/6511) |
| 0.05 | 0.723 (408/564) | 135 | 0.821 | 0.143 (408/2853) |
| 0.1 | 0.736 (415/564) | 82 | 0.541 | 0.215 (415/1933) |
| 0.2 | 0.683 (385/564) | 50.5 | 0.383 | 0.279 (385/1379) |
| 0.3 | 0.665 (375/564) | 38.3 | 0.296 | 0.328 (375/1142) |
| 0.4 | 0.631 (356/564) | 29.9 | 0.234 | 0.364 (356/978) |
| 0.5 | 0.613 (346/564) | 24.8 | 0.191 | 0.401 (346/863) |
| 0.6 | 0.587 (331/564) | 20.2 | 0.165 | 0.433 (331/764) |
| 0.7 | 0.55 (310/564) | 16.9 | 0.135 | 0.461 (310/673) |
| 0.8 | 0.512 (289/564) | 12.6 | 0.104 | 0.512 (289/565) |
| 0.9 | 0.39 (220/564) | 7.22 | 0.0631 | 0.577 (220/381) |
| 0.95 | 0.268 (151/564) | 2.8 | 0.0345 | 0.671 (151/225) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.457 (single models: 0.386).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.617 (116/188) | 354 | 1.78 | 0.0531 (116/2184) |
| 0.05 | 0.723 (136/188) | 145 | 0.847 | 0.136 (136/1000) |
| 0.1 | 0.771 (145/188) | 90.7 | 0.626 | 0.203 (145/715) |
| 0.2 | 0.787 (148/188) | 55.8 | 0.437 | 0.287 (148/516) |
| 0.3 | 0.75 (141/188) | 41.3 | 0.311 | 0.34 (141/415) |
| 0.4 | 0.67 (126/188) | 25.5 | 0.194 | 0.419 (126/301) |
| 0.5 | 0.617 (116/188) | 16.6 | 0.158 | 0.483 (116/240) |
| 0.6 | 0.537 (101/188) | 11.7 | 0.0991 | 0.546 (101/185) |
| 0.7 | 0.441 (83/188) | 6.12 | 0.0586 | 0.624 (83/133) |
| 0.8 | 0.372 (70/188) | 4.33 | 0.036 | 0.673 (70/104) |
| 0.9 | 0.277 (52/188) | 1.53 | 0.027 | 0.743 (52/70) |
| 0.95 | 0.165 (31/188) | 0.51 | 0.018 | 0.816 (31/38) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.525 (74/141) | 349 | 1.74 | 0.0425 (74/1740) |
| 0.05 | 0.66 (93/141) | 142 | 0.583 | 0.121 (93/769) |
| 0.1 | 0.695 (98/141) | 78.2 | 0.325 | 0.205 (98/478) |
| 0.2 | 0.681 (96/141) | 46.7 | 0.192 | 0.291 (96/330) |
| 0.3 | 0.695 (98/141) | 36.5 | 0.142 | 0.348 (98/282) |
| 0.4 | 0.674 (95/141) | 30.5 | 0.125 | 0.374 (95/254) |
| 0.5 | 0.674 (95/141) | 24.7 | 0.117 | 0.415 (95/229) |
| 0.6 | 0.674 (95/141) | 21.4 | 0.108 | 0.444 (95/214) |
| 0.7 | 0.66 (93/141) | 18.9 | 0.075 | 0.477 (93/195) |
| 0.8 | 0.631 (89/141) | 14.3 | 0.0667 | 0.527 (89/169) |
| 0.9 | 0.624 (88/141) | 7.69 | 0.05 | 0.672 (88/131) |
| 0.95 | 0.539 (76/141) | 3.02 | 0.025 | 0.792 (76/96) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.511 (24/47) | 351 | 1.75 | 0.0412 (24/582) |
| 0.05 | 0.638 (30/47) | 147 | 0.525 | 0.113 (30/265) |
| 0.1 | 0.723 (34/47) | 85.7 | 0.375 | 0.194 (34/175) |
| 0.2 | 0.766 (36/47) | 53.5 | 0.225 | 0.281 (36/128) |
| 0.3 | 0.745 (35/47) | 42 | 0.2 | 0.321 (35/109) |
| 0.4 | 0.66 (31/47) | 24.7 | 0.1 | 0.413 (31/75) |
| 0.5 | 0.681 (32/47) | 14.8 | 0.1 | 0.516 (32/62) |
| 0.6 | 0.66 (31/47) | 10.7 | 0.075 | 0.62 (31/50) |
| 0.7 | 0.617 (29/47) | 5.77 | 0 | 0.744 (29/39) |
| 0.8 | 0.553 (26/47) | 4.12 | 0 | 0.765 (26/34) |
| 0.9 | 0.511 (24/47) | 0.824 | 0 | 0.923 (24/26) |
| 0.95 | 0.447 (21/47) | 0 | 0 | 0.955 (21/22) |

### kitchen_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.572 (79/138) | 348 | 2 | 0.0455 (79/1738) |
| 0.05 | 0.891 (123/138) | 181 | 0.952 | 0.138 (123/890) |
| 0.1 | 0.848 (117/138) | 123 | 0.605 | 0.186 (117/629) |
| 0.2 | 0.775 (107/138) | 75.7 | 0.386 | 0.251 (107/427) |
| 0.3 | 0.746 (103/138) | 57.7 | 0.271 | 0.304 (103/339) |
| 0.4 | 0.703 (97/138) | 43.6 | 0.186 | 0.357 (97/272) |
| 0.5 | 0.681 (94/138) | 34.2 | 0.143 | 0.407 (94/231) |
| 0.6 | 0.63 (87/138) | 26.6 | 0.119 | 0.439 (87/198) |
| 0.7 | 0.58 (80/138) | 21.1 | 0.1 | 0.471 (80/170) |
| 0.8 | 0.522 (72/138) | 15.6 | 0.0762 | 0.522 (72/138) |
| 0.9 | 0.399 (55/138) | 10 | 0.0524 | 0.567 (55/97) |
| 0.95 | 0.275 (38/138) | 4.15 | 0.0238 | 0.679 (38/56) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.565 (26/46) | 353 | 2 | 0.0445 (26/584) |
| 0.05 | 0.891 (41/46) | 196 | 0.986 | 0.13 (41/316) |
| 0.1 | 0.891 (41/46) | 133 | 0.643 | 0.181 (41/227) |
| 0.2 | 0.891 (41/46) | 79.8 | 0.443 | 0.265 (41/155) |
| 0.3 | 0.826 (38/46) | 59.1 | 0.243 | 0.322 (38/118) |
| 0.4 | 0.761 (35/46) | 38.4 | 0.143 | 0.412 (35/85) |
| 0.5 | 0.674 (31/46) | 21.8 | 0.1 | 0.517 (31/60) |
| 0.6 | 0.587 (27/46) | 16.6 | 0.0571 | 0.562 (27/48) |
| 0.7 | 0.478 (22/46) | 10.4 | 0.0429 | 0.611 (22/36) |
| 0.8 | 0.391 (18/46) | 7.26 | 0.0286 | 0.643 (18/28) |
| 0.9 | 0.283 (13/46) | 4.15 | 0.0286 | 0.684 (13/19) |
| 0.95 | 0.152 (7/46) | 1.04 | 0.0286 | 0.7 (7/10) |

### room_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.483 (71/147) | 356 | 1.66 | 0.0313 (71/2268) |
| 0.05 | 0.68 (100/147) | 109 | 0.824 | 0.113 (100/884) |
| 0.1 | 0.782 (115/147) | 64 | 0.577 | 0.19 (115/606) |
| 0.2 | 0.701 (103/147) | 40.9 | 0.449 | 0.231 (103/446) |
| 0.3 | 0.687 (101/147) | 28.8 | 0.366 | 0.279 (101/362) |
| 0.4 | 0.66 (97/147) | 22.1 | 0.304 | 0.316 (97/307) |
| 0.5 | 0.646 (95/147) | 20.1 | 0.247 | 0.347 (95/274) |
| 0.6 | 0.605 (89/147) | 16.7 | 0.214 | 0.371 (89/240) |
| 0.7 | 0.565 (83/147) | 14.1 | 0.179 | 0.393 (83/211) |
| 0.8 | 0.537 (79/147) | 10.3 | 0.134 | 0.451 (79/175) |
| 0.9 | 0.293 (43/147) | 5.14 | 0.0744 | 0.462 (43/93) |
| 0.95 | 0.15 (22/147) | 1.54 | 0.0446 | 0.489 (22/45) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (23/49) | 358 | 1.66 | 0.0303 (23/759) |
| 0.05 | 0.673 (33/49) | 113 | 0.875 | 0.107 (33/307) |
| 0.1 | 0.816 (40/49) | 73.3 | 0.705 | 0.172 (40/232) |
| 0.2 | 0.837 (41/49) | 46.3 | 0.509 | 0.241 (41/170) |
| 0.3 | 0.796 (39/49) | 31.6 | 0.393 | 0.289 (39/135) |
| 0.4 | 0.714 (35/49) | 20.1 | 0.259 | 0.368 (35/95) |
| 0.5 | 0.633 (31/49) | 16.2 | 0.214 | 0.388 (31/80) |
| 0.6 | 0.469 (23/49) | 10 | 0.134 | 0.411 (23/56) |
| 0.7 | 0.408 (20/49) | 4.63 | 0.0893 | 0.5 (20/40) |
| 0.8 | 0.367 (18/49) | 3.09 | 0.0536 | 0.621 (18/29) |
| 0.9 | 0.204 (10/49) | 0 | 0.0357 | 0.667 (10/15) |
| 0.95 | 0.0408 (2/49) | 0 | 0.0179 | 0.5 (2/4) |

### room_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.92 (127/138) | 344 | n/a | 0.166 (127/765) |
| 0.05 | 0.667 (92/138) | 94.4 | n/a | 0.297 (92/310) |
| 0.1 | 0.616 (85/138) | 55 | n/a | 0.386 (85/220) |
| 0.2 | 0.572 (79/138) | 34.2 | n/a | 0.449 (79/176) |
| 0.3 | 0.529 (73/138) | 29 | n/a | 0.459 (73/159) |
| 0.4 | 0.486 (67/138) | 21.5 | n/a | 0.462 (67/145) |
| 0.5 | 0.449 (62/138) | 18.6 | n/a | 0.481 (62/129) |
| 0.6 | 0.435 (60/138) | 13.4 | n/a | 0.536 (60/112) |
| 0.7 | 0.391 (54/138) | 10.4 | n/a | 0.557 (54/97) |
| 0.8 | 0.355 (49/138) | 8.17 | n/a | 0.59 (49/83) |
| 0.9 | 0.246 (34/138) | 5.94 | n/a | 0.567 (34/60) |
| 0.95 | 0.109 (15/138) | 2.97 | n/a | 0.536 (15/28) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.935 (43/46) | 352 | n/a | 0.166 (43/259) |
| 0.05 | 0.696 (32/46) | 116 | n/a | 0.286 (32/112) |
| 0.1 | 0.652 (30/46) | 64.6 | n/a | 0.37 (30/81) |
| 0.2 | 0.652 (30/46) | 37.9 | n/a | 0.476 (30/63) |
| 0.3 | 0.63 (29/46) | 29 | n/a | 0.547 (29/53) |
| 0.4 | 0.543 (25/46) | 15.6 | n/a | 0.543 (25/46) |
| 0.5 | 0.478 (22/46) | 11.1 | n/a | 0.579 (22/38) |
| 0.6 | 0.435 (20/46) | 8.92 | n/a | 0.645 (20/31) |
| 0.7 | 0.261 (12/46) | 2.23 | n/a | 0.667 (12/18) |
| 0.8 | 0.174 (8/46) | 2.23 | n/a | 0.615 (8/13) |
| 0.9 | 0.109 (5/46) | 2.23 | n/a | 0.5 (5/10) |
| 0.95 | 0.0217 (1/46) | 2.23 | n/a | 0.5 (1/2) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 18 | 3/3 | 5.6, 7.9 ×2, 26.5, 32.5, 38.3 ×2, 46.1, 64.6, 80.7 ×3, 96.1 ×2, 119.8, 134.3 ×2, 152.9 |
| `test220_20261122_152816_571072` | random | room_hugo | 15 | 3/3 | 5.3, 16.4, 39.8 ×3, 50.9, 54.5, 154.4, 197.1, 283.0, 291.4, 310.6, 353.8 ×2, 419.1 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 15 | 3/3 | 92.7, 205.7, 209.6, 251.0 ×2, 285.6 ×3, 295.7, 311.3 ×2, 353.8, 615.2 ×3 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 11 | 3/3 | 23.7 ×2, 38.1 ×3, 94.1, 370.6, 392.4 ×3, 572.0 |
| `test405_20261201_133601_171580` | random | kitchen_mateus | 11 | 3/3 | 85.0, 262.9, 278.7, 284.2, 328.9 ×2, 348.8, 407.3, 417.5 ×3 |
| `test227_20261124_183834_557085` | random | academy_3 | 8 | 3/3 | 32.5, 74.5, 243.9, 270.5, 415.3, 560.2, 586.6, 682.6 |
| `test226_20261124_183126_155659` | random | academy_3 | 7 | 3/3 | 5.3, 20.0, 123.7, 235.5, 259.3, 260.5, 284.5 |
| `test228_20261124_185154_299126` | random | academy_3 | 7 | 3/3 | 35.6, 128.5, 345.4, 443.3, 505.3 ×2, 573.7 |
| `test217_20261122_151426_514936` | walking | room_hugo | 6 | 3/3 | 78.1, 99.2 ×2, 117.9 ×2, 136.9 |
| `test223_20261122_171113_786310` | chores | room_hugo | 6 | 3/3 | 10.4, 12.8, 74.9, 109.0, 119.6, 207.9 |
| `test277_20261125_165552_470082` | chores | academy_3 | 6 | 2/3 | 32.9, 65.1, 68.9, 77.3, 86.2, 107.8 |
| `test582_20261201_193318_728012` | standing | room_rodrigo | 6 | 3/3 | 41.2 ×2, 72.5 ×3, 120.3 |
| `test110_20261121_194050_742591` | lie_down_fast | room_hugo | 5 | 3/3 | 7.8 ×3, 18.1 ×2 |
| `test218_20261122_151816_869563` | walking | room_hugo | 5 | 2/3 | 7.5, 31.3, 50.2 ×2, 174.3 |
| `test230_20261124_190919_746289` | walking | academy_3 | 5 | 3/3 | 56.0, 80.9 ×2, 127.5, 145.7 |
| `test224_20261122_172340_777847` | random | room_hugo | 4 | 2/3 | 57.2, 582.3, 685.0, 734.2 |
| `test404_20261201_125630_045479` | sitting | kitchen_mateus | 4 | 2/3 | 48.1 ×2, 67.3, 260.5 |
| `test423_20261201_141859_264270` | lie_down_fast | kitchen_mateus | 4 | 3/3 | 9.2 ×3, 19.3 |
| `test477_20261201_152110_802749` | walking | kitchen_mateus | 4 | 3/3 | 300.5, 314.2, 518.5, 595.5 |
| `test581_20261201_192539_385554` | walking | room_rodrigo | 4 | 2/3 | 165.4, 190.9, 203.8, 255.2 |

75 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.632 (24/38) | 7.64 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 7, 'pet': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.393 | n/a |
| fold 1/5 | 1 | 0.8 | 0.579 (22/38) | 17.8 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 7, 'pet': 0, 'random': 13, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.376 | n/a |
| fold 1/5 | 2 | 0.8 | 0.605 (23/38) | 7.64 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'pet': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.381 | n/a |
| fold 2/5 | 0 | 0.8 | 0.432 (16/37) | 2.57 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 1} | 0.47 | n/a |
| fold 2/5 | 1 | 0.8 | 0.514 (19/37) | 6.42 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 4, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'random': 4, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 1} | 0.449 | n/a |
| fold 2/5 | 2 | 0.8 | 0.459 (17/37) | 5.13 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 2, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 2} | 0.464 | n/a |
| fold 3/5 | 0 | 0.8 | 0.541 (20/37) | 24.1 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 2, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 7, 'sedentary_activity': 1, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 4} | 0.382 | n/a |
| fold 3/5 | 1 | 0.8 | 0.541 (20/37) | 21.6 | {'bend_pickup': 0, 'chores': 9, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 4} | 0.439 | n/a |
| fold 3/5 | 2 | 0.8 | 0.486 (18/37) | 17.8 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.388 | n/a |
| fold 4/5 | 0 | 0.8 | 0.447 (17/38) | 20.4 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 7, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 2, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 4} | 0.281 | n/a |
| fold 4/5 | 1 | 0.8 | 0.5 (19/38) | 14 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 6, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 2, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 1} | 0.346 | n/a |
| fold 4/5 | 2 | 0.8 | 0.368 (14/38) | 14 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 6, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 2, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.39 | n/a |
| fold 5/5 | 0 | 0.8 | 0.5 (19/38) | 10.2 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 4, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 6, 'sit_abrupt': 0, 'sitting': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.205 | n/a |
| fold 5/5 | 1 | 0.8 | 0.579 (22/38) | 10.2 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 3, 'fall_forward': 2, 'fall_recovered': 4, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 5, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 3} | 0.414 | n/a |
| fold 5/5 | 2 | 0.8 | 0.5 (19/38) | 8.91 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 1, 'fall_recovered': 5, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 4, 'sit_abrupt': 1, 'sitting': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.417 | n/a |
