# Training run `20261205_235053_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 655 captures, 218 fall events
- Rooms: sala_hugo, academy_3, cozinha_mateus, sala_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 4.94 ms; train throughput: 1.64e+04 windows/s
- Augmentation: time stretch 0.2; gain sigma / noise 0.7 / 0.2
- Distillation: each fold also trains one student per seed on the mean probability of its 3 seed models (teacher share 0.7); the final model is a student

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.755 (494/654) | 4.96 over 4.7 h (14.1 h summed over seeds) | 0.77 ± 0.0571 | 1.24 |

Seed spread: models of the same fold differ by 0.0357 in fall recall, 0.838 false alarms per hour and 0.0294 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.361 (236/654) | 355 | 1.87 | 0.0275 (236/8580) |
| 0.05 | 0.905 (592/654) | 110 | 0.776 | 0.182 (592/3246) |
| 0.1 | 0.916 (599/654) | 60.5 | 0.529 | 0.276 (599/2172) |
| 0.2 | 0.901 (589/654) | 33.3 | 0.35 | 0.385 (589/1530) |
| 0.3 | 0.879 (575/654) | 24.8 | 0.275 | 0.444 (575/1296) |
| 0.4 | 0.867 (567/654) | 18.4 | 0.229 | 0.499 (567/1137) |
| 0.5 | 0.853 (558/654) | 14.4 | 0.196 | 0.545 (558/1024) |
| 0.6 | 0.827 (541/654) | 10.7 | 0.171 | 0.588 (541/920) |
| 0.7 | 0.798 (522/654) | 8.79 | 0.147 | 0.622 (522/839) |
| 0.8 | 0.755 (494/654) | 4.96 | 0.103 | 0.709 (494/697) |
| 0.9 | 0.656 (429/654) | 2.06 | 0.058 | 0.805 (429/533) |
| 0.95 | 0.537 (351/654) | 0.496 | 0.0239 | 0.9 (351/390) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.814 (single models: 0.77).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.349 (76/218) | 357 | 1.87 | 0.0265 (76/2872) |
| 0.05 | 0.904 (197/218) | 116 | 0.803 | 0.175 (197/1128) |
| 0.1 | 0.931 (203/218) | 63.2 | 0.56 | 0.267 (203/760) |
| 0.2 | 0.927 (202/218) | 35.3 | 0.384 | 0.373 (202/542) |
| 0.3 | 0.899 (196/218) | 22.5 | 0.299 | 0.45 (196/436) |
| 0.4 | 0.89 (194/218) | 15.5 | 0.21 | 0.54 (194/359) |
| 0.5 | 0.853 (186/218) | 9.79 | 0.169 | 0.608 (186/306) |
| 0.6 | 0.821 (179/218) | 6.81 | 0.118 | 0.678 (179/264) |
| 0.7 | 0.771 (168/218) | 3.83 | 0.0946 | 0.747 (168/225) |
| 0.8 | 0.72 (157/218) | 2.34 | 0.0614 | 0.809 (157/194) |
| 0.9 | 0.601 (131/218) | 0.638 | 0.0281 | 0.897 (131/146) |
| 0.95 | 0.44 (96/218) | 0.213 | 0.0102 | 0.95 (96/101) |

## Distilled students

One student per seed and fold, trained on the same captures as the seed models. Its target is 0.7 × the mean probability of the fold's 3 seed models (computed on the same augmented windows) + 0.3 × the label. Each student is a single network, as the receiver runs it: compare it with the seed models' pooled results and operating points above, and with the seed ensemble it imitates.

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.659 (431/654) | 1.49 over 4.7 h (14.1 h summed over seeds) | 0.824 ± 0.0483 | 1.35 |

Seed spread: models of the same fold differ by 0.0365 in fall recall, 1.12 false alarms per hour and 0.0225 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

