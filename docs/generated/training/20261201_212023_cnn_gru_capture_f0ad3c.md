# Training run `20261201_212023_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 442 captures, 188 fall events
- Rooms: sala_hugo, academy_3, cozinha_mateus, sala_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 4.87 ms; train throughput: 1.98e+04 windows/s
- Distillation: each fold also trains one student per seed on the mean probability of its 3 seed models (teacher share 0.7); the final model is a student

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.48 (271/564) | 12.8 over 3.92 h (11.8 h summed over seeds) | 0.378 ± 0.0343 | 1.72 |

Seed spread: models of the same fold differ by 0.0467 in fall recall, 3.57 false alarms per hour and 0.0275 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.622 (351/564) | 351 | 1.78 | 0.0538 (351/6521) |
| 0.05 | 0.704 (397/564) | 126 | 0.776 | 0.148 (397/2690) |
| 0.1 | 0.697 (393/564) | 77.4 | 0.512 | 0.214 (393/1837) |
| 0.2 | 0.654 (369/564) | 51.6 | 0.329 | 0.278 (369/1327) |
| 0.3 | 0.628 (354/564) | 39.2 | 0.254 | 0.322 (354/1098) |
| 0.4 | 0.601 (339/564) | 31.7 | 0.203 | 0.358 (339/946) |
| 0.5 | 0.576 (325/564) | 26.3 | 0.164 | 0.39 (325/834) |
| 0.6 | 0.557 (314/564) | 21.8 | 0.131 | 0.427 (314/736) |
| 0.7 | 0.525 (296/564) | 17.2 | 0.114 | 0.46 (296/644) |
| 0.8 | 0.48 (271/564) | 12.8 | 0.0991 | 0.503 (271/539) |
| 0.9 | 0.36 (203/564) | 7.05 | 0.0646 | 0.556 (203/365) |
| 0.95 | 0.239 (135/564) | 2.46 | 0.03 | 0.668 (135/202) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.457 (single models: 0.378).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.612 (115/188) | 355 | 1.78 | 0.0526 (115/2187) |
| 0.05 | 0.729 (137/188) | 138 | 0.829 | 0.141 (137/969) |
| 0.1 | 0.761 (143/188) | 92.3 | 0.581 | 0.203 (143/706) |
| 0.2 | 0.739 (139/188) | 60.7 | 0.383 | 0.27 (139/515) |
| 0.3 | 0.729 (137/188) | 37.5 | 0.27 | 0.357 (137/384) |
| 0.4 | 0.644 (121/188) | 22.2 | 0.171 | 0.446 (121/271) |
| 0.5 | 0.58 (109/188) | 15.5 | 0.126 | 0.5 (109/218) |
| 0.6 | 0.489 (92/188) | 11.2 | 0.0991 | 0.52 (92/177) |
| 0.7 | 0.394 (74/188) | 7.65 | 0.0541 | 0.583 (74/127) |
| 0.8 | 0.314 (59/188) | 3.82 | 0.0315 | 0.678 (59/87) |
| 0.9 | 0.239 (45/188) | 1.53 | 0.018 | 0.789 (45/57) |
| 0.95 | 0.138 (26/188) | 0 | 0.0045 | 0.929 (26/28) |

## Distilled students

One student per seed and fold, trained on the same captures as the seed models. Its target is 0.7 × the mean probability of the fold's 3 seed models (computed on the same augmented windows) + 0.3 × the label. Each student is a single network, as the receiver runs it: compare it with the seed models' pooled results and operating points above, and with the seed ensemble it imitates.

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.319 (180/564) | 3.48 over 3.92 h (11.8 h summed over seeds) | 0.44 ± 0.0771 | 1.64 |

Seed spread: models of the same fold differ by 0.0513 in fall recall, 0.793 false alarms per hour and 0.0525 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

