# Training run `20261203_211423_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 656 captures, 219 fall events
- Rooms: sala_hugo, academy_3, cozinha_mateus, sala_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 4.78 ms; train throughput: 1.57e+04 windows/s
- Distillation: each fold also trains one student per seed on the mean probability of its 3 seed models (teacher share 0.7); the final model is a student

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.677 (445/657) | 7.51 over 4.62 h (13.9 h summed over seeds) | 0.615 ± 0.0689 | 1.45 |

Seed spread: models of the same fold differ by 0.0483 in fall recall, 1.59 false alarms per hour and 0.049 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.461 (303/657) | 350 | 1.87 | 0.0359 (303/8430) |
| 0.05 | 0.823 (541/657) | 101 | 0.668 | 0.182 (541/2968) |
| 0.1 | 0.831 (546/657) | 64.7 | 0.439 | 0.26 (546/2100) |
| 0.2 | 0.816 (536/657) | 41 | 0.318 | 0.341 (536/1571) |
| 0.3 | 0.788 (518/657) | 29.4 | 0.251 | 0.402 (518/1289) |
| 0.4 | 0.773 (508/657) | 22.4 | 0.208 | 0.452 (508/1125) |
| 0.5 | 0.756 (497/657) | 17.1 | 0.174 | 0.501 (497/992) |
| 0.6 | 0.74 (486/657) | 13.7 | 0.151 | 0.541 (486/899) |
| 0.7 | 0.715 (470/657) | 10.5 | 0.124 | 0.589 (470/798) |
| 0.8 | 0.677 (445/657) | 7.51 | 0.103 | 0.64 (445/695) |
| 0.9 | 0.583 (383/657) | 4.4 | 0.0639 | 0.719 (383/533) |
| 0.95 | 0.434 (285/657) | 2.09 | 0.0384 | 0.779 (285/366) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.694 (single models: 0.615).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.457 (100/219) | 354 | 1.88 | 0.0353 (100/2831) |
| 0.05 | 0.817 (179/219) | 111 | 0.726 | 0.168 (179/1068) |
| 0.1 | 0.872 (191/219) | 74.9 | 0.527 | 0.24 (191/797) |
| 0.2 | 0.858 (188/219) | 43.7 | 0.373 | 0.328 (188/574) |
| 0.3 | 0.849 (186/219) | 26.4 | 0.253 | 0.429 (186/434) |
| 0.4 | 0.826 (181/219) | 15.4 | 0.174 | 0.534 (181/339) |
| 0.5 | 0.795 (174/219) | 10.2 | 0.133 | 0.604 (174/288) |
| 0.6 | 0.753 (165/219) | 6.5 | 0.107 | 0.673 (165/245) |
| 0.7 | 0.621 (136/219) | 4.33 | 0.0691 | 0.723 (136/188) |
| 0.8 | 0.548 (120/219) | 2.38 | 0.0486 | 0.779 (120/154) |
| 0.9 | 0.452 (99/219) | 0.65 | 0.0307 | 0.861 (99/115) |
| 0.95 | 0.347 (76/219) | 0.217 | 0.00512 | 0.962 (76/79) |

## Distilled students

One student per seed and fold, trained on the same captures as the seed models. Its target is 0.7 × the mean probability of the fold's 3 seed models (computed on the same augmented windows) + 0.3 × the label. Each student is a single network, as the receiver runs it: compare it with the seed models' pooled results and operating points above, and with the seed ensemble it imitates.

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.559 (367/657) | 4.11 over 4.62 h (13.9 h summed over seeds) | 0.659 ± 0.0798 | 1.43 |

Seed spread: models of the same fold differ by 0.0511 in fall recall, 2.03 false alarms per hour and 0.036 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