Operating points of the students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.327 (214/654) | 358 | 1.88 | 0.0248 (214/8631) |
| 0.05 | 0.879 (575/654) | 105 | 0.831 | 0.176 (575/3263) |
| 0.1 | 0.936 (612/654) | 50.1 | 0.54 | 0.298 (612/2052) |
| 0.2 | 0.945 (618/654) | 24.8 | 0.327 | 0.441 (618/1401) |
| 0.3 | 0.904 (591/654) | 15.1 | 0.236 | 0.532 (591/1110) |
| 0.4 | 0.873 (571/654) | 10.6 | 0.176 | 0.602 (571/949) |
| 0.5 | 0.849 (555/654) | 7.59 | 0.137 | 0.661 (555/840) |
| 0.6 | 0.806 (527/654) | 5.53 | 0.106 | 0.709 (527/743) |
| 0.7 | 0.748 (489/654) | 3.83 | 0.0801 | 0.756 (489/647) |
| 0.8 | 0.659 (431/654) | 1.49 | 0.0529 | 0.829 (431/520) |
| 0.9 | 0.534 (349/654) | 0.425 | 0.023 | 0.909 (349/384) |
| 0.95 | 0.367 (240/654) | 0.142 | 0.00512 | 0.964 (240/249) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.405 (79/195) | 354 | 1.89 | 0.0346 (79/2282) |
| 0.05 | 0.841 (164/195) | 133 | 0.656 | 0.173 (164/949) |
| 0.1 | 0.877 (171/195) | 75.8 | 0.412 | 0.273 (171/626) |
| 0.2 | 0.882 (172/195) | 48.4 | 0.245 | 0.371 (172/464) |
| 0.3 | 0.887 (173/195) | 39.6 | 0.194 | 0.422 (173/410) |
| 0.4 | 0.882 (172/195) | 29.9 | 0.173 | 0.475 (172/362) |
| 0.5 | 0.862 (168/195) | 24.5 | 0.153 | 0.515 (168/326) |
| 0.6 | 0.831 (162/195) | 18.5 | 0.129 | 0.562 (162/288) |
| 0.7 | 0.805 (157/195) | 15.6 | 0.109 | 0.599 (157/262) |
| 0.8 | 0.749 (146/195) | 8.07 | 0.068 | 0.716 (146/204) |
| 0.9 | 0.677 (132/195) | 4.17 | 0.0374 | 0.81 (132/163) |
| 0.95 | 0.595 (116/195) | 1.04 | 0.017 | 0.913 (116/127) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.4 (26/65) | 355 | 1.9 | 0.0341 (26/763) |
| 0.05 | 0.862 (56/65) | 137 | 0.704 | 0.171 (56/328) |
| 0.1 | 0.892 (58/65) | 78.1 | 0.418 | 0.266 (58/218) |
| 0.2 | 0.908 (59/65) | 53.1 | 0.296 | 0.347 (59/170) |
| 0.3 | 0.923 (60/65) | 37.5 | 0.204 | 0.438 (60/137) |
| 0.4 | 0.938 (61/65) | 28.1 | 0.153 | 0.517 (61/118) |
| 0.5 | 0.862 (56/65) | 17.2 | 0.133 | 0.583 (56/96) |
| 0.6 | 0.8 (52/65) | 11.7 | 0.0816 | 0.658 (52/79) |
| 0.7 | 0.754 (49/65) | 8.59 | 0.051 | 0.731 (49/67) |
| 0.8 | 0.708 (46/65) | 6.25 | 0.0408 | 0.767 (46/60) |
| 0.9 | 0.646 (42/65) | 0.781 | 0 | 0.955 (42/44) |
| 0.95 | 0.477 (31/65) | 0.781 | 0 | 0.969 (31/32) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.385 (75/195) | 356 | 1.9 | 0.0327 (75/2292) |
| 0.05 | 0.805 (157/195) | 123 | 0.731 | 0.168 (157/935) |
| 0.1 | 0.887 (173/195) | 64.6 | 0.418 | 0.293 (173/590) |
| 0.2 | 0.913 (178/195) | 39.1 | 0.248 | 0.418 (178/426) |
| 0.3 | 0.913 (178/195) | 27.3 | 0.16 | 0.519 (178/343) |
| 0.4 | 0.882 (172/195) | 18.5 | 0.0986 | 0.608 (172/283) |
| 0.5 | 0.862 (168/195) | 14.6 | 0.0748 | 0.659 (168/255) |
| 0.6 | 0.836 (163/195) | 11.2 | 0.0544 | 0.712 (163/229) |
| 0.7 | 0.785 (153/195) | 8.07 | 0.0476 | 0.761 (153/201) |
| 0.8 | 0.682 (133/195) | 3.39 | 0.034 | 0.842 (133/158) |
| 0.9 | 0.595 (116/195) | 1.04 | 0.0034 | 0.959 (116/121) |
| 0.95 | 0.446 (87/195) | 0.521 | 0 | 0.978 (87/89) |

