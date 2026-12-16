# Training run `20261212_182902_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2, 3, 4]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 723 captures, 222 fall events
- Rooms: room_hugo, academy_3, kitchen_mateus, room_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.3 ms; train throughput: 2.43e+04 windows/s
- Augmentation: time stretch 0.2; gain sigma / noise 0.7 / 0.2
- Distillation: each fold also trains one student per seed on the mean probability of its 5 seed models (teacher share 0.7); the final model is a student

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.798 (886/1110) | 7.54 over 6.45 h (32.2 h summed over seeds) | 0.736 ± 0.0735 | 1.13 |

Seed spread: models of the same fold differ by 0.0606 in fall recall, 2.57 false alarms per hour and 0.0357 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.387 (430/1110) | 355 | 1.89 | 0.0239 (430/17976) |
| 0.05 | 0.884 (981/1110) | 65.4 | 0.604 | 0.209 (981/4692) |
| 0.1 | 0.88 (977/1110) | 34.1 | 0.375 | 0.32 (977/3050) |
| 0.2 | 0.872 (968/1110) | 20.2 | 0.273 | 0.419 (968/2308) |
| 0.3 | 0.852 (946/1110) | 15.3 | 0.227 | 0.47 (946/2014) |
| 0.4 | 0.841 (934/1110) | 12.6 | 0.194 | 0.51 (934/1831) |
| 0.5 | 0.824 (915/1110) | 10.7 | 0.169 | 0.543 (915/1685) |
| 0.6 | 0.813 (902/1110) | 8.84 | 0.151 | 0.576 (902/1565) |
| 0.7 | 0.798 (886/1110) | 7.54 | 0.125 | 0.618 (886/1434) |
| 0.8 | 0.774 (859/1110) | 5.99 | 0.101 | 0.661 (859/1299) |
| 0.9 | 0.709 (787/1110) | 3.75 | 0.0668 | 0.74 (787/1064) |
| 0.95 | 0.627 (696/1110) | 1.83 | 0.0334 | 0.838 (696/831) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 5 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.821 (single models: 0.736).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.365 (81/222) | 357 | 1.89 | 0.0224 (81/3615) |
| 0.05 | 0.883 (196/222) | 78.6 | 0.707 | 0.181 (196/1080) |
| 0.1 | 0.905 (201/222) | 38.6 | 0.479 | 0.287 (201/700) |
| 0.2 | 0.914 (203/222) | 21.2 | 0.334 | 0.398 (203/510) |
| 0.3 | 0.91 (202/222) | 14 | 0.244 | 0.489 (202/413) |
| 0.4 | 0.878 (195/222) | 9.46 | 0.16 | 0.579 (195/337) |
| 0.5 | 0.842 (187/222) | 5.43 | 0.129 | 0.658 (187/284) |
| 0.6 | 0.788 (175/222) | 2.95 | 0.07 | 0.771 (175/227) |
| 0.7 | 0.748 (166/222) | 1.86 | 0.0497 | 0.826 (166/201) |
| 0.8 | 0.662 (147/222) | 0.62 | 0.0271 | 0.896 (147/164) |
| 0.9 | 0.599 (133/222) | 0.31 | 0.0135 | 0.937 (133/142) |
| 0.95 | 0.495 (110/222) | 0 | 0.00451 | 0.982 (110/112) |

## Distilled students

One student per seed and fold, trained on the same captures as the seed models. Its target is 0.7 × the mean probability of the fold's 5 seed models (computed on the same augmented windows) + 0.3 × the label. Each student is a single network, as the receiver runs it: compare it with the seed models' pooled results and operating points above, and with the seed ensemble it imitates.

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.727 (807/1110) | 3.1 over 6.45 h (32.2 h summed over seeds) | 0.79 ± 0.0585 | 1.15 |

Seed spread: models of the same fold differ by 0.0392 in fall recall, 1.43 false alarms per hour and 0.0241 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