Operating points of the students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.603 (340/564) | 356 | 1.78 | 0.0517 (340/6579) |
| 0.05 | 0.745 (420/564) | 130 | 0.812 | 0.151 (420/2786) |
| 0.1 | 0.736 (415/564) | 73.2 | 0.524 | 0.229 (415/1815) |
| 0.2 | 0.699 (394/564) | 42.7 | 0.315 | 0.321 (394/1226) |
| 0.3 | 0.67 (378/564) | 29 | 0.228 | 0.396 (378/955) |
| 0.4 | 0.631 (356/564) | 20.6 | 0.162 | 0.461 (356/773) |
| 0.5 | 0.574 (324/564) | 14.4 | 0.119 | 0.51 (324/635) |
| 0.6 | 0.493 (278/564) | 9.69 | 0.0946 | 0.547 (278/508) |
| 0.7 | 0.404 (228/564) | 5.78 | 0.0721 | 0.591 (228/386) |
| 0.8 | 0.319 (180/564) | 3.48 | 0.045 | 0.667 (180/270) |
| 0.9 | 0.197 (111/564) | 1.27 | 0.018 | 0.75 (111/148) |
| 0.95 | 0.101 (57/564) | 0.595 | 0.003 | 0.826 (57/69) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.532 (75/141) | 350 | 1.75 | 0.043 (75/1744) |
| 0.05 | 0.652 (92/141) | 131 | 0.575 | 0.128 (92/718) |
| 0.1 | 0.652 (92/141) | 76.3 | 0.308 | 0.199 (92/462) |
| 0.2 | 0.624 (88/141) | 51.3 | 0.15 | 0.263 (88/335) |
| 0.3 | 0.638 (90/141) | 40.6 | 0.117 | 0.311 (90/289) |
| 0.4 | 0.624 (88/141) | 33.8 | 0.1 | 0.346 (88/254) |
| 0.5 | 0.631 (89/141) | 28.3 | 0.075 | 0.387 (89/230) |
| 0.6 | 0.638 (90/141) | 24.2 | 0.0667 | 0.427 (90/211) |
| 0.7 | 0.638 (90/141) | 20 | 0.0583 | 0.474 (90/190) |
| 0.8 | 0.61 (86/141) | 16.2 | 0.0583 | 0.518 (86/166) |
| 0.9 | 0.553 (78/141) | 9.33 | 0.05 | 0.609 (78/128) |
| 0.95 | 0.454 (64/141) | 3.29 | 0.00833 | 0.762 (64/84) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.511 (24/47) | 353 | 1.75 | 0.041 (24/585) |
| 0.05 | 0.702 (33/47) | 137 | 0.6 | 0.131 (33/252) |
| 0.1 | 0.723 (34/47) | 84.8 | 0.325 | 0.195 (34/174) |
| 0.2 | 0.723 (34/47) | 59.3 | 0.2 | 0.262 (34/130) |
| 0.3 | 0.66 (31/47) | 39.5 | 0.15 | 0.31 (31/100) |
| 0.4 | 0.617 (29/47) | 28 | 0.1 | 0.382 (29/76) |
| 0.5 | 0.617 (29/47) | 18.9 | 0.025 | 0.492 (29/59) |
| 0.6 | 0.617 (29/47) | 14.8 | 0.025 | 0.547 (29/53) |
| 0.7 | 0.553 (26/47) | 9.88 | 0.025 | 0.619 (26/42) |
| 0.8 | 0.532 (25/47) | 5.77 | 0 | 0.735 (25/34) |
| 0.9 | 0.468 (22/47) | 1.65 | 0 | 0.846 (22/26) |
| 0.95 | 0.34 (16/47) | 0 | 0 | 0.941 (16/17) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.504 (71/141) | 354 | 1.75 | 0.0404 (71/1758) |
| 0.05 | 0.674 (95/141) | 118 | 0.583 | 0.14 (95/680) |
| 0.1 | 0.667 (94/141) | 65.9 | 0.242 | 0.224 (94/420) |
| 0.2 | 0.652 (92/141) | 41.7 | 0.142 | 0.308 (92/299) |
| 0.3 | 0.652 (92/141) | 30.2 | 0.0917 | 0.388 (92/237) |
| 0.4 | 0.66 (93/141) | 22 | 0.0667 | 0.472 (93/197) |
| 0.5 | 0.61 (86/141) | 16.5 | 0.0583 | 0.515 (86/167) |
| 0.6 | 0.56 (79/141) | 13.2 | 0.05 | 0.545 (79/145) |
| 0.7 | 0.504 (71/141) | 8.51 | 0.025 | 0.602 (71/118) |
| 0.8 | 0.468 (66/141) | 5.22 | 0.0167 | 0.702 (66/94) |
| 0.9 | 0.369 (52/141) | 1.65 | 0.00833 | 0.825 (52/63) |
| 0.95 | 0.277 (39/141) | 0.824 | 0.00833 | 0.886 (39/44) |