### cozinha_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.526 (82/156) | 351 | 2 | 0.0364 (82/2252) |
| 0.05 | 0.974 (152/156) | 130 | 0.857 | 0.165 (152/924) |
| 0.1 | 0.917 (143/156) | 72.4 | 0.638 | 0.231 (143/619) |
| 0.2 | 0.859 (134/156) | 36 | 0.462 | 0.324 (134/414) |
| 0.3 | 0.801 (125/156) | 23.7 | 0.358 | 0.381 (125/328) |
| 0.4 | 0.782 (122/156) | 18.2 | 0.301 | 0.428 (122/285) |
| 0.5 | 0.763 (119/156) | 13.8 | 0.244 | 0.478 (119/249) |
| 0.6 | 0.731 (114/156) | 9.9 | 0.219 | 0.521 (114/219) |
| 0.7 | 0.686 (107/156) | 8.08 | 0.194 | 0.543 (107/197) |
| 0.8 | 0.641 (100/156) | 4.95 | 0.14 | 0.621 (100/161) |
| 0.9 | 0.532 (83/156) | 1.56 | 0.0717 | 0.755 (83/110) |
| 0.95 | 0.372 (58/156) | 0 | 0.0323 | 0.853 (58/68) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.481 (25/52) | 356 | 1.99 | 0.0331 (25/756) |
| 0.05 | 0.981 (51/52) | 145 | 0.903 | 0.154 (51/331) |
| 0.1 | 0.962 (50/52) | 78.2 | 0.72 | 0.222 (50/225) |
| 0.2 | 0.904 (47/52) | 36 | 0.516 | 0.322 (47/146) |
| 0.3 | 0.808 (42/52) | 20.3 | 0.376 | 0.389 (42/108) |
| 0.4 | 0.788 (41/52) | 11.7 | 0.237 | 0.512 (41/80) |
| 0.5 | 0.731 (38/52) | 9.38 | 0.204 | 0.535 (38/71) |
| 0.6 | 0.731 (38/52) | 7.82 | 0.172 | 0.576 (38/66) |
| 0.7 | 0.673 (35/52) | 2.35 | 0.129 | 0.7 (35/50) |
| 0.8 | 0.596 (31/52) | 0.782 | 0.0968 | 0.756 (31/41) |
| 0.9 | 0.442 (23/52) | 0 | 0.043 | 0.852 (23/27) |
| 0.95 | 0.231 (12/52) | 0 | 0.0215 | 0.857 (12/14) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.455 (71/156) | 356 | 2 | 0.0312 (71/2272) |
| 0.05 | 0.962 (150/156) | 134 | 0.932 | 0.155 (150/966) |
| 0.1 | 0.968 (151/156) | 59.7 | 0.667 | 0.258 (151/586) |
| 0.2 | 0.929 (145/156) | 24.8 | 0.452 | 0.384 (145/378) |
| 0.3 | 0.827 (129/156) | 13.8 | 0.341 | 0.449 (129/287) |
| 0.4 | 0.788 (123/156) | 11.2 | 0.272 | 0.496 (123/248) |
| 0.5 | 0.756 (118/156) | 7.3 | 0.211 | 0.565 (118/209) |
| 0.6 | 0.679 (106/156) | 5.21 | 0.165 | 0.602 (106/176) |
| 0.7 | 0.615 (96/156) | 2.61 | 0.118 | 0.676 (96/142) |
| 0.8 | 0.494 (77/156) | 1.3 | 0.0645 | 0.748 (77/103) |
| 0.9 | 0.34 (53/156) | 0 | 0.0251 | 0.869 (53/61) |
| 0.95 | 0.141 (22/156) | 0 | 0.00717 | 0.917 (22/24) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.299 (43/144) | 358 | 1.66 | 0.0183 (43/2355) |
| 0.05 | 1 (144/144) | 86.6 | 0.765 | 0.185 (144/778) |
| 0.1 | 0.993 (143/144) | 40.9 | 0.524 | 0.288 (143/496) |
| 0.2 | 0.979 (141/144) | 18.6 | 0.402 | 0.397 (141/355) |
| 0.3 | 0.972 (140/144) | 13.3 | 0.348 | 0.447 (140/313) |
| 0.4 | 0.951 (137/144) | 8.71 | 0.28 | 0.511 (137/268) |
| 0.5 | 0.931 (134/144) | 7.5 | 0.262 | 0.53 (134/253) |
| 0.6 | 0.917 (132/144) | 5.81 | 0.226 | 0.569 (132/232) |
| 0.7 | 0.882 (127/144) | 4.11 | 0.193 | 0.608 (127/209) |
| 0.8 | 0.84 (121/144) | 2.42 | 0.143 | 0.676 (121/179) |
| 0.9 | 0.66 (95/144) | 1.45 | 0.0833 | 0.736 (95/129) |
| 0.95 | 0.451 (65/144) | 0.484 | 0.0357 | 0.823 (65/79) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.312 (15/48) | 359 | 1.66 | 0.0191 (15/786) |
| 0.05 | 1 (48/48) | 90.7 | 0.759 | 0.181 (48/265) |
| 0.1 | 1 (48/48) | 42.1 | 0.545 | 0.281 (48/171) |
| 0.2 | 1 (48/48) | 18.1 | 0.42 | 0.397 (48/121) |
| 0.3 | 0.979 (47/48) | 10.9 | 0.375 | 0.452 (47/104) |
| 0.4 | 0.958 (46/48) | 7.98 | 0.304 | 0.505 (46/91) |
| 0.5 | 0.938 (45/48) | 3.63 | 0.25 | 0.577 (45/78) |
| 0.6 | 0.917 (44/48) | 2.9 | 0.17 | 0.657 (44/67) |
| 0.7 | 0.875 (42/48) | 2.18 | 0.161 | 0.667 (42/63) |
| 0.8 | 0.833 (40/48) | 1.45 | 0.0893 | 0.769 (40/52) |
| 0.9 | 0.625 (30/48) | 1.45 | 0.0625 | 0.769 (30/39) |
| 0.95 | 0.396 (19/48) | 0 | 0.0179 | 0.905 (19/21) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.306 (44/144) | 359 | 1.66 | 0.0186 (44/2361) |
| 0.05 | 1 (144/144) | 79.6 | 0.798 | 0.189 (144/761) |
| 0.1 | 1 (144/144) | 32.7 | 0.509 | 0.315 (144/457) |
| 0.2 | 1 (144/144) | 13.8 | 0.369 | 0.439 (144/328) |
| 0.3 | 0.958 (138/144) | 7.02 | 0.286 | 0.525 (138/263) |
| 0.4 | 0.944 (136/144) | 5.56 | 0.226 | 0.579 (136/235) |
| 0.5 | 0.931 (134/144) | 4.35 | 0.182 | 0.629 (134/213) |
| 0.6 | 0.896 (129/144) | 3.14 | 0.143 | 0.679 (129/190) |
| 0.7 | 0.819 (118/144) | 2.66 | 0.113 | 0.707 (118/167) |
| 0.8 | 0.757 (109/144) | 0.726 | 0.0774 | 0.79 (109/138) |
| 0.9 | 0.556 (80/144) | 0.484 | 0.0446 | 0.825 (80/97) |
| 0.95 | 0.299 (43/144) | 0 | 0.0119 | 0.915 (43/47) |