Operating points of the students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.406 (267/657) | 355 | 1.88 | 0.0314 (267/8503) |
| 0.05 | 0.813 (534/657) | 118 | 0.759 | 0.16 (534/3343) |
| 0.1 | 0.852 (560/657) | 70.2 | 0.509 | 0.244 (560/2291) |
| 0.2 | 0.857 (563/657) | 38.6 | 0.311 | 0.363 (563/1553) |
| 0.3 | 0.834 (548/657) | 25 | 0.237 | 0.445 (548/1231) |
| 0.4 | 0.791 (520/657) | 18.5 | 0.184 | 0.501 (520/1038) |
| 0.5 | 0.755 (496/657) | 13.2 | 0.146 | 0.562 (496/882) |
| 0.6 | 0.723 (475/657) | 9.45 | 0.118 | 0.621 (475/765) |
| 0.7 | 0.656 (431/657) | 6.64 | 0.0904 | 0.668 (431/645) |
| 0.8 | 0.559 (367/657) | 4.11 | 0.0597 | 0.73 (367/503) |
| 0.9 | 0.409 (269/657) | 1.59 | 0.0281 | 0.82 (269/328) |
| 0.95 | 0.271 (178/657) | 0.866 | 0.00767 | 0.894 (178/199) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.477 (93/195) | 350 | 1.88 | 0.0411 (93/2262) |
| 0.05 | 0.831 (162/195) | 116 | 0.548 | 0.195 (162/832) |
| 0.1 | 0.826 (161/195) | 71.9 | 0.337 | 0.279 (161/577) |
| 0.2 | 0.821 (160/195) | 46.4 | 0.238 | 0.366 (160/437) |
| 0.3 | 0.785 (153/195) | 34.1 | 0.18 | 0.421 (153/363) |
| 0.4 | 0.764 (149/195) | 26 | 0.15 | 0.469 (149/318) |
| 0.5 | 0.769 (150/195) | 20.3 | 0.129 | 0.517 (150/290) |
| 0.6 | 0.744 (145/195) | 16.9 | 0.102 | 0.553 (145/262) |
| 0.7 | 0.728 (142/195) | 13.5 | 0.0884 | 0.599 (142/237) |
| 0.8 | 0.728 (142/195) | 11.2 | 0.0748 | 0.645 (142/220) |
| 0.9 | 0.662 (129/195) | 8.07 | 0.051 | 0.697 (129/185) |
| 0.95 | 0.559 (109/195) | 4.17 | 0.034 | 0.779 (109/140) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.462 (30/65) | 353 | 1.9 | 0.0395 (30/760) |
| 0.05 | 0.8 (52/65) | 127 | 0.612 | 0.174 (52/299) |
| 0.1 | 0.846 (55/65) | 88.3 | 0.449 | 0.242 (55/227) |
| 0.2 | 0.785 (51/65) | 51.6 | 0.296 | 0.319 (51/160) |
| 0.3 | 0.815 (53/65) | 29.7 | 0.204 | 0.434 (53/122) |
| 0.4 | 0.831 (54/65) | 16.4 | 0.112 | 0.581 (54/93) |
| 0.5 | 0.815 (53/65) | 13.3 | 0.0918 | 0.616 (53/86) |
| 0.6 | 0.815 (53/65) | 9.37 | 0.0714 | 0.697 (53/76) |
| 0.7 | 0.692 (45/65) | 6.25 | 0.0306 | 0.776 (45/58) |
| 0.8 | 0.646 (42/65) | 3.12 | 0.0204 | 0.84 (42/50) |
| 0.9 | 0.569 (37/65) | 2.34 | 0.0102 | 0.881 (37/42) |
| 0.95 | 0.508 (33/65) | 0.781 | 0 | 0.971 (33/34) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.405 (79/195) | 355 | 1.9 | 0.0345 (79/2288) |
| 0.05 | 0.79 (154/195) | 131 | 0.619 | 0.167 (154/922) |
| 0.1 | 0.795 (155/195) | 71.1 | 0.412 | 0.257 (155/602) |
| 0.2 | 0.836 (163/195) | 41.7 | 0.211 | 0.394 (163/414) |
| 0.3 | 0.826 (161/195) | 27.9 | 0.153 | 0.482 (161/334) |
| 0.4 | 0.795 (155/195) | 23.2 | 0.105 | 0.527 (155/294) |
| 0.5 | 0.754 (147/195) | 16.7 | 0.0816 | 0.588 (147/250) |
| 0.6 | 0.728 (142/195) | 12 | 0.0748 | 0.637 (142/223) |
| 0.7 | 0.677 (132/195) | 10.2 | 0.051 | 0.677 (132/195) |
| 0.8 | 0.621 (121/195) | 7.29 | 0.0306 | 0.752 (121/161) |
| 0.9 | 0.513 (100/195) | 3.65 | 0.0204 | 0.82 (100/122) |
| 0.95 | 0.364 (71/195) | 2.34 | 0.0102 | 0.855 (71/83) |