### cozinha_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.572 (79/138) | 350 | 2 | 0.0453 (79/1745) |
| 0.05 | 0.833 (115/138) | 181 | 0.919 | 0.13 (115/884) |
| 0.1 | 0.804 (111/138) | 116 | 0.581 | 0.184 (111/602) |
| 0.2 | 0.783 (108/138) | 76 | 0.319 | 0.262 (108/412) |
| 0.3 | 0.739 (102/138) | 54.6 | 0.229 | 0.317 (102/322) |
| 0.4 | 0.688 (95/138) | 40.4 | 0.171 | 0.363 (95/262) |
| 0.5 | 0.659 (91/138) | 31.5 | 0.114 | 0.416 (91/219) |
| 0.6 | 0.623 (86/138) | 24.2 | 0.0905 | 0.46 (86/187) |
| 0.7 | 0.601 (83/138) | 18.7 | 0.0857 | 0.506 (83/164) |
| 0.8 | 0.551 (76/138) | 13.1 | 0.0714 | 0.551 (76/138) |
| 0.9 | 0.406 (56/138) | 7.26 | 0.0476 | 0.622 (56/90) |
| 0.95 | 0.217 (30/138) | 2.77 | 0.0238 | 0.698 (30/43) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.543 (25/46) | 356 | 2 | 0.0426 (25/587) |
| 0.05 | 0.87 (40/46) | 200 | 0.957 | 0.124 (40/322) |
| 0.1 | 0.826 (38/46) | 137 | 0.657 | 0.166 (38/229) |
| 0.2 | 0.761 (35/46) | 81.9 | 0.386 | 0.233 (35/150) |
| 0.3 | 0.804 (37/46) | 46.7 | 0.243 | 0.356 (37/104) |
| 0.4 | 0.761 (35/46) | 24.9 | 0.129 | 0.5 (35/70) |
| 0.5 | 0.739 (34/46) | 16.6 | 0.0714 | 0.596 (34/57) |
| 0.6 | 0.609 (28/46) | 11.4 | 0.0571 | 0.622 (28/45) |
| 0.7 | 0.5 (23/46) | 8.3 | 0.0429 | 0.657 (23/35) |
| 0.8 | 0.37 (17/46) | 4.15 | 0.0286 | 0.708 (17/24) |
| 0.9 | 0.283 (13/46) | 2.07 | 0.0143 | 0.812 (13/16) |
| 0.95 | 0.109 (5/46) | 0 | 0 | 1 (5/5) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.514 (71/138) | 355 | 2 | 0.0403 (71/1760) |
| 0.05 | 0.884 (122/138) | 182 | 0.914 | 0.136 (122/894) |
| 0.1 | 0.848 (117/138) | 101 | 0.576 | 0.21 (117/558) |
| 0.2 | 0.79 (109/138) | 53.9 | 0.314 | 0.318 (109/343) |
| 0.3 | 0.768 (106/138) | 33.9 | 0.205 | 0.416 (106/255) |
| 0.4 | 0.696 (96/138) | 22.5 | 0.129 | 0.495 (96/194) |
| 0.5 | 0.667 (92/138) | 15.2 | 0.0905 | 0.575 (92/160) |
| 0.6 | 0.594 (82/138) | 8.64 | 0.0714 | 0.651 (82/126) |
| 0.7 | 0.5 (69/138) | 4.49 | 0.0571 | 0.711 (69/97) |
| 0.8 | 0.37 (51/138) | 1.38 | 0.0238 | 0.81 (51/63) |
| 0.9 | 0.21 (29/138) | 0.691 | 0.00476 | 0.906 (29/32) |
| 0.95 | 0.0725 (10/138) | 0.346 | 0 | 0.909 (10/11) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (69/147) | 355 | 1.66 | 0.0305 (69/2264) |
| 0.05 | 0.653 (96/147) | 95.2 | 0.759 | 0.12 (96/802) |
| 0.1 | 0.735 (108/147) | 61.2 | 0.542 | 0.189 (108/571) |
| 0.2 | 0.694 (102/147) | 41.7 | 0.399 | 0.239 (102/426) |
| 0.3 | 0.68 (100/147) | 31.9 | 0.318 | 0.285 (100/351) |
| 0.4 | 0.66 (97/147) | 27.3 | 0.259 | 0.317 (97/306) |
| 0.5 | 0.612 (90/147) | 24.2 | 0.226 | 0.327 (90/275) |
| 0.6 | 0.585 (86/147) | 20.8 | 0.179 | 0.357 (86/241) |
| 0.7 | 0.517 (76/147) | 15.9 | 0.152 | 0.376 (76/202) |
| 0.8 | 0.449 (66/147) | 11.3 | 0.131 | 0.41 (66/161) |
| 0.9 | 0.265 (39/147) | 5.92 | 0.0804 | 0.415 (39/94) |
| 0.95 | 0.156 (23/147) | 1.8 | 0.0417 | 0.511 (23/45) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (23/49) | 356 | 1.66 | 0.0304 (23/757) |
| 0.05 | 0.653 (32/49) | 109 | 0.83 | 0.108 (32/297) |
| 0.1 | 0.878 (43/49) | 76.4 | 0.625 | 0.189 (43/227) |
| 0.2 | 0.857 (42/49) | 54.8 | 0.446 | 0.241 (42/174) |
| 0.3 | 0.857 (42/49) | 35.5 | 0.33 | 0.323 (42/130) |
| 0.4 | 0.735 (36/49) | 18.5 | 0.223 | 0.4 (36/90) |
| 0.5 | 0.592 (29/49) | 13.9 | 0.196 | 0.397 (29/73) |
| 0.6 | 0.408 (20/49) | 10.8 | 0.152 | 0.364 (20/55) |
| 0.7 | 0.286 (14/49) | 6.94 | 0.0714 | 0.4 (14/35) |
| 0.8 | 0.224 (11/49) | 2.31 | 0.0446 | 0.55 (11/20) |
| 0.9 | 0.143 (7/49) | 0.772 | 0.0268 | 0.636 (7/11) |
| 0.95 | 0.0612 (3/49) | 0 | 0.00893 | 0.75 (3/4) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (69/147) | 359 | 1.66 | 0.0303 (69/2279) |
| 0.05 | 0.694 (102/147) | 113 | 0.83 | 0.113 (102/902) |
| 0.1 | 0.789 (116/147) | 68.7 | 0.592 | 0.185 (116/627) |
| 0.2 | 0.796 (117/147) | 40.9 | 0.378 | 0.272 (117/430) |
| 0.3 | 0.748 (110/147) | 28.5 | 0.292 | 0.325 (110/338) |
| 0.4 | 0.707 (104/147) | 20.3 | 0.217 | 0.388 (104/268) |
| 0.5 | 0.605 (89/147) | 13.9 | 0.158 | 0.43 (89/207) |
| 0.6 | 0.469 (69/147) | 8.49 | 0.125 | 0.451 (69/153) |
| 0.7 | 0.333 (49/147) | 4.63 | 0.0982 | 0.471 (49/104) |
| 0.8 | 0.231 (34/147) | 3.34 | 0.0685 | 0.479 (34/71) |
| 0.9 | 0.116 (17/147) | 1.29 | 0.0298 | 0.515 (17/33) |
| 0.95 | 0.0272 (4/147) | 0.514 | 0.00298 | 0.5 (4/8) |