### sala_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.201 (32/159) | 356 | 1.98 | 0.0189 (32/1691) |
| 0.05 | 0.83 (132/159) | 77.2 | 0.837 | 0.222 (132/595) |
| 0.1 | 0.893 (142/159) | 50.2 | 0.549 | 0.329 (142/431) |
| 0.2 | 0.893 (142/159) | 29.7 | 0.284 | 0.478 (142/297) |
| 0.3 | 0.862 (137/159) | 22.7 | 0.186 | 0.559 (137/245) |
| 0.4 | 0.855 (136/159) | 17 | 0.152 | 0.613 (136/222) |
| 0.5 | 0.862 (137/159) | 10.9 | 0.11 | 0.699 (137/196) |
| 0.6 | 0.836 (133/159) | 7.86 | 0.0947 | 0.735 (133/181) |
| 0.7 | 0.824 (131/159) | 6.98 | 0.0795 | 0.766 (131/171) |
| 0.8 | 0.799 (127/159) | 4.36 | 0.053 | 0.83 (127/153) |
| 0.9 | 0.748 (119/159) | 0.436 | 0.0341 | 0.908 (119/131) |
| 0.95 | 0.704 (112/159) | 0.436 | 0.00758 | 0.966 (112/116) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.189 (10/53) | 357 | 2 | 0.0176 (10/567) |
| 0.05 | 0.792 (42/53) | 79.9 | 0.864 | 0.206 (42/204) |
| 0.1 | 0.887 (47/53) | 51.1 | 0.568 | 0.322 (47/146) |
| 0.2 | 0.906 (48/53) | 35.4 | 0.295 | 0.457 (48/105) |
| 0.3 | 0.887 (47/53) | 22.3 | 0.227 | 0.54 (47/87) |
| 0.4 | 0.868 (46/53) | 14.4 | 0.125 | 0.657 (46/70) |
| 0.5 | 0.887 (47/53) | 9.17 | 0.0682 | 0.77 (47/61) |
| 0.6 | 0.849 (45/53) | 3.93 | 0.0341 | 0.865 (45/52) |
| 0.7 | 0.792 (42/53) | 1.31 | 0.0227 | 0.933 (42/45) |
| 0.8 | 0.755 (40/53) | 0 | 0.0114 | 0.976 (40/41) |
| 0.9 | 0.679 (36/53) | 0 | 0 | 1 (36/36) |
| 0.95 | 0.642 (34/53) | 0 | 0 | 1 (34/34) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.151 (24/159) | 360 | 2 | 0.0141 (24/1706) |
| 0.05 | 0.78 (124/159) | 73.8 | 0.879 | 0.206 (124/601) |
| 0.1 | 0.906 (144/159) | 41.5 | 0.58 | 0.344 (144/419) |
| 0.2 | 0.95 (151/159) | 20.9 | 0.231 | 0.561 (151/269) |
| 0.3 | 0.918 (146/159) | 11.3 | 0.148 | 0.673 (146/217) |
| 0.4 | 0.881 (140/159) | 5.67 | 0.0985 | 0.765 (140/183) |
| 0.5 | 0.849 (135/159) | 2.18 | 0.072 | 0.828 (135/163) |
| 0.6 | 0.811 (129/159) | 0.873 | 0.053 | 0.872 (129/148) |
| 0.7 | 0.767 (122/159) | 0.873 | 0.0341 | 0.891 (122/137) |
| 0.8 | 0.704 (112/159) | 0 | 0.0303 | 0.926 (112/121) |
| 0.9 | 0.629 (100/159) | 0 | 0.0152 | 0.952 (100/105) |
| 0.95 | 0.553 (88/159) | 0 | 0 | 0.989 (88/89) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 15 | 3/3 | 19.4 ×2, 26.2, 32.5, 41.8, 67.3, 79.5 ×3, 95.8, 119.1 ×2, 134.5 ×2, 142.6 |
| `test403_20261201_123149_651536` | random | cozinha_mateus | 8 | 3/3 | 8.5, 24.1, 38.9, 94.1, 365.1, 370.6, 380.7, 529.3 |
| `test581_20261201_192539_385554` | walking | sala_rodrigo | 7 | 3/3 | 55.5, 81.9, 190.4, 203.6 ×2, 245.3, 255.4 |
| `test224_20261122_172340_777847` | random | sala_hugo | 6 | 3/3 | 534.9 ×3, 740.8 ×3 |
| `test227_20261124_183834_557085` | random | academy_3 | 6 | 3/3 | 38.5 ×2, 514.7 ×2, 586.6, 605.1 |
| `test110_20261121_194050_742591` | lie_down_fast | sala_hugo | 5 | 3/3 | 8.1 ×3, 17.9 ×2 |
| `test277_20261125_165552_470082` | chores | academy_3 | 4 | 3/3 | 9.7 ×2, 32.3 ×2 |
| `test423_20261201_141859_264270` | lie_down_fast | cozinha_mateus | 4 | 3/3 | 9.1 ×2, 10.4, 19.3 |
| `test787_20261202_153319_044692` | empty_adjacent_activity | cozinha_mateus | 4 | 3/3 | 20.7, 137.8 ×3 |
| `test111_20261121_194125_145389` | lie_down_fast | sala_hugo | 3 | 3/3 | 5.7 ×3 |
| `test115_20261121_194342_030383` | lie_down_fast | sala_hugo | 3 | 3/3 | 9.5 ×3 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 3 | 3/3 | 7.5 ×3 |
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 3 | 3/3 | 8.0 ×2, 15.4 |
| `test125_20261121_195147_494134` | sit_abrupt | sala_hugo | 3 | 3/3 | 6.9 ×3 |
| `test151_20261122_105651_611559` | crouch_kneel | sala_hugo | 3 | 3/3 | 6.8, 8.5 ×2 |
| `test175_20261122_113159_274478` | door_slam | sala_hugo | 3 | 3/3 | 6.8 ×2, 8.0 |
| `test220_20261122_152816_571072` | random | sala_hugo | 3 | 3/3 | 289.0, 293.3 ×2 |
| `test228_20261124_185154_299126` | random | academy_3 | 3 | 3/3 | 128.5 ×2, 135.7 |
| `test273_20261125_165030_245756` | fall_recovered | academy_3 | 3 | 3/3 | 27.2 ×3 |
| `test292_20261125_175350_836907` | lie_down_fast | academy_3 | 3 | 3/3 | 9.7 ×3 |