Operating points of the students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.354 (393/1110) | 358 | 1.89 | 0.0217 (393/18093) |
| 0.05 | 0.916 (1017/1110) | 65.6 | 0.665 | 0.209 (1017/4867) |
| 0.1 | 0.933 (1036/1110) | 27.1 | 0.391 | 0.358 (1036/2894) |
| 0.2 | 0.888 (986/1110) | 13.1 | 0.228 | 0.497 (986/1982) |
| 0.3 | 0.846 (939/1110) | 8.5 | 0.163 | 0.577 (939/1626) |
| 0.4 | 0.817 (907/1110) | 6.2 | 0.124 | 0.64 (907/1417) |
| 0.5 | 0.797 (885/1110) | 4.68 | 0.0953 | 0.694 (885/1276) |
| 0.6 | 0.767 (851/1110) | 3.94 | 0.0749 | 0.727 (851/1170) |
| 0.7 | 0.727 (807/1110) | 3.1 | 0.0573 | 0.769 (807/1049) |
| 0.8 | 0.672 (746/1110) | 1.95 | 0.037 | 0.827 (746/902) |
| 0.9 | 0.558 (619/1110) | 0.775 | 0.0149 | 0.91 (619/680) |
| 0.95 | 0.399 (443/1110) | 0.248 | 0.00587 | 0.955 (443/464) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.403 (131/325) | 354 | 1.89 | 0.0345 (131/3801) |
| 0.05 | 0.846 (275/325) | 75.1 | 0.522 | 0.247 (275/1113) |
| 0.1 | 0.862 (280/325) | 38.1 | 0.316 | 0.375 (280/747) |
| 0.2 | 0.886 (288/325) | 26.2 | 0.218 | 0.473 (288/609) |
| 0.3 | 0.874 (284/325) | 21.2 | 0.184 | 0.513 (284/554) |
| 0.4 | 0.871 (283/325) | 18 | 0.153 | 0.557 (283/508) |
| 0.5 | 0.868 (282/325) | 14.8 | 0.135 | 0.595 (282/474) |
| 0.6 | 0.858 (279/325) | 13.1 | 0.122 | 0.621 (279/449) |
| 0.7 | 0.855 (278/325) | 11.2 | 0.11 | 0.659 (278/422) |
| 0.8 | 0.84 (273/325) | 8.12 | 0.0837 | 0.718 (273/380) |
| 0.9 | 0.766 (249/325) | 4.69 | 0.0633 | 0.788 (249/316) |
| 0.95 | 0.692 (225/325) | 1.72 | 0.0408 | 0.872 (225/258) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.4 (26/65) | 356 | 1.9 | 0.034 (26/764) |
| 0.05 | 0.846 (55/65) | 82.8 | 0.602 | 0.226 (55/243) |
| 0.1 | 0.846 (55/65) | 46.9 | 0.418 | 0.316 (55/174) |
| 0.2 | 0.862 (56/65) | 32.8 | 0.265 | 0.412 (56/136) |
| 0.3 | 0.923 (60/65) | 18 | 0.173 | 0.556 (60/108) |
| 0.4 | 0.923 (60/65) | 12.5 | 0.122 | 0.638 (60/94) |
| 0.5 | 0.892 (58/65) | 8.59 | 0.112 | 0.69 (58/84) |
| 0.6 | 0.862 (56/65) | 5.47 | 0.0612 | 0.789 (56/71) |
| 0.7 | 0.862 (56/65) | 2.34 | 0.0408 | 0.875 (56/64) |
| 0.8 | 0.769 (50/65) | 0.781 | 0.0408 | 0.893 (50/56) |
| 0.9 | 0.677 (44/65) | 0.781 | 0.0306 | 0.898 (44/49) |
| 0.95 | 0.554 (36/65) | 0 | 0.0204 | 0.947 (36/38) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.388 (126/325) | 357 | 1.9 | 0.033 (126/3822) |
| 0.05 | 0.855 (278/325) | 71.6 | 0.586 | 0.246 (278/1129) |
| 0.1 | 0.886 (288/325) | 32.3 | 0.292 | 0.411 (288/701) |
| 0.2 | 0.902 (293/325) | 19.5 | 0.151 | 0.555 (293/528) |
| 0.3 | 0.892 (290/325) | 13.7 | 0.114 | 0.628 (290/462) |
| 0.4 | 0.883 (287/325) | 10.3 | 0.0816 | 0.697 (287/412) |
| 0.5 | 0.868 (282/325) | 7.03 | 0.0612 | 0.758 (282/372) |
| 0.6 | 0.843 (274/325) | 5.94 | 0.0531 | 0.778 (274/352) |
| 0.7 | 0.809 (263/325) | 4.22 | 0.0408 | 0.824 (263/319) |
| 0.8 | 0.766 (249/325) | 2.66 | 0.0347 | 0.859 (249/290) |
| 0.9 | 0.609 (198/325) | 0.469 | 0.0245 | 0.917 (198/216) |
| 0.95 | 0.409 (133/325) | 0 | 0.0122 | 0.957 (133/139) |