### cozinha_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.59 (92/156) | 343 | 2 | 0.0414 (92/2222) |
| 0.05 | 0.923 (144/156) | 117 | 0.767 | 0.169 (144/850) |
| 0.1 | 0.872 (136/156) | 75.6 | 0.523 | 0.228 (136/596) |
| 0.2 | 0.795 (124/156) | 45.3 | 0.38 | 0.295 (124/420) |
| 0.3 | 0.724 (113/156) | 31.5 | 0.305 | 0.345 (113/328) |
| 0.4 | 0.724 (113/156) | 20.8 | 0.254 | 0.414 (113/273) |
| 0.5 | 0.679 (106/156) | 14.9 | 0.201 | 0.467 (106/227) |
| 0.6 | 0.66 (103/156) | 11.2 | 0.179 | 0.507 (103/203) |
| 0.7 | 0.615 (96/156) | 5.99 | 0.143 | 0.578 (96/166) |
| 0.8 | 0.532 (83/156) | 3.91 | 0.111 | 0.624 (83/133) |
| 0.9 | 0.417 (65/156) | 2.35 | 0.0681 | 0.699 (65/93) |
| 0.95 | 0.237 (37/156) | 1.04 | 0.0251 | 0.771 (37/48) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.615 (32/52) | 348 | 2 | 0.0428 (32/747) |
| 0.05 | 0.981 (51/52) | 130 | 0.828 | 0.166 (51/308) |
| 0.1 | 0.981 (51/52) | 81.3 | 0.591 | 0.233 (51/219) |
| 0.2 | 0.923 (48/52) | 48.5 | 0.462 | 0.304 (48/158) |
| 0.3 | 0.846 (44/52) | 26.6 | 0.301 | 0.4 (44/110) |
| 0.4 | 0.769 (40/52) | 11.7 | 0.215 | 0.513 (40/78) |
| 0.5 | 0.731 (38/52) | 7.04 | 0.161 | 0.594 (38/64) |
| 0.6 | 0.635 (33/52) | 2.35 | 0.129 | 0.673 (33/49) |
| 0.7 | 0.423 (22/52) | 0.782 | 0.0645 | 0.733 (22/30) |
| 0.8 | 0.288 (15/52) | 0.782 | 0.0215 | 0.833 (15/18) |
| 0.9 | 0.212 (11/52) | 0 | 0.0215 | 0.846 (11/13) |
| 0.95 | 0.135 (7/52) | 0 | 0.0108 | 0.875 (7/8) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.538 (84/156) | 349 | 2 | 0.0374 (84/2245) |
| 0.05 | 0.987 (154/156) | 145 | 0.871 | 0.154 (154/999) |
| 0.1 | 0.91 (142/156) | 88.6 | 0.631 | 0.207 (142/685) |
| 0.2 | 0.84 (131/156) | 44.8 | 0.409 | 0.303 (131/433) |
| 0.3 | 0.795 (124/156) | 24.8 | 0.308 | 0.396 (124/313) |
| 0.4 | 0.718 (112/156) | 15.1 | 0.244 | 0.461 (112/243) |
| 0.5 | 0.667 (104/156) | 9.38 | 0.179 | 0.539 (104/193) |
| 0.6 | 0.622 (97/156) | 6.78 | 0.125 | 0.614 (97/158) |
| 0.7 | 0.558 (87/156) | 4.69 | 0.0896 | 0.669 (87/130) |
| 0.8 | 0.423 (66/156) | 2.35 | 0.0609 | 0.717 (66/92) |
| 0.9 | 0.244 (38/156) | 1.04 | 0.0287 | 0.76 (38/50) |
| 0.95 | 0.0897 (14/156) | 0.521 | 0.0108 | 0.737 (14/19) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.497 (73/147) | 357 | 1.66 | 0.0321 (73/2272) |
| 0.05 | 0.789 (116/147) | 93.9 | 0.771 | 0.144 (116/804) |
| 0.1 | 0.803 (118/147) | 63 | 0.58 | 0.197 (118/599) |
| 0.2 | 0.83 (122/147) | 42.7 | 0.449 | 0.263 (122/463) |
| 0.3 | 0.816 (120/147) | 31.9 | 0.366 | 0.313 (120/383) |
| 0.4 | 0.782 (115/147) | 26.7 | 0.318 | 0.34 (115/338) |
| 0.5 | 0.755 (111/147) | 20.8 | 0.274 | 0.38 (111/292) |
| 0.6 | 0.728 (107/147) | 16.5 | 0.241 | 0.415 (107/258) |
| 0.7 | 0.673 (99/147) | 14.7 | 0.205 | 0.429 (99/231) |
| 0.8 | 0.605 (89/147) | 9.52 | 0.179 | 0.471 (89/189) |
| 0.9 | 0.442 (65/147) | 4.12 | 0.104 | 0.556 (65/117) |
| 0.95 | 0.238 (35/147) | 1.54 | 0.0774 | 0.522 (35/67) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.49 (24/49) | 358 | 1.66 | 0.0316 (24/759) |
| 0.05 | 0.796 (39/49) | 98 | 0.839 | 0.138 (39/283) |
| 0.1 | 0.878 (43/49) | 73.3 | 0.661 | 0.189 (43/228) |
| 0.2 | 0.918 (45/49) | 42.4 | 0.509 | 0.271 (45/166) |
| 0.3 | 0.878 (43/49) | 31.6 | 0.366 | 0.328 (43/131) |
| 0.4 | 0.857 (42/49) | 21.6 | 0.295 | 0.393 (42/107) |
| 0.5 | 0.755 (37/49) | 14.7 | 0.232 | 0.435 (37/85) |
| 0.6 | 0.694 (34/49) | 10.8 | 0.188 | 0.486 (34/70) |
| 0.7 | 0.571 (28/49) | 7.72 | 0.152 | 0.509 (28/55) |
| 0.8 | 0.469 (23/49) | 4.63 | 0.125 | 0.523 (23/44) |
| 0.9 | 0.306 (15/49) | 0 | 0.0714 | 0.652 (15/23) |
| 0.95 | 0.122 (6/49) | 0 | 0.00893 | 0.857 (6/7) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.497 (73/147) | 359 | 1.66 | 0.032 (73/2279) |
| 0.05 | 0.776 (114/147) | 102 | 0.854 | 0.131 (114/870) |
| 0.1 | 0.864 (127/147) | 68.9 | 0.646 | 0.192 (127/660) |
| 0.2 | 0.898 (132/147) | 39.9 | 0.47 | 0.278 (132/474) |
| 0.3 | 0.878 (129/147) | 28.8 | 0.375 | 0.333 (129/387) |
| 0.4 | 0.823 (121/147) | 21.9 | 0.31 | 0.373 (121/324) |
| 0.5 | 0.789 (116/147) | 15.9 | 0.259 | 0.426 (116/272) |
| 0.6 | 0.728 (107/147) | 11.6 | 0.217 | 0.469 (107/228) |
| 0.7 | 0.612 (90/147) | 6.17 | 0.179 | 0.506 (90/178) |
| 0.8 | 0.429 (63/147) | 2.83 | 0.116 | 0.538 (63/117) |
| 0.9 | 0.184 (27/147) | 0.514 | 0.0476 | 0.574 (27/47) |
| 0.95 | 0.0544 (8/147) | 0.257 | 0.00893 | 0.667 (8/12) |