### sala_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.928 (128/138) | 345 | n/a | 0.167 (128/768) |
| 0.05 | 0.681 (94/138) | 83.2 | n/a | 0.329 (94/286) |
| 0.1 | 0.594 (82/138) | 43.8 | n/a | 0.406 (82/202) |
| 0.2 | 0.514 (71/138) | 28.2 | n/a | 0.461 (71/154) |
| 0.3 | 0.449 (62/138) | 23 | n/a | 0.456 (62/136) |
| 0.4 | 0.428 (59/138) | 20.1 | n/a | 0.476 (59/124) |
| 0.5 | 0.399 (55/138) | 16.3 | n/a | 0.5 (55/110) |
| 0.6 | 0.377 (52/138) | 12.6 | n/a | 0.536 (52/97) |
| 0.7 | 0.341 (47/138) | 9.66 | n/a | 0.534 (47/88) |
| 0.8 | 0.312 (43/138) | 7.43 | n/a | 0.581 (43/74) |
| 0.9 | 0.217 (30/138) | 3.71 | n/a | 0.566 (30/53) |
| 0.95 | 0.13 (18/138) | 1.49 | n/a | 0.6 (18/30) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.935 (43/46) | 350 | n/a | 0.167 (43/258) |
| 0.05 | 0.696 (32/46) | 89.2 | n/a | 0.327 (32/98) |
| 0.1 | 0.609 (28/46) | 62.4 | n/a | 0.368 (28/76) |
| 0.2 | 0.609 (28/46) | 35.7 | n/a | 0.459 (28/61) |
| 0.3 | 0.587 (27/46) | 17.8 | n/a | 0.54 (27/50) |
| 0.4 | 0.457 (21/46) | 11.1 | n/a | 0.6 (21/35) |
| 0.5 | 0.37 (17/46) | 8.92 | n/a | 0.586 (17/29) |
| 0.6 | 0.326 (15/46) | 2.23 | n/a | 0.625 (15/24) |
| 0.7 | 0.239 (11/46) | 2.23 | n/a | 0.733 (11/15) |
| 0.8 | 0.13 (6/46) | 2.23 | n/a | 0.667 (6/9) |
| 0.9 | 0.0652 (3/46) | 2.23 | n/a | 0.75 (3/4) |
| 0.95 | 0.0435 (2/46) | 0 | n/a | 1 (2/2) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.935 (129/138) | 356 | n/a | 0.165 (129/782) |
| 0.05 | 0.732 (101/138) | 95.8 | n/a | 0.326 (101/310) |
| 0.1 | 0.638 (88/138) | 46.1 | n/a | 0.419 (88/210) |
| 0.2 | 0.551 (76/138) | 26.7 | n/a | 0.494 (76/154) |
| 0.3 | 0.507 (70/138) | 16.3 | n/a | 0.56 (70/125) |
| 0.4 | 0.457 (63/138) | 13.4 | n/a | 0.553 (63/114) |
| 0.5 | 0.413 (57/138) | 8.92 | n/a | 0.564 (57/101) |
| 0.6 | 0.348 (48/138) | 5.94 | n/a | 0.571 (48/84) |
| 0.7 | 0.283 (39/138) | 4.46 | n/a | 0.582 (39/67) |
| 0.8 | 0.21 (29/138) | 3.71 | n/a | 0.69 (29/42) |
| 0.9 | 0.0942 (13/138) | 1.49 | n/a | 0.65 (13/20) |
| 0.95 | 0.029 (4/138) | 0.743 | n/a | 0.667 (4/6) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 19 | 3/3 | 7.8 ×3, 26.9, 38.1 ×2, 42.1, 48.8, 80.6 ×3, 96.1 ×2, 118.4, 134.5 ×2, 142.6, 152.7 ×2 |
| `test220_20261122_152816_571072` | random | sala_hugo | 16 | 3/3 | 39.7, 50.7 ×3, 154.5 ×2, 172.6, 196.1, 197.3, 289.1 ×2, 354.3 ×2, 384.8, 418.9, 539.1 |
| `test403_20261201_123149_651536` | random | cozinha_mateus | 14 | 3/3 | 14.0, 23.8 ×2, 38.2 ×3, 72.8, 93.9, 339.2, 370.6, 392.5 ×2, 512.0, 573.4 |
| `test227_20261124_183834_557085` | random | academy_3 | 13 | 3/3 | 32.5 ×2, 49.0, 148.6, 212.9, 270.7 ×2, 315.9, 398.0, 415.3 ×2, 456.3, 559.5 |
| `test402_20261201_121354_007415` | random | cozinha_mateus | 13 | 3/3 | 205.3, 209.6, 250.9 ×3, 285.7 ×3, 296.5, 311.2 ×2, 353.8, 615.4 |
| `test277_20261125_165552_470082` | chores | academy_3 | 11 | 3/3 | 16.4, 21.7, 32.9 ×3, 60.5, 65.1, 77.3, 85.5, 107.8, 115.5 |
| `test405_20261201_133601_171580` | random | cozinha_mateus | 9 | 3/3 | 262.4, 284.5, 329.2 ×2, 349.3, 407.6, 417.7 ×3 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 8 | 3/3 | 11.0 ×2, 13.5, 74.7, 109.0, 118.1, 209.8 ×2 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 7 | 3/3 | 78.1, 99.2 ×2, 109.0, 118.6, 121.5, 136.6 |
| `test582_20261201_193318_728012` | standing | sala_rodrigo | 7 | 3/3 | 40.9, 72.2 ×2, 74.2, 109.3, 122.0 ×2 |
| `test110_20261121_194050_742591` | lie_down_fast | sala_hugo | 5 | 3/3 | 7.7 ×3, 18.1 ×2 |
| `test226_20261124_183126_155659` | random | academy_3 | 5 | 2/3 | 5.3 ×2, 66.3, 260.2, 284.5 |
| `test271_20261125_164846_826550` | fall_recovered | academy_3 | 5 | 3/3 | 7.1 ×2, 26.9 ×3 |
| `test207_20261122_124504_680940` | random | sala_hugo | 4 | 3/3 | 54.5, 206.8 ×2, 216.1 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 4 | 2/3 | 8.0, 50.7 ×2, 174.3 |
| `test230_20261124_190919_746289` | walking | academy_3 | 4 | 2/3 | 56.2, 81.4, 127.5, 145.7 |
| `test111_20261121_194125_145389` | lie_down_fast | sala_hugo | 3 | 3/3 | 5.7 ×2, 7.0 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 3 | 3/3 | 7.3 ×3 |
| `test129_20261122_103708_215117` | sit_abrupt | sala_hugo | 3 | 3/3 | 7.5 ×2, 9.2 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 3 | 2/3 | 87.5 ×2, 99.7 |