### kitchen_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.515 (134/260) | 351 | 2 | 0.0357 (134/3754) |
| 0.05 | 0.912 (237/260) | 115 | 0.701 | 0.178 (237/1335) |
| 0.1 | 0.827 (215/260) | 66.5 | 0.475 | 0.245 (215/877) |
| 0.2 | 0.769 (200/260) | 34.6 | 0.348 | 0.337 (200/594) |
| 0.3 | 0.715 (186/260) | 24.9 | 0.277 | 0.384 (186/484) |
| 0.4 | 0.677 (176/260) | 20.2 | 0.241 | 0.413 (176/426) |
| 0.5 | 0.631 (164/260) | 17 | 0.202 | 0.439 (164/374) |
| 0.6 | 0.608 (158/260) | 12.5 | 0.176 | 0.485 (158/326) |
| 0.7 | 0.562 (146/260) | 10.2 | 0.148 | 0.516 (146/283) |
| 0.8 | 0.515 (134/260) | 7.97 | 0.112 | 0.561 (134/239) |
| 0.9 | 0.419 (109/260) | 5.16 | 0.0731 | 0.616 (109/177) |
| 0.95 | 0.315 (82/260) | 2.66 | 0.0258 | 0.739 (82/111) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.481 (25/52) | 357 | 2 | 0.0329 (25/759) |
| 0.05 | 0.981 (51/52) | 152 | 0.839 | 0.154 (51/331) |
| 0.1 | 0.962 (50/52) | 69.6 | 0.591 | 0.251 (50/199) |
| 0.2 | 0.865 (45/52) | 32.8 | 0.419 | 0.349 (45/129) |
| 0.3 | 0.788 (41/52) | 21.1 | 0.312 | 0.414 (41/99) |
| 0.4 | 0.673 (35/52) | 11.7 | 0.183 | 0.515 (35/68) |
| 0.5 | 0.596 (31/52) | 6.25 | 0.183 | 0.554 (31/56) |
| 0.6 | 0.519 (27/52) | 3.91 | 0.0645 | 0.711 (27/38) |
| 0.7 | 0.423 (22/52) | 3.13 | 0.043 | 0.733 (22/30) |
| 0.8 | 0.346 (18/52) | 1.56 | 0.0108 | 0.857 (18/21) |
| 0.9 | 0.308 (16/52) | 0 | 0 | 1 (16/16) |
| 0.95 | 0.231 (12/52) | 0 | 0 | 1 (12/12) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.481 (125/260) | 358 | 2 | 0.0329 (125/3798) |
| 0.05 | 0.985 (256/260) | 122 | 0.809 | 0.176 (256/1452) |
| 0.1 | 0.915 (238/260) | 46 | 0.488 | 0.308 (238/773) |
| 0.2 | 0.746 (194/260) | 19.5 | 0.318 | 0.408 (194/476) |
| 0.3 | 0.646 (168/260) | 10 | 0.219 | 0.496 (168/339) |
| 0.4 | 0.573 (149/260) | 5.94 | 0.166 | 0.558 (149/267) |
| 0.5 | 0.554 (144/260) | 4.53 | 0.114 | 0.632 (144/228) |
| 0.6 | 0.512 (133/260) | 3.6 | 0.0925 | 0.665 (133/200) |
| 0.7 | 0.446 (116/260) | 2.5 | 0.0624 | 0.72 (116/161) |
| 0.8 | 0.381 (99/260) | 1.72 | 0.0366 | 0.78 (99/127) |
| 0.9 | 0.292 (76/260) | 0.313 | 0.0086 | 0.927 (76/82) |
| 0.95 | 0.127 (33/260) | 0 | 0.0043 | 0.943 (33/35) |