### sala_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.283 (45/159) | 349 | 1.98 | 0.0269 (45/1674) |
| 0.05 | 0.748 (119/159) | 62 | 0.564 | 0.247 (119/482) |
| 0.1 | 0.824 (131/159) | 37.1 | 0.284 | 0.399 (131/328) |
| 0.2 | 0.818 (130/159) | 21.8 | 0.174 | 0.518 (130/251) |
| 0.3 | 0.83 (132/159) | 13.5 | 0.129 | 0.614 (132/215) |
| 0.4 | 0.824 (131/159) | 11.8 | 0.0833 | 0.668 (131/196) |
| 0.5 | 0.818 (130/159) | 9.17 | 0.0682 | 0.71 (130/183) |
| 0.6 | 0.824 (131/159) | 7.86 | 0.0606 | 0.744 (131/176) |
| 0.7 | 0.836 (133/159) | 5.67 | 0.0417 | 0.811 (133/164) |
| 0.8 | 0.824 (131/159) | 3.93 | 0.0303 | 0.856 (131/153) |
| 0.9 | 0.78 (124/159) | 2.18 | 0.0227 | 0.899 (124/138) |
| 0.95 | 0.654 (104/159) | 1.31 | 0.00758 | 0.937 (104/111) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.264 (14/53) | 356 | 2 | 0.0248 (14/565) |
| 0.05 | 0.698 (37/53) | 75.9 | 0.602 | 0.208 (37/178) |
| 0.1 | 0.792 (42/53) | 44.5 | 0.375 | 0.341 (42/123) |
| 0.2 | 0.83 (44/53) | 24.9 | 0.193 | 0.489 (44/90) |
| 0.3 | 0.868 (46/53) | 11.8 | 0.114 | 0.648 (46/71) |
| 0.4 | 0.849 (45/53) | 9.17 | 0.0455 | 0.738 (45/61) |
| 0.5 | 0.868 (46/53) | 2.62 | 0.0227 | 0.868 (46/53) |
| 0.6 | 0.849 (45/53) | 1.31 | 0.0227 | 0.9 (45/50) |
| 0.7 | 0.774 (41/53) | 1.31 | 0.0114 | 0.911 (41/45) |
| 0.8 | 0.755 (40/53) | 0 | 0.0114 | 0.952 (40/42) |
| 0.9 | 0.679 (36/53) | 0 | 0.0114 | 0.973 (36/37) |
| 0.95 | 0.566 (30/53) | 0 | 0 | 1 (30/30) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.195 (31/159) | 356 | 1.99 | 0.0183 (31/1691) |
| 0.05 | 0.704 (112/159) | 79 | 0.674 | 0.203 (112/552) |
| 0.1 | 0.855 (136/159) | 40.2 | 0.314 | 0.395 (136/344) |
| 0.2 | 0.862 (137/159) | 20.9 | 0.117 | 0.591 (137/232) |
| 0.3 | 0.843 (134/159) | 14 | 0.0795 | 0.68 (134/197) |
| 0.4 | 0.83 (132/159) | 10.5 | 0.0492 | 0.746 (132/177) |
| 0.5 | 0.811 (129/159) | 9.17 | 0.0379 | 0.772 (129/167) |
| 0.6 | 0.811 (129/159) | 6.11 | 0.0341 | 0.827 (129/156) |
| 0.7 | 0.767 (122/159) | 4.8 | 0.0227 | 0.859 (122/142) |
| 0.8 | 0.736 (117/159) | 3.93 | 0.0189 | 0.88 (117/133) |
| 0.9 | 0.654 (104/159) | 0.873 | 0.0114 | 0.954 (104/109) |
| 0.95 | 0.535 (85/159) | 0 | 0 | 1 (85/85) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 20 | 3/3 | 7.9 ×2, 19.0, 25.9 ×2, 38.0, 42.1, 48.5, 80.3 ×2, 92.2, 95.6 ×2, 122.9, 125.3 ×2, 134.0, 135.4 ×2, 152.7 |
| `test220_20261122_152816_571072` | random | sala_hugo | 12 | 3/3 | 16.4, 39.8 ×2, 172.3 ×2, 228.6 ×3, 289.3, 291.2, 354.1, 384.8 |
| `test227_20261124_183834_557085` | random | academy_3 | 9 | 3/3 | 33.9, 50.9, 213.2, 247.7, 271.0, 515.1, 522.1 ×2, 569.3 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 7 | 3/3 | 10.4 ×3, 108.1, 138.3, 209.7 ×2 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 6 | 3/3 | 20.2, 51.4, 82.5 ×2, 165.5 ×2 |
| `test228_20261124_185154_299126` | random | academy_3 | 6 | 2/3 | 5.3, 128.5, 378.5, 505.9 ×2, 574.4 |
| `test405_20261201_133601_171580` | random | cozinha_mateus | 6 | 3/3 | 107.6, 257.6, 263.3, 270.5, 417.4 ×2 |
| `test581_20261201_192539_385554` | walking | sala_rodrigo | 6 | 2/3 | 82.4, 95.8, 204.3, 216.3, 245.1, 256.4 |
| `test110_20261121_194050_742591` | lie_down_fast | sala_hugo | 5 | 3/3 | 7.7 ×3, 17.9 ×2 |
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 5 | 3/3 | 7.2 ×3, 16.6, 18.1 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 5 | 3/3 | 78.1, 143.1, 157.7, 160.0 ×2 |
| `test277_20261125_165552_470082` | chores | academy_3 | 5 | 3/3 | 21.9, 32.3 ×2, 68.5 ×2 |
| `test224_20261122_172340_777847` | random | sala_hugo | 4 | 3/3 | 56.7 ×2, 358.9, 698.7 |
| `test271_20261125_164846_826550` | fall_recovered | academy_3 | 4 | 3/3 | 6.8, 26.9 ×3 |
| `test273_20261125_165030_245756` | fall_recovered | academy_3 | 4 | 3/3 | 5.3, 27.3 ×3 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 3 | 3/3 | 7.1 ×3 |
| `test125_20261121_195147_494134` | sit_abrupt | sala_hugo | 3 | 3/3 | 6.5 ×3 |
| `test131_20261122_103824_511540` | sit_abrupt | sala_hugo | 3 | 2/3 | 6.9 ×2, 16.9 |
| `test139_20261122_104453_541386` | stumble_recovered | sala_hugo | 3 | 3/3 | 7.1 ×3 |
| `test146_20261122_105345_111747` | crouch_kneel | sala_hugo | 3 | 3/3 | 6.9 ×3 |