73 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test220_20261122_152816_571072` | random | sala_hugo | 6 | 172.6, 236.2, 289.0, 293.1, 297.9 ×2, 305.6, 356.9 ×2, 373.3 |
| `test228_20261124_185154_299126` | random | academy_3 | 4 | 17.8, 390.5, 443.6, 494.0, 767.3 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 3 | 11.3, 13.5, 16.6, 82.6 |
| `test224_20261122_172340_777847` | random | sala_hugo | 3 | 58.9, 298.1 ×2, 595.7 |
| `test207_20261122_124504_680940` | random | sala_hugo | 3 | 21.5 ×2, 206.7 |
| `test229_20261124_190609_733316` | random | academy_3 | 2 | 54.5, 66.8, 109.0 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 2 | 92.9, 160.1 |
| `test227_20261124_183834_557085` | random | academy_3 | 2 | 212.9, 272.7 |
| `test278_20261125_165916_864906` | chores | academy_3 | 2 | 66.5, 125.6 |
| `test405_20261201_133601_171580` | random | cozinha_mateus | 1 | 407.8, 409.5 |
| `test436_20261201_143828_437719` | sit_abrupt | cozinha_mateus | 2 | 7.3 ×2 |
| `test477_20261201_152110_802749` | walking | cozinha_mateus | 2 | 181.7, 538.9 |
| `test580_20261201_191841_067420` | walking | sala_rodrigo | 2 | 32.5, 99.4 |
| `test110_20261121_194050_742591` | lie_down_fast | sala_hugo | 1 | 17.8 |
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 1 | 15.4 |
| `test130_20261122_103749_737270` | sit_abrupt | sala_hugo | 1 | 5.1 |
| `test131_20261122_103824_511540` | sit_abrupt | sala_hugo | 1 | 15.2 |
| `test143_20261122_104723_622966` | stumble_recovered | sala_hugo | 1 | 9.7 |
| `test184_20261122_113814_559825` | door_pass | sala_hugo | 1 | 10.6 |
| `test189_20261122_114659_570054` | jump_stomp_clap | sala_hugo | 1 | 10.6 |

13 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.605 (23/38) | 15.3 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 6, 'pet': 1, 'random': 11, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 0} | 0.333 | n/a |
| fold 1/5 | 1 | 0.8 | 0.526 (20/38) | 8.92 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 2, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 6, 'pet': 0, 'random': 7, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.412 | n/a |
| fold 1/5 | 2 | 0.8 | 0.5 (19/38) | 11.5 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 2, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'pet': 0, 'random': 9, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.375 | n/a |
| fold 2/5 | 0 | 0.8 | 0.459 (17/37) | 3.85 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 1, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 2, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 1} | 0.458 | n/a |
| fold 2/5 | 1 | 0.8 | 0.324 (12/37) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.358 | n/a |
| fold 2/5 | 2 | 0.8 | 0.405 (15/37) | 1.28 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.408 | n/a |
| fold 3/5 | 0 | 0.8 | 0.541 (20/37) | 26.7 | {'bend_pickup': 0, 'chores': 14, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 4, 'sedentary_activity': 1, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.337 | n/a |
| fold 3/5 | 1 | 0.8 | 0.432 (16/37) | 21.6 | {'bend_pickup': 0, 'chores': 9, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 4} | 0.35 | n/a |
| fold 3/5 | 2 | 0.8 | 0.541 (20/37) | 14 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.413 | n/a |
| fold 4/5 | 0 | 0.8 | 0.5 (19/38) | 20.4 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 6, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 4, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 4} | 0.396 | n/a |
| fold 4/5 | 1 | 0.8 | 0.5 (19/38) | 31.8 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 15, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 2, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 4} | 0.375 | n/a |
| fold 4/5 | 2 | 0.8 | 0.395 (15/38) | 14 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 6, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 1, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.385 | n/a |
| fold 5/5 | 0 | 0.8 | 0.5 (19/38) | 7.64 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 2, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 5, 'sit_abrupt': 0, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.34 | n/a |
| fold 5/5 | 1 | 0.8 | 0.447 (17/38) | 6.36 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 2, 'fall_forward': 1, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 3} | 0.343 | n/a |
| fold 5/5 | 2 | 0.8 | 0.526 (20/38) | 8.91 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 4, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 6, 'sit_abrupt': 1, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.39 | n/a |
| fold 1/5 | 1000 (student) | 0.8 | 0.395 (15/38) | 6.37 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 3, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.452 | n/a |
| fold 1/5 | 1001 (student) | 0.8 | 0.395 (15/38) | 7.64 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 1, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'pet': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.281 | n/a |
| fold 1/5 | 1002 (student) | 0.8 | 0.5 (19/38) | 6.37 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'pet': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.387 | n/a |
| fold 2/5 | 1000 (student) | 0.8 | 0.27 (10/37) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.524 | n/a |
| fold 2/5 | 1001 (student) | 0.8 | 0.351 (13/37) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.414 | n/a |
| fold 2/5 | 1002 (student) | 0.8 | 0.243 (9/37) | 1.28 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.434 | n/a |
| fold 3/5 | 1000 (student) | 0.8 | 0.378 (14/37) | 2.54 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.507 | n/a |
| fold 3/5 | 1001 (student) | 0.8 | 0.297 (11/37) | 2.54 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.474 | n/a |
| fold 3/5 | 1002 (student) | 0.8 | 0.351 (13/37) | 1.27 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.536 | n/a |
| fold 4/5 | 1000 (student) | 0.8 | 0.316 (12/38) | 10.2 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 5, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 1, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.493 | n/a |
| fold 4/5 | 1001 (student) | 0.8 | 0.184 (7/38) | 5.09 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 3, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 1, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.336 | n/a |
| fold 4/5 | 1002 (student) | 0.8 | 0.368 (14/38) | 8.91 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 4, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 1, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 2} | 0.319 | n/a |
| fold 5/5 | 1000 (student) | 0.8 | 0.211 (8/38) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.505 | n/a |
| fold 5/5 | 1001 (student) | 0.8 | 0.211 (8/38) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.423 | n/a |
| fold 5/5 | 1002 (student) | 0.8 | 0.316 (12/38) | 0 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.513 | n/a |