### room_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.482 (123/255) | 356 | 1.76 | 0.0192 (123/6419) |
| 0.05 | 0.992 (253/255) | 46.2 | 0.608 | 0.188 (253/1344) |
| 0.1 | 0.965 (246/255) | 19 | 0.376 | 0.308 (246/798) |
| 0.2 | 0.957 (244/255) | 9.73 | 0.275 | 0.416 (244/587) |
| 0.3 | 0.937 (239/255) | 7.49 | 0.233 | 0.46 (239/520) |
| 0.4 | 0.933 (238/255) | 5.66 | 0.199 | 0.507 (238/469) |
| 0.5 | 0.922 (235/255) | 4.7 | 0.176 | 0.539 (235/436) |
| 0.6 | 0.91 (232/255) | 3.83 | 0.157 | 0.571 (232/406) |
| 0.7 | 0.906 (231/255) | 3.03 | 0.129 | 0.623 (231/371) |
| 0.8 | 0.894 (228/255) | 2.47 | 0.114 | 0.653 (228/349) |
| 0.9 | 0.843 (215/255) | 1.44 | 0.0734 | 0.739 (215/291) |
| 0.95 | 0.761 (194/255) | 0.558 | 0.0342 | 0.851 (194/228) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.471 (24/51) | 357 | 1.76 | 0.0186 (24/1288) |
| 0.05 | 0.98 (50/51) | 51 | 0.69 | 0.169 (50/296) |
| 0.1 | 0.98 (50/51) | 19.5 | 0.481 | 0.281 (50/178) |
| 0.2 | 1 (51/51) | 9.97 | 0.323 | 0.398 (51/128) |
| 0.3 | 0.98 (50/51) | 6.38 | 0.247 | 0.476 (50/105) |
| 0.4 | 0.961 (49/51) | 3.99 | 0.184 | 0.557 (49/88) |
| 0.5 | 0.941 (48/51) | 1.59 | 0.127 | 0.667 (48/72) |
| 0.6 | 0.902 (46/51) | 0.399 | 0.0823 | 0.767 (46/60) |
| 0.7 | 0.902 (46/51) | 0.399 | 0.0633 | 0.807 (46/57) |
| 0.8 | 0.784 (40/51) | 0.399 | 0.038 | 0.851 (40/47) |
| 0.9 | 0.686 (35/51) | 0.399 | 0.019 | 0.897 (35/39) |
| 0.95 | 0.588 (30/51) | 0 | 0 | 1 (30/30) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.427 (109/255) | 358 | 1.76 | 0.0169 (109/6453) |
| 0.05 | 0.988 (252/255) | 42.5 | 0.624 | 0.193 (252/1309) |
| 0.1 | 0.988 (252/255) | 13.6 | 0.392 | 0.339 (252/744) |
| 0.2 | 0.973 (248/255) | 5.9 | 0.235 | 0.482 (248/514) |
| 0.3 | 0.953 (243/255) | 3.99 | 0.176 | 0.556 (243/437) |
| 0.4 | 0.933 (238/255) | 2.71 | 0.133 | 0.625 (238/381) |
| 0.5 | 0.925 (236/255) | 1.99 | 0.103 | 0.682 (236/346) |
| 0.6 | 0.894 (228/255) | 1.75 | 0.0785 | 0.722 (228/316) |
| 0.7 | 0.867 (221/255) | 1.51 | 0.0633 | 0.759 (221/291) |
| 0.8 | 0.8 (204/255) | 0.718 | 0.0354 | 0.846 (204/241) |
| 0.9 | 0.655 (167/255) | 0.319 | 0.0114 | 0.928 (167/180) |
| 0.95 | 0.475 (121/255) | 0 | 0.0038 | 0.976 (121/124) |