77 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test220_20261122_152816_571072` | random | sala_hugo | 5 | 289.0 ×4, 293.1, 297.7 ×2, 353.6, 373.3 |
| `test423_20261201_141859_264270` | lie_down_fast | cozinha_mateus | 5 | 11.8 ×5, 15.4, 19.9 ×2 |
| `test182_20261122_113712_515637` | door_pass | sala_hugo | 4 | 5.1 ×4, 14.7 ×3 |
| `test207_20261122_124504_680940` | random | sala_hugo | 5 | 153.2 ×2, 206.3 ×4, 226.4 |
| `test227_20261124_183834_557085` | random | academy_3 | 5 | 38.3 ×2, 50.9, 81.2, 311.1, 514.6, 524.5 |
| `test114_20261121_194311_446702` | lie_down_fast | sala_hugo | 6 | 15.1 ×6 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 5 | 70.9 ×2, 73.3 ×3, 74.5 |
| `test402_20261201_121354_007415` | random | cozinha_mateus | 3 | 191.6, 516.8, 582.8, 711.4 ×2, 777.0 |
| `test403_20261201_123149_651536` | random | cozinha_mateus | 5 | 23.6, 72.3, 77.6, 201.7, 410.9, 579.4 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 5 | 12.6 ×5 |
| `test125_20261121_195147_494134` | sit_abrupt | sala_hugo | 5 | 12.1 ×5 |
| `test277_20261125_165552_470082` | chores | academy_3 | 4 | 9.7, 32.9, 38.5 ×2, 42.5 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 5 | 10.9 ×5 |
| `test787_20261202_153319_044692` | empty_adjacent_activity | cozinha_mateus | 4 | 23.5 ×3, 138.0 ×2 |
| `test229_20261124_190609_733316` | random | academy_3 | 4 | 25.0 ×3, 108.1 |
| `test754_20261202_191938_465005` | door_pass | academy_3 | 4 | 14.0 ×4 |
| `test115_20261121_194342_030383` | lie_down_fast | sala_hugo | 3 | 12.3, 14.6 ×2 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 2 | 16.4, 127.0, 140.0 |
| `test769_20261202_152005_889974` | door_pass | cozinha_mateus | 3 | 8.3 ×3 |
| `test112_20261121_194156_282662` | lie_down_fast | sala_hugo | 2 | 13.6 ×2 |

56 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.773 (34/44) | 2.14 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.776 | n/a |
| fold 1/5 | 1 | 0.8 | 0.795 (35/44) | 3.21 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 3, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.718 | n/a |
| fold 1/5 | 2 | 0.8 | 0.636 (28/44) | 2.14 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 3, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 0} | 0.648 | n/a |
| fold 2/5 | 0 | 0.8 | 0.727 (32/44) | 3.2 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.795 | n/a |
| fold 2/5 | 1 | 0.8 | 0.727 (32/44) | 3.2 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.844 | n/a |
| fold 2/5 | 2 | 0.8 | 0.659 (29/44) | 5.33 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 4} | 0.791 | n/a |
| fold 3/5 | 0 | 0.8 | 0.721 (31/43) | 3.19 | {'bend_pickup': 1, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 2, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.726 | n/a |
| fold 3/5 | 1 | 0.8 | 0.744 (32/43) | 3.19 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 2, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.773 | n/a |
| fold 3/5 | 2 | 0.8 | 0.721 (31/43) | 3.19 | {'bend_pickup': 1, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 1} | 0.759 | n/a |
| fold 4/5 | 0 | 0.8 | 0.814 (35/43) | 3.18 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 1, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.847 | n/a |
| fold 4/5 | 1 | 0.8 | 0.884 (38/43) | 3.18 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 2, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.86 | n/a |
| fold 4/5 | 2 | 0.8 | 0.814 (35/43) | 2.12 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.81 | n/a |
| fold 5/5 | 0 | 0.8 | 0.795 (35/44) | 14.9 | {'bend_pickup': 2, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 2, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'lying': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 2, 'standing': 1, 'stumble_recovered': 0, 'vigorous': 0} | 0.704 | n/a |
| fold 5/5 | 1 | 0.8 | 0.795 (35/44) | 9.55 | {'bend_pickup': 1, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 2, 'lie_down_fast': 3, 'lying': 0, 'random': 2, 'sedentary_activity': 1, 'sit_abrupt': 2, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.774 | n/a |
| fold 5/5 | 2 | 0.8 | 0.727 (32/44) | 12.7 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.719 | n/a |
| fold 1/5 | 1000 (student) | 0.8 | 0.5 (22/44) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.824 | n/a |
| fold 1/5 | 1001 (student) | 0.8 | 0.545 (24/44) | 1.07 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.795 | n/a |
| fold 1/5 | 1002 (student) | 0.8 | 0.455 (20/44) | 1.07 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.737 | n/a |
| fold 2/5 | 1000 (student) | 0.8 | 0.705 (31/44) | 0 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.878 | n/a |
| fold 2/5 | 1001 (student) | 0.8 | 0.682 (30/44) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.89 | n/a |
| fold 2/5 | 1002 (student) | 0.8 | 0.682 (30/44) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.896 | n/a |
| fold 3/5 | 1000 (student) | 0.8 | 0.605 (26/43) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.83 | n/a |
| fold 3/5 | 1001 (student) | 0.8 | 0.512 (22/43) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.765 | n/a |
| fold 3/5 | 1002 (student) | 0.8 | 0.674 (29/43) | 3.19 | {'bend_pickup': 1, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.745 | n/a |
| fold 4/5 | 1000 (student) | 0.8 | 0.791 (34/43) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.843 | n/a |
| fold 4/5 | 1001 (student) | 0.8 | 0.698 (30/43) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.865 | n/a |
| fold 4/5 | 1002 (student) | 0.8 | 0.767 (33/43) | 0 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.845 | n/a |
| fold 5/5 | 1000 (student) | 0.8 | 0.75 (33/44) | 10.6 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 2, 'lie_down_fast': 3, 'lying': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 1, 'stumble_recovered': 0, 'vigorous': 0} | 0.805 | n/a |
| fold 5/5 | 1001 (student) | 0.8 | 0.727 (32/44) | 2.12 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.846 | n/a |
| fold 5/5 | 1002 (student) | 0.8 | 0.795 (35/44) | 4.25 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.793 | n/a |