86 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 4 | 7.7, 15.4 ×3 |
| `test228_20261124_185154_299126` | random | academy_3 | 3 | 129.8 ×2, 275.8, 427.5 |
| `test220_20261122_152816_571072` | random | sala_hugo | 2 | 172.4, 356.9 ×2 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 3 | 107.6, 128.5, 140.2 |
| `test765_20261202_151824_614691` | door_pass | cozinha_mateus | 3 | 15.3 ×3 |
| `test115_20261121_194342_030383` | lie_down_fast | sala_hugo | 2 | 11.6 ×2 |
| `test128_20261122_103638_238998` | sit_abrupt | sala_hugo | 1 | 7.5, 10.1 |
| `test130_20261122_103749_737270` | sit_abrupt | sala_hugo | 2 | 5.1, 17.6 |
| `test189_20261122_114659_570054` | jump_stomp_clap | sala_hugo | 2 | 20.0 ×2 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 2 | 78.3, 86.2 |
| `test230_20261124_190919_746289` | walking | academy_3 | 2 | 48.3, 235.3 |
| `test402_20261201_121354_007415` | random | cozinha_mateus | 2 | 142.9, 501.7 |
| `test423_20261201_141859_264270` | lie_down_fast | cozinha_mateus | 2 | 11.8, 19.7 |
| `test431_20261201_142529_681466` | lie_down_fast | cozinha_mateus | 2 | 7.1 ×2 |
| `test113_20261121_194226_505006` | lie_down_fast | sala_hugo | 1 | 14.0 |
| `test114_20261121_194311_446702` | lie_down_fast | sala_hugo | 1 | 15.4 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 1 | 12.1 |
| `test123_20261121_194954_372417` | sit_abrupt | sala_hugo | 1 | 8.5 |
| `test129_20261122_103708_215117` | sit_abrupt | sala_hugo | 1 | 9.7 |
| `test143_20261122_104723_622966` | stumble_recovered | sala_hugo | 1 | 7.7 |