### room_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.156 (42/270) | 357 | 2 | 0.0105 (42/4002) |
| 0.05 | 0.8 (216/270) | 45.2 | 0.585 | 0.24 (216/900) |
| 0.1 | 0.874 (236/270) | 28 | 0.334 | 0.376 (236/628) |
| 0.2 | 0.874 (236/270) | 20.4 | 0.251 | 0.456 (236/518) |
| 0.3 | 0.878 (237/270) | 15.1 | 0.213 | 0.52 (237/456) |
| 0.4 | 0.878 (237/270) | 13.3 | 0.183 | 0.554 (237/428) |
| 0.5 | 0.867 (234/270) | 11.7 | 0.16 | 0.584 (234/401) |
| 0.6 | 0.863 (233/270) | 10.6 | 0.145 | 0.607 (233/384) |
| 0.7 | 0.856 (231/270) | 9.86 | 0.111 | 0.645 (231/358) |
| 0.8 | 0.83 (224/270) | 8.55 | 0.0872 | 0.677 (224/331) |
| 0.9 | 0.793 (214/270) | 5.8 | 0.0532 | 0.764 (214/280) |
| 0.95 | 0.722 (195/270) | 3.48 | 0.0319 | 0.833 (195/234) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.111 (6/54) | 359 | 2 | 0.00746 (6/804) |
| 0.05 | 0.741 (40/54) | 57.2 | 0.713 | 0.19 (40/210) |
| 0.1 | 0.852 (46/54) | 37 | 0.426 | 0.309 (46/149) |
| 0.2 | 0.944 (51/54) | 20.3 | 0.34 | 0.436 (51/117) |
| 0.3 | 0.944 (51/54) | 17.4 | 0.245 | 0.505 (51/101) |
| 0.4 | 0.944 (51/54) | 14.5 | 0.138 | 0.586 (51/87) |
| 0.5 | 0.926 (50/54) | 8.7 | 0.0957 | 0.694 (50/72) |
| 0.6 | 0.852 (46/54) | 4.35 | 0.0638 | 0.793 (46/58) |
| 0.7 | 0.778 (42/54) | 2.9 | 0.0426 | 0.84 (42/50) |
| 0.8 | 0.722 (39/54) | 0 | 0.0106 | 0.975 (39/40) |
| 0.9 | 0.704 (38/54) | 0 | 0 | 1 (38/38) |
| 0.95 | 0.593 (32/54) | 0 | 0 | 1 (32/32) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.122 (33/270) | 359 | 2 | 0.00821 (33/4020) |
| 0.05 | 0.856 (231/270) | 49.6 | 0.677 | 0.236 (231/977) |
| 0.1 | 0.956 (258/270) | 29.3 | 0.394 | 0.382 (258/676) |
| 0.2 | 0.93 (251/270) | 14.3 | 0.209 | 0.541 (251/464) |
| 0.3 | 0.881 (238/270) | 10.4 | 0.136 | 0.613 (238/388) |
| 0.4 | 0.863 (233/270) | 8.99 | 0.111 | 0.653 (233/357) |
| 0.5 | 0.826 (223/270) | 7.54 | 0.1 | 0.676 (223/330) |
| 0.6 | 0.8 (216/270) | 6.38 | 0.0745 | 0.715 (216/302) |
| 0.7 | 0.767 (207/270) | 5.51 | 0.0596 | 0.745 (207/278) |
| 0.8 | 0.719 (194/270) | 3.77 | 0.0426 | 0.795 (194/244) |
| 0.9 | 0.659 (178/270) | 2.32 | 0.017 | 0.881 (178/202) |
| 0.95 | 0.578 (156/270) | 1.16 | 0.00426 | 0.94 (156/166) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test581_20261201_192539_385554` | walking | room_rodrigo | 44 | 5/5 | 5.3 ×2, 17.8 ×4, 41.7 ×2, 74.0 ×2, 82.4, 95.9 ×3, 107.7 ×4, 122.9, 137.4 ×3, 152.2 ×4, 177.1 ×2, 190.1 ×3, 192.1, 203.0 ×2, 207.9, 240.4 ×3, 245.1, 281.3 ×2, 283.3, 293.8 ×2 |
| `test278_20261125_165916_864906` | chores | academy_3 | 34 | 5/5 | 7.9 ×2, 13.5, 25.9 ×3, 38.0, 41.9 ×3, 63.6 ×4, 67.5, 73.7, 79.9 ×2, 81.2, 91.0, 95.3 ×2, 105.7 ×2, 118.6, 123.3 ×2, 125.8, 134.8 ×2, 142.6, 151.5, 159.7, 176.7 |
| `test405_20261201_133601_171580` | random | kitchen_mateus | 29 | 5/5 | 12.3, 43.3, 74.7, 80.3 ×2, 89.0 ×2, 100.9, 110.9 ×2, 113.1, 128.5, 141.2, 143.6, 155.8 ×2, 169.0, 183.4, 209.6, 222.3, 233.7 ×2, 242.2, 261.9, 263.1, 389.8 ×2, 391.7, 417.7 |
| `test227_20261124_183834_557085` | random | academy_3 | 14 | 5/5 | 38.6 ×3, 149.6, 164.2, 310.6 ×2, 406.4, 472.9, 514.6, 524.7, 605.1 ×2, 630.5 |
| `test793_20261202_155618_945663` | chores | kitchen_mateus | 14 | 5/5 | 20.9, 22.9 ×3, 33.0 ×4, 119.7 ×2, 199.1 ×2, 216.4 ×2 |
| `test224_20261122_172340_777847` | random | room_hugo | 12 | 5/5 | 11.8, 30.4 ×5, 531.9, 535.4 ×2, 660.1 ×2, 740.7 |
| `test226_20261124_183126_155659` | random | academy_3 | 10 | 5/5 | 12.3 ×2, 123.0 ×5, 223.2 ×3 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 10 | 5/5 | 191.7 ×2, 456.9 ×2, 469.3, 582.8 ×5 |
| `test955_20261206_175417_117086` | random | room_hugo | 9 | 5/5 | 69.1 ×2, 80.2, 88.4, 102.3, 590.3 ×2, 620.9 ×2 |
| `test964_20261210_205358_026159` | random | room_rodrigo | 9 | 5/5 | 69.7 ×4, 309.2, 311.1, 1264.1, 1519.5, 1521.9 |
| `test584_20261201_194810_618802` | chores | room_rodrigo | 8 | 4/5 | 27.4, 29.2 ×2, 56.2, 110.7, 117.7, 299.8 ×2 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 7 | 4/5 | 8.9 ×2, 38.0, 364.6, 529.3 ×3 |
| `test423_20261201_141859_264270` | lie_down_fast | kitchen_mateus | 7 | 5/5 | 10.2 ×5, 19.7 ×2 |
| `test580_20261201_191841_067420` | walking | room_rodrigo | 7 | 4/5 | 161.9 ×2, 193.6 ×2, 241.3, 266.1 ×2 |
| `test223_20261122_171113_786310` | chores | room_hugo | 6 | 2/5 | 10.4, 12.8, 75.2, 191.1, 209.8, 271.3 |
| `test277_20261125_165552_470082` | chores | academy_3 | 6 | 3/5 | 38.7 ×2, 66.3, 68.7, 92.9, 115.5 |
| `test110_20261121_194050_742591` | lie_down_fast | room_hugo | 5 | 5/5 | 7.6 ×5 |
| `test129_20261122_103708_215117` | sit_abrupt | room_hugo | 5 | 5/5 | 7.9 ×5 |
| `test175_20261122_113159_274478` | door_slam | room_hugo | 5 | 5/5 | 6.8 ×5 |
| `test228_20261124_185154_299126` | random | academy_3 | 5 | 3/5 | 90.3, 111.9 ×2, 123.9, 239.8 |

144 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test224_20261122_172340_777847` | random | room_hugo | 3 | 12.5, 31.0 ×2 |
| `test405_20261201_133601_171580` | random | kitchen_mateus | 2 | 165.4, 242.7 |
| `test218_20261122_151816_869563` | walking | room_hugo | 1 | 70.4 |
| `test227_20261124_183834_557085` | random | academy_3 | 1 | 237.2 |
| `test229_20261124_190609_733316` | random | academy_3 | 1 | 108.3 |
| `test292_20261125_175350_836907` | lie_down_fast | academy_3 | 1 | 12.1 |
| `test298_20261125_175809_909766` | lie_down_fast | academy_3 | 1 | 14.2 |
| `test424_20261201_141928_557114` | lie_down_fast | kitchen_mateus | 1 | 19.3 |
| `test460_20261201_145916_012101` | crouch_kneel | kitchen_mateus | 1 | 10.1 |
| `test464_20261201_150322_512358` | crouch_kneel | kitchen_mateus | 1 | 5.1 |
| `test581_20261201_192539_385554` | walking | room_rodrigo | 1 | 31.3 |
| `test594_20261201_201517_946085` | lie_down_fast | room_rodrigo | 1 | 13.5 |
| `test765_20261202_151824_614691` | door_pass | kitchen_mateus | 1 | 14.9 |
| `test905_20261206_165356_463737` | lie_down_fast | room_hugo | 1 | 12.1 |
| `test921_20261206_170437_022085` | random | room_hugo | 1 | 272.7 |
| `test938_20261206_172012_424648` | stumble_recovered | room_hugo | 1 | 7.3 |

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.818 (36/44) | 4.64 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 4, 'vigorous': 0, 'walking': 2} | 0.739 | n/a |
| fold 1/5 | 1 | 0.7 | 0.727 (32/44) | 1.55 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.716 | n/a |
| fold 1/5 | 2 | 0.7 | 0.864 (38/44) | 3.87 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.74 | n/a |
| fold 1/5 | 3 | 0.7 | 0.909 (40/44) | 5.42 | {'bend_pickup': 1, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 6, 'lying': 0, 'pet': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 4, 'vigorous': 0, 'walking': 2} | 0.726 | n/a |
| fold 1/5 | 4 | 0.7 | 0.705 (31/44) | 2.32 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 5, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 2} | 0.7 | n/a |
| fold 2/5 | 0 | 0.7 | 0.689 (31/45) | 2.32 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.756 | n/a |
| fold 2/5 | 1 | 0.7 | 0.844 (38/45) | 5.42 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 3, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 3} | 0.835 | n/a |
| fold 2/5 | 2 | 0.7 | 0.822 (37/45) | 3.1 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 1} | 0.765 | n/a |
| fold 2/5 | 3 | 0.7 | 0.867 (39/45) | 4.64 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 3} | 0.851 | n/a |
| fold 2/5 | 4 | 0.7 | 0.933 (42/45) | 5.42 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 2} | 0.881 | n/a |
| fold 3/5 | 0 | 0.7 | 0.773 (34/44) | 3.88 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 5, 'vigorous': 0, 'walking': 0} | 0.696 | n/a |
| fold 3/5 | 1 | 0.7 | 0.773 (34/44) | 6.21 | {'bend_pickup': 1, 'chores': 4, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 6, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 1} | 0.697 | n/a |
| fold 3/5 | 2 | 0.7 | 0.659 (29/44) | 6.21 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 5, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.623 | n/a |
| fold 3/5 | 3 | 0.7 | 0.773 (34/44) | 6.99 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 7, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 5, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 5, 'vigorous': 0, 'walking': 0} | 0.757 | n/a |
| fold 3/5 | 4 | 0.7 | 0.727 (32/44) | 3.11 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 5, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 1} | 0.634 | n/a |
| fold 4/5 | 0 | 0.7 | 0.75 (33/44) | 29.5 | {'bend_pickup': 0, 'chores': 12, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 12, 'sedentary_activity': 0, 'sit_abrupt': 4, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 14} | 0.635 | n/a |
| fold 4/5 | 1 | 0.7 | 0.705 (31/44) | 7 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 1} | 0.655 | n/a |
| fold 4/5 | 2 | 0.7 | 0.841 (37/44) | 21.8 | {'bend_pickup': 0, 'chores': 11, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 9, 'sedentary_activity': 0, 'sit_abrupt': 5, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 8} | 0.718 | n/a |
| fold 4/5 | 3 | 0.7 | 0.818 (36/44) | 26.4 | {'bend_pickup': 0, 'chores': 16, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'random': 9, 'sedentary_activity': 0, 'sit_abrupt': 6, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 9} | 0.688 | n/a |
| fold 4/5 | 4 | 0.7 | 0.705 (31/44) | 22.6 | {'bend_pickup': 0, 'chores': 11, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 5, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 12} | 0.597 | n/a |
| fold 5/5 | 0 | 0.7 | 0.867 (39/45) | 3.1 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 4, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.807 | n/a |
| fold 5/5 | 1 | 0.7 | 0.844 (38/45) | 3.88 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 4, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'walking': 1} | 0.815 | n/a |
| fold 5/5 | 2 | 0.7 | 0.778 (35/45) | 1.55 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'walking': 0} | 0.751 | n/a |
| fold 5/5 | 3 | 0.7 | 0.911 (41/45) | 3.88 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 4, 'sit_abrupt': 1, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.808 | n/a |
| fold 5/5 | 4 | 0.7 | 0.844 (38/45) | 3.88 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 2, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 2, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 3, 'sit_abrupt': 4, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.813 | n/a |
| fold 1/5 | 1000 (student) | 0.7 | 0.773 (34/44) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.763 | n/a |
| fold 1/5 | 1001 (student) | 0.7 | 0.705 (31/44) | 1.55 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 0} | 0.784 | n/a |
| fold 1/5 | 1002 (student) | 0.7 | 0.795 (35/44) | 1.55 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.753 | n/a |
| fold 1/5 | 1003 (student) | 0.7 | 0.75 (33/44) | 0.774 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.755 | n/a |
| fold 1/5 | 1004 (student) | 0.7 | 0.818 (36/44) | 0.774 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 0} | 0.764 | n/a |
| fold 2/5 | 1000 (student) | 0.7 | 0.711 (32/45) | 0.774 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.88 | n/a |
| fold 2/5 | 1001 (student) | 0.7 | 0.689 (31/45) | 0.774 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.89 | n/a |
| fold 2/5 | 1002 (student) | 0.7 | 0.778 (35/45) | 1.55 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.877 | n/a |
| fold 2/5 | 1003 (student) | 0.7 | 0.689 (31/45) | 1.55 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.862 | n/a |
| fold 2/5 | 1004 (student) | 0.7 | 0.711 (32/45) | 1.55 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.861 | n/a |
| fold 3/5 | 1000 (student) | 0.7 | 0.659 (29/44) | 0.777 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.731 | n/a |
| fold 3/5 | 1001 (student) | 0.7 | 0.545 (24/44) | 1.55 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.723 | n/a |
| fold 3/5 | 1002 (student) | 0.7 | 0.705 (31/44) | 0.777 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.772 | n/a |
| fold 3/5 | 1003 (student) | 0.7 | 0.682 (30/44) | 0.777 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.708 | n/a |
| fold 3/5 | 1004 (student) | 0.7 | 0.682 (30/44) | 0.777 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.782 | n/a |
| fold 4/5 | 1000 (student) | 0.7 | 0.682 (30/44) | 3.11 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.776 | n/a |
| fold 4/5 | 1001 (student) | 0.7 | 0.727 (32/44) | 14 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 6} | 0.745 | n/a |
| fold 4/5 | 1002 (student) | 0.7 | 0.705 (31/44) | 15.6 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 8} | 0.734 | n/a |
| fold 4/5 | 1003 (student) | 0.7 | 0.727 (32/44) | 5.44 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.81 | n/a |
| fold 4/5 | 1004 (student) | 0.7 | 0.75 (33/44) | 14 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 11} | 0.661 | n/a |
| fold 5/5 | 1000 (student) | 0.7 | 0.8 (36/45) | 2.33 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 3, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.808 | n/a |
| fold 5/5 | 1001 (student) | 0.7 | 0.756 (34/45) | 1.55 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.829 | n/a |
| fold 5/5 | 1002 (student) | 0.7 | 0.711 (32/45) | 2.33 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 3, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.844 | n/a |
| fold 5/5 | 1003 (student) | 0.7 | 0.778 (35/45) | 0.775 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.846 | n/a |
| fold 5/5 | 1004 (student) | 0.7 | 0.844 (38/45) | 3.1 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 2, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 4, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.797 | n/a |