16 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.628 (27/43) | 8.64 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 1, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 3} | 0.491 | n/a |
| fold 1/5 | 1 | 0.8 | 0.744 (32/43) | 7.56 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 1, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 3} | 0.62 | n/a |
| fold 1/5 | 2 | 0.8 | 0.674 (29/43) | 8.64 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 2, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 5} | 0.542 | n/a |
| fold 2/5 | 0 | 0.8 | 0.795 (35/44) | 8.69 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.668 | n/a |
| fold 2/5 | 1 | 0.8 | 0.636 (28/44) | 15.2 | {'bend_pickup': 0, 'chores': 10, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 2, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 4, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 4} | 0.531 | n/a |
| fold 2/5 | 2 | 0.8 | 0.705 (31/44) | 14.1 | {'bend_pickup': 0, 'chores': 9, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 2, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.603 | n/a |
| fold 3/5 | 0 | 0.8 | 0.636 (28/44) | 4.33 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.676 | n/a |
| fold 3/5 | 1 | 0.8 | 0.545 (24/44) | 7.58 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 1, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 5, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.566 | n/a |
| fold 3/5 | 2 | 0.8 | 0.636 (28/44) | 9.74 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 5, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 1} | 0.602 | n/a |
| fold 4/5 | 0 | 0.8 | 0.727 (32/44) | 5.39 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 1, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 7, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.635 | n/a |
| fold 4/5 | 1 | 0.8 | 0.75 (33/44) | 2.16 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.75 | n/a |
| fold 4/5 | 2 | 0.8 | 0.727 (32/44) | 3.24 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.714 | n/a |
| fold 5/5 | 0 | 0.8 | 0.568 (25/44) | 6.51 | {'bend_pickup': 1, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 1, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.556 | n/a |
| fold 5/5 | 1 | 0.8 | 0.75 (33/44) | 6.51 | {'bend_pickup': 0, 'crouch_kneel': 4, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'lying': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.609 | n/a |
| fold 5/5 | 2 | 0.8 | 0.636 (28/44) | 4.34 | {'bend_pickup': 1, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.659 | n/a |
| fold 1/5 | 1000 (student) | 0.8 | 0.605 (26/43) | 6.48 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 3} | 0.6 | n/a |
| fold 1/5 | 1001 (student) | 0.8 | 0.767 (33/43) | 7.56 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 2, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 3} | 0.596 | n/a |
| fold 1/5 | 1002 (student) | 0.8 | 0.698 (30/43) | 2.16 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 1, 'sedentary_activity': 1, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.605 | n/a |
| fold 2/5 | 1000 (student) | 0.8 | 0.523 (23/44) | 8.69 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.602 | n/a |
| fold 2/5 | 1001 (student) | 0.8 | 0.705 (31/44) | 20.6 | {'bend_pickup': 0, 'chores': 12, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 1, 'walking': 5} | 0.55 | n/a |
| fold 2/5 | 1002 (student) | 0.8 | 0.614 (27/44) | 7.6 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.614 | n/a |
| fold 3/5 | 1000 (student) | 0.8 | 0.386 (17/44) | 2.16 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.683 | n/a |
| fold 3/5 | 1001 (student) | 0.8 | 0.318 (14/44) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.525 | n/a |
| fold 3/5 | 1002 (student) | 0.8 | 0.432 (19/44) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.728 | n/a |
| fold 4/5 | 1000 (student) | 0.8 | 0.523 (23/44) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.741 | n/a |
| fold 4/5 | 1001 (student) | 0.8 | 0.545 (24/44) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.794 | n/a |
| fold 4/5 | 1002 (student) | 0.8 | 0.5 (22/44) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.767 | n/a |
| fold 5/5 | 1000 (student) | 0.8 | 0.523 (23/44) | 1.09 | {'bend_pickup': 0, 'crouch_kneel': 3, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.727 | n/a |
| fold 5/5 | 1001 (student) | 0.8 | 0.636 (28/44) | 3.26 | {'bend_pickup': 1, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.635 | n/a |
| fold 5/5 | 1002 (student) | 0.8 | 0.614 (27/44) | 2.17 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.714 | n/a |
