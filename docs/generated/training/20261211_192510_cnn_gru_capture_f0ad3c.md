# Training run `20261211_192510_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2, 3, 4]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 714 captures, 221 fall events
- Rooms: sala_hugo, academy_3, cozinha_mateus, sala_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 1.82 ms; train throughput: 2.45e+04 windows/s
- Augmentation: time stretch 0.2; gain sigma / noise 0.7 / 0.2
- Distillation: each fold also trains one student per seed on the mean probability of its 5 seed models (teacher share 0.7); the final model is a student

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.809 (894/1105) | 9.64 over 5.83 h (29.2 h summed over seeds) | 0.751 ± 0.058 | 1.1 |

Seed spread: models of the same fold differ by 0.0382 in fall recall, 3.34 false alarms per hour and 0.0201 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.389 (430/1105) | 355 | 1.89 | 0.0256 (430/16824) |
| 0.05 | 0.901 (996/1105) | 78.2 | 0.668 | 0.197 (996/5044) |
| 0.1 | 0.904 (999/1105) | 43.1 | 0.425 | 0.298 (999/3349) |
| 0.2 | 0.895 (989/1105) | 26.7 | 0.302 | 0.393 (989/2519) |
| 0.3 | 0.874 (966/1105) | 20.8 | 0.249 | 0.44 (966/2193) |
| 0.4 | 0.855 (945/1105) | 17.2 | 0.217 | 0.478 (945/1979) |
| 0.5 | 0.842 (930/1105) | 14.6 | 0.186 | 0.512 (930/1816) |
| 0.6 | 0.827 (914/1105) | 11.9 | 0.159 | 0.552 (914/1657) |
| 0.7 | 0.809 (894/1105) | 9.64 | 0.135 | 0.593 (894/1507) |
| 0.8 | 0.785 (867/1105) | 7.03 | 0.107 | 0.651 (867/1332) |
| 0.9 | 0.715 (790/1105) | 4.25 | 0.0686 | 0.731 (790/1081) |
| 0.95 | 0.605 (668/1105) | 1.85 | 0.0325 | 0.836 (668/799) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 5 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.825 (single models: 0.751).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.371 (82/221) | 358 | 1.89 | 0.0242 (82/3383) |
| 0.05 | 0.91 (201/221) | 92.1 | 0.773 | 0.176 (201/1145) |
| 0.1 | 0.946 (209/221) | 51.6 | 0.519 | 0.27 (209/773) |
| 0.2 | 0.946 (209/221) | 28.8 | 0.357 | 0.376 (209/556) |
| 0.3 | 0.919 (203/221) | 19 | 0.252 | 0.461 (203/440) |
| 0.4 | 0.882 (195/221) | 12.3 | 0.185 | 0.542 (195/360) |
| 0.5 | 0.86 (190/221) | 7.2 | 0.124 | 0.653 (190/291) |
| 0.6 | 0.805 (178/221) | 4.46 | 0.0801 | 0.733 (178/243) |
| 0.7 | 0.751 (166/221) | 2.92 | 0.0526 | 0.802 (166/207) |
| 0.8 | 0.683 (151/221) | 1.03 | 0.0275 | 0.888 (151/170) |
| 0.9 | 0.606 (134/221) | 0.343 | 0.016 | 0.937 (134/143) |
| 0.95 | 0.511 (113/221) | 0.343 | 0.00915 | 0.95 (113/119) |

## Distilled students

One student per seed and fold, trained on the same captures as the seed models. Its target is 0.7 × the mean probability of the fold's 5 seed models (computed on the same augmented windows) + 0.3 × the label. Each student is a single network, as the receiver runs it: compare it with the seed models' pooled results and operating points above, and with the seed ensemble it imitates.

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.745 (823/1105) | 3.22 over 5.83 h (29.2 h summed over seeds) | 0.813 ± 0.0391 | 1.13 |

Seed spread: models of the same fold differ by 0.0493 in fall recall, 1.85 false alarms per hour and 0.0183 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

Operating points of the students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.362 (400/1105) | 358 | 1.89 | 0.0236 (400/16923) |
| 0.05 | 0.91 (1005/1105) | 81.6 | 0.752 | 0.188 (1005/5349) |
| 0.1 | 0.958 (1059/1105) | 35.2 | 0.462 | 0.329 (1059/3220) |
| 0.2 | 0.921 (1018/1105) | 17.8 | 0.275 | 0.464 (1018/2196) |
| 0.3 | 0.886 (979/1105) | 11.8 | 0.181 | 0.555 (979/1765) |
| 0.4 | 0.853 (943/1105) | 8.71 | 0.142 | 0.612 (943/1541) |
| 0.5 | 0.826 (913/1105) | 6.48 | 0.105 | 0.673 (913/1357) |
| 0.6 | 0.789 (872/1105) | 4.77 | 0.0819 | 0.721 (872/1210) |
| 0.7 | 0.745 (823/1105) | 3.22 | 0.0595 | 0.778 (823/1058) |
| 0.8 | 0.681 (753/1105) | 2.09 | 0.0389 | 0.833 (753/904) |
| 0.9 | 0.586 (648/1105) | 0.686 | 0.0174 | 0.918 (648/706) |
| 0.95 | 0.42 (464/1105) | 0.274 | 0.00778 | 0.949 (464/489) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.394 (128/325) | 354 | 1.89 | 0.0337 (128/3800) |
| 0.05 | 0.834 (271/325) | 93.1 | 0.606 | 0.212 (271/1276) |
| 0.1 | 0.871 (283/325) | 50.2 | 0.373 | 0.331 (283/856) |
| 0.2 | 0.871 (283/325) | 30 | 0.237 | 0.446 (283/634) |
| 0.3 | 0.868 (282/325) | 22.5 | 0.206 | 0.5 (282/564) |
| 0.4 | 0.868 (282/325) | 18.9 | 0.173 | 0.545 (282/517) |
| 0.5 | 0.868 (282/325) | 16.7 | 0.147 | 0.578 (282/488) |
| 0.6 | 0.862 (280/325) | 13.3 | 0.124 | 0.624 (280/449) |
| 0.7 | 0.858 (279/325) | 11.1 | 0.108 | 0.663 (279/421) |
| 0.8 | 0.84 (273/325) | 7.19 | 0.0898 | 0.728 (273/375) |
| 0.9 | 0.769 (250/325) | 4.69 | 0.0694 | 0.779 (250/321) |
| 0.95 | 0.649 (211/325) | 2.03 | 0.0286 | 0.883 (211/239) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.4 (26/65) | 357 | 1.9 | 0.034 (26/765) |
| 0.05 | 0.831 (54/65) | 102 | 0.694 | 0.192 (54/281) |
| 0.1 | 0.892 (58/65) | 60.9 | 0.429 | 0.297 (58/195) |
| 0.2 | 0.938 (61/65) | 34.4 | 0.286 | 0.424 (61/144) |
| 0.3 | 0.938 (61/65) | 18 | 0.194 | 0.54 (61/113) |
| 0.4 | 0.892 (58/65) | 10.9 | 0.143 | 0.617 (58/94) |
| 0.5 | 0.877 (57/65) | 9.37 | 0.0918 | 0.713 (57/80) |
| 0.6 | 0.831 (54/65) | 3.91 | 0.0612 | 0.818 (54/66) |
| 0.7 | 0.815 (53/65) | 2.34 | 0.0408 | 0.883 (53/60) |
| 0.8 | 0.754 (49/65) | 1.56 | 0.0306 | 0.907 (49/54) |
| 0.9 | 0.677 (44/65) | 0.781 | 0.0204 | 0.936 (44/47) |
| 0.95 | 0.569 (37/65) | 0.781 | 0.0204 | 0.925 (37/40) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.394 (128/325) | 357 | 1.9 | 0.0335 (128/3823) |
| 0.05 | 0.84 (273/325) | 91.7 | 0.684 | 0.207 (273/1318) |
| 0.1 | 0.926 (301/325) | 40.8 | 0.41 | 0.366 (301/823) |
| 0.2 | 0.935 (304/325) | 20.3 | 0.214 | 0.532 (304/571) |
| 0.3 | 0.923 (300/325) | 13.3 | 0.133 | 0.632 (300/475) |
| 0.4 | 0.911 (296/325) | 9.22 | 0.106 | 0.7 (296/423) |
| 0.5 | 0.892 (290/325) | 6.72 | 0.0755 | 0.757 (290/383) |
| 0.6 | 0.855 (278/325) | 5 | 0.0612 | 0.797 (278/349) |
| 0.7 | 0.809 (263/325) | 2.81 | 0.0551 | 0.835 (263/315) |
| 0.8 | 0.726 (236/325) | 1.72 | 0.0469 | 0.864 (236/273) |
| 0.9 | 0.631 (205/325) | 0.625 | 0.0286 | 0.919 (205/223) |
| 0.95 | 0.425 (138/325) | 0.312 | 0.0163 | 0.932 (138/148) |

### cozinha_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.523 (136/260) | 352 | 2 | 0.0361 (136/3763) |
| 0.05 | 0.965 (251/260) | 109 | 0.751 | 0.186 (251/1349) |
| 0.1 | 0.885 (230/260) | 60.5 | 0.512 | 0.26 (230/883) |
| 0.2 | 0.827 (215/260) | 37.4 | 0.396 | 0.328 (215/656) |
| 0.3 | 0.754 (196/260) | 28.5 | 0.327 | 0.361 (196/543) |
| 0.4 | 0.692 (180/260) | 21.4 | 0.28 | 0.393 (180/458) |
| 0.5 | 0.646 (168/260) | 17 | 0.243 | 0.421 (168/399) |
| 0.6 | 0.615 (160/260) | 13.3 | 0.211 | 0.455 (160/352) |
| 0.7 | 0.569 (148/260) | 9.54 | 0.183 | 0.493 (148/300) |
| 0.8 | 0.535 (139/260) | 6.1 | 0.151 | 0.554 (139/251) |
| 0.9 | 0.438 (114/260) | 3.44 | 0.0925 | 0.626 (114/182) |
| 0.95 | 0.323 (84/260) | 1.41 | 0.043 | 0.743 (84/113) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.481 (25/52) | 357 | 2 | 0.033 (25/758) |
| 0.05 | 0.981 (51/52) | 144 | 0.892 | 0.154 (51/331) |
| 0.1 | 0.981 (51/52) | 78.2 | 0.645 | 0.236 (51/216) |
| 0.2 | 0.923 (48/52) | 39.9 | 0.462 | 0.329 (48/146) |
| 0.3 | 0.769 (40/52) | 21.1 | 0.344 | 0.396 (40/101) |
| 0.4 | 0.692 (36/52) | 12.5 | 0.258 | 0.462 (36/78) |
| 0.5 | 0.635 (33/52) | 4.69 | 0.172 | 0.589 (33/56) |
| 0.6 | 0.596 (31/52) | 0.782 | 0.108 | 0.721 (31/43) |
| 0.7 | 0.462 (24/52) | 0.782 | 0.0645 | 0.774 (24/31) |
| 0.8 | 0.346 (18/52) | 0 | 0.043 | 0.818 (18/22) |
| 0.9 | 0.288 (15/52) | 0 | 0.0323 | 0.833 (15/18) |
| 0.95 | 0.231 (12/52) | 0 | 0.0108 | 0.923 (12/13) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (122/260) | 357 | 2 | 0.0322 (122/3794) |
| 0.05 | 0.988 (257/260) | 123 | 0.854 | 0.172 (257/1497) |
| 0.1 | 0.95 (247/260) | 47.1 | 0.568 | 0.297 (247/833) |
| 0.2 | 0.815 (212/260) | 20.6 | 0.348 | 0.409 (212/518) |
| 0.3 | 0.727 (189/260) | 12.2 | 0.249 | 0.48 (189/394) |
| 0.4 | 0.65 (169/260) | 9.07 | 0.2 | 0.514 (169/329) |
| 0.5 | 0.604 (157/260) | 5.94 | 0.155 | 0.573 (157/274) |
| 0.6 | 0.523 (136/260) | 4.53 | 0.12 | 0.596 (136/228) |
| 0.7 | 0.469 (122/260) | 2.35 | 0.0753 | 0.697 (122/175) |
| 0.8 | 0.396 (103/260) | 1.72 | 0.0452 | 0.752 (103/137) |
| 0.9 | 0.296 (77/260) | 0.938 | 0.0215 | 0.828 (77/93) |
| 0.95 | 0.165 (43/260) | 0 | 0.0086 | 0.915 (43/47) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.463 (118/255) | 357 | 1.76 | 0.0183 (118/6432) |
| 0.05 | 0.984 (251/255) | 57.9 | 0.647 | 0.164 (251/1530) |
| 0.1 | 0.984 (251/255) | 27.5 | 0.406 | 0.268 (251/936) |
| 0.2 | 0.98 (250/255) | 14.7 | 0.29 | 0.371 (250/674) |
| 0.3 | 0.973 (248/255) | 11.1 | 0.234 | 0.428 (248/579) |
| 0.4 | 0.961 (245/255) | 8.93 | 0.209 | 0.466 (245/526) |
| 0.5 | 0.961 (245/255) | 7.1 | 0.181 | 0.509 (245/481) |
| 0.6 | 0.945 (241/255) | 5.66 | 0.156 | 0.549 (241/439) |
| 0.7 | 0.929 (237/255) | 4.39 | 0.129 | 0.598 (237/396) |
| 0.8 | 0.906 (231/255) | 3.67 | 0.0975 | 0.651 (231/355) |
| 0.9 | 0.863 (220/255) | 1.99 | 0.0595 | 0.753 (220/292) |
| 0.95 | 0.741 (189/255) | 0.797 | 0.0304 | 0.844 (189/224) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.451 (23/51) | 359 | 1.76 | 0.0178 (23/1292) |
| 0.05 | 1 (51/51) | 66.6 | 0.734 | 0.148 (51/344) |
| 0.1 | 1 (51/51) | 30.3 | 0.513 | 0.239 (51/213) |
| 0.2 | 1 (51/51) | 13.2 | 0.342 | 0.364 (51/140) |
| 0.3 | 1 (51/51) | 9.97 | 0.234 | 0.451 (51/113) |
| 0.4 | 0.98 (50/51) | 5.58 | 0.196 | 0.526 (50/95) |
| 0.5 | 0.98 (50/51) | 3.59 | 0.127 | 0.633 (50/79) |
| 0.6 | 0.922 (47/51) | 3.19 | 0.0823 | 0.691 (47/68) |
| 0.7 | 0.922 (47/51) | 1.59 | 0.0506 | 0.797 (47/59) |
| 0.8 | 0.863 (44/51) | 0.399 | 0.019 | 0.917 (44/48) |
| 0.9 | 0.725 (37/51) | 0 | 0.0127 | 0.949 (37/39) |
| 0.95 | 0.608 (31/51) | 0 | 0.00633 | 0.969 (31/32) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.447 (114/255) | 359 | 1.76 | 0.0176 (114/6464) |
| 0.05 | 0.992 (253/255) | 59.6 | 0.692 | 0.159 (253/1593) |
| 0.1 | 0.996 (254/255) | 20.7 | 0.448 | 0.287 (254/884) |
| 0.2 | 0.984 (251/255) | 8.21 | 0.278 | 0.433 (251/580) |
| 0.3 | 0.969 (247/255) | 4.86 | 0.175 | 0.55 (247/449) |
| 0.4 | 0.941 (240/255) | 3.35 | 0.132 | 0.62 (240/387) |
| 0.5 | 0.91 (232/255) | 2.63 | 0.0911 | 0.686 (232/338) |
| 0.6 | 0.894 (228/255) | 1.99 | 0.0696 | 0.738 (228/309) |
| 0.7 | 0.863 (220/255) | 1.36 | 0.0481 | 0.8 (220/275) |
| 0.8 | 0.827 (211/255) | 0.638 | 0.0266 | 0.879 (211/240) |
| 0.9 | 0.71 (181/255) | 0.0797 | 0.0127 | 0.943 (181/192) |
| 0.95 | 0.518 (132/255) | 0.0797 | 0.00506 | 0.964 (132/137) |

### sala_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.181 (48/265) | 356 | 2 | 0.017 (48/2829) |
| 0.05 | 0.842 (223/265) | 68.9 | 0.686 | 0.251 (223/889) |
| 0.1 | 0.887 (235/265) | 53.7 | 0.425 | 0.349 (235/674) |
| 0.2 | 0.909 (241/265) | 42.4 | 0.295 | 0.434 (241/555) |
| 0.3 | 0.906 (240/265) | 37.2 | 0.239 | 0.473 (240/507) |
| 0.4 | 0.898 (238/265) | 34.3 | 0.216 | 0.498 (238/478) |
| 0.5 | 0.887 (235/265) | 31.4 | 0.18 | 0.525 (235/448) |
| 0.6 | 0.879 (233/265) | 28 | 0.148 | 0.559 (233/417) |
| 0.7 | 0.868 (230/265) | 24.6 | 0.125 | 0.59 (230/390) |
| 0.8 | 0.845 (224/265) | 19.4 | 0.0977 | 0.638 (224/351) |
| 0.9 | 0.777 (206/265) | 12.3 | 0.0591 | 0.72 (206/286) |
| 0.95 | 0.694 (184/265) | 5.76 | 0.0295 | 0.825 (184/223) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.151 (8/53) | 359 | 2 | 0.0141 (8/568) |
| 0.05 | 0.849 (45/53) | 72 | 0.807 | 0.238 (45/189) |
| 0.1 | 0.925 (49/53) | 61.5 | 0.5 | 0.329 (49/149) |
| 0.2 | 0.925 (49/53) | 52.4 | 0.352 | 0.389 (49/126) |
| 0.3 | 0.962 (51/53) | 47.1 | 0.25 | 0.451 (51/113) |
| 0.4 | 0.962 (51/53) | 36.7 | 0.136 | 0.548 (51/93) |
| 0.5 | 0.943 (50/53) | 19.6 | 0.102 | 0.658 (50/76) |
| 0.6 | 0.868 (46/53) | 15.7 | 0.0682 | 0.697 (46/66) |
| 0.7 | 0.792 (42/53) | 11.8 | 0.0568 | 0.737 (42/57) |
| 0.8 | 0.755 (40/53) | 3.93 | 0.0227 | 0.87 (40/46) |
| 0.9 | 0.717 (38/53) | 1.31 | 0 | 0.974 (38/39) |
| 0.95 | 0.623 (33/53) | 1.31 | 0 | 0.971 (33/34) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.136 (36/265) | 359 | 2 | 0.0127 (36/2842) |
| 0.05 | 0.838 (222/265) | 67.8 | 0.827 | 0.236 (222/941) |
| 0.1 | 0.97 (257/265) | 53.4 | 0.434 | 0.378 (257/680) |
| 0.2 | 0.947 (251/265) | 40.1 | 0.257 | 0.476 (251/527) |
| 0.3 | 0.917 (243/265) | 31.4 | 0.175 | 0.544 (243/447) |
| 0.4 | 0.898 (238/265) | 24.9 | 0.141 | 0.592 (238/402) |
| 0.5 | 0.883 (234/265) | 19.6 | 0.111 | 0.646 (234/362) |
| 0.6 | 0.868 (230/265) | 13.9 | 0.0864 | 0.71 (230/324) |
| 0.7 | 0.823 (218/265) | 11.5 | 0.0682 | 0.744 (218/293) |
| 0.8 | 0.766 (203/265) | 8.12 | 0.0455 | 0.799 (203/254) |
| 0.9 | 0.698 (185/265) | 2.36 | 0.00909 | 0.934 (185/198) |
| 0.95 | 0.57 (151/265) | 1.31 | 0.00227 | 0.962 (151/157) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test581_20261201_192539_385554` | walking | sala_rodrigo | 53 | 5/5 | 5.3, 17.8 ×3, 30.8 ×4, 41.6, 55.3, 69.1 ×2, 74.2, 82.1, 83.6, 95.6 ×4, 107.4 ×3, 109.3, 124.5 ×3, 137.1 ×2, 152.5 ×5, 166.1 ×2, 177.7 ×3, 190.1 ×3, 203.1, 240.5 ×3, 245.3, 255.9, 268.9, 281.0 ×3, 283.0, 294.1 |
| `test580_20261201_191841_067420` | walking | sala_rodrigo | 38 | 5/5 | 20.1 ×3, 22.1 ×2, 32.1 ×2, 69.8 ×2, 80.0, 95.1 ×2, 99.4, 108.1 ×2, 124.5 ×3, 138.8, 161.9 ×3, 168.8, 178.4 ×2, 193.7 ×4, 200.2, 219.7, 235.3, 248.0 ×2, 261.4, 266.2, 275.1, 280.4 |
| `test405_20261201_133601_171580` | random | cozinha_mateus | 20 | 5/5 | 7.7, 80.5, 88.6, 151.5, 158.9, 162.1, 165.2, 184.4, 222.4 ×2, 225.7, 242.0 ×2, 263.1, 272.5, 330.5, 361.7, 363.2, 381.7, 392.0 |
| `test224_20261122_172340_777847` | random | sala_hugo | 19 | 5/5 | 11.1 ×5, 30.1 ×4, 77.5 ×3, 350.7, 531.9, 535.3 ×2, 665.3, 740.6 ×2 |
| `test403_20261201_123149_651536` | random | cozinha_mateus | 18 | 5/5 | 8.5, 77.5 ×2, 130.9, 257.3, 261.7, 371.1, 484.4, 489.7, 491.8, 500.9, 529.5 ×2, 537.7, 546.3, 571.6 ×2, 590.2 |
| `test278_20261125_165916_864906` | chores | academy_3 | 16 | 5/5 | 26.0, 41.8, 45.7, 67.3, 80.1 ×3, 95.8, 119.8, 123.4 ×2, 134.7 ×2, 142.6, 151.5, 160.6 |
| `test228_20261124_185154_299126` | random | academy_3 | 15 | 5/5 | 5.6 ×2, 67.2 ×3, 83.2 ×2, 112.1, 129.2 ×4, 380.2, 506.0, 581.6 |
| `test227_20261124_183834_557085` | random | academy_3 | 14 | 5/5 | 38.5 ×4, 231.4, 243.9, 311.3, 327.9, 397.0, 514.4, 551.8, 586.6 ×2, 589.3 |
| `test955_20261206_175417_117086` | random | sala_hugo | 13 | 5/5 | 68.9 ×4, 102.7 ×2, 463.0, 590.7, 592.2 ×3, 620.5, 781.5 |
| `test226_20261124_183126_155659` | random | academy_3 | 11 | 5/5 | 13.0, 20.0, 122.5 ×5, 187.3, 203.8, 223.3 ×2 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 9 | 4/5 | 10.3 ×3, 11.6, 106.9, 248.8 ×2, 269.1, 286.6 |
| `test277_20261125_165552_470082` | chores | academy_3 | 8 | 4/5 | 9.7, 32.5 ×3, 65.3, 113.3 ×2, 115.0 |
| `test477_20261201_152110_802749` | walking | cozinha_mateus | 8 | 3/5 | 61.5, 114.5, 269.8, 332.9, 385.5, 396.8, 518.5, 532.4 |
| `test402_20261201_121354_007415` | random | cozinha_mateus | 7 | 4/5 | 190.1, 191.6, 456.5, 582.8 ×4 |
| `test175_20261122_113159_274478` | door_slam | sala_hugo | 5 | 5/5 | 7.0 ×5 |
| `test292_20261125_175350_836907` | lie_down_fast | academy_3 | 5 | 5/5 | 9.6 ×5 |
| `test301_20261125_180107_940304` | lie_down_fast | academy_3 | 5 | 5/5 | 8.6 ×5 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 5 | 5/5 | 9.1 ×4, 11.6 |
| `test430_20261201_142426_834974` | lie_down_fast | cozinha_mateus | 5 | 5/5 | 8.0 ×4, 10.6 |
| `test454_20261201_145408_283311` | stumble_recovered | cozinha_mateus | 5 | 5/5 | 8.0 ×5 |

161 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test223_20261122_171113_786310` | chores | sala_hugo | 2 | 13.0 ×2 |
| `test938_20261206_172012_424648` | stumble_recovered | sala_hugo | 2 | 7.0 ×2 |
| `test110_20261121_194050_742591` | lie_down_fast | sala_hugo | 1 | 10.9 |
| `test226_20261124_183126_155659` | random | academy_3 | 1 | 123.9 |
| `test227_20261124_183834_557085` | random | academy_3 | 1 | 43.3 |
| `test405_20261201_133601_171580` | random | cozinha_mateus | 1 | 227.8 |
| `test460_20261201_145916_012101` | crouch_kneel | cozinha_mateus | 1 | 10.6 |
| `test581_20261201_192539_385554` | walking | sala_rodrigo | 1 | 154.4 |
| `test584_20261201_194810_618802` | chores | sala_rodrigo | 1 | 112.9 |
| `test596_20261201_201639_916631` | lie_down_fast | sala_rodrigo | 1 | 13.7 |
| `test762_20261202_151336_524021` | drop_object | cozinha_mateus | 1 | 6.3 |
| `test765_20261202_151824_614691` | door_pass | cozinha_mateus | 1 | 15.2 |
| `test771_20261202_152058_715591` | door_pass | cozinha_mateus | 1 | 14.2 |
| `test793_20261202_155618_945663` | chores | cozinha_mateus | 1 | 218.5 |
| `test905_20261206_165356_463737` | lie_down_fast | sala_hugo | 1 | 11.8 |
| `test907_20261206_165504_408089` | lie_down_fast | sala_hugo | 1 | 10.6 |

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.818 (36/44) | 3.42 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 6, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 5, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 0} | 0.682 | n/a |
| fold 1/5 | 1 | 0.7 | 0.773 (34/44) | 1.71 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.673 | n/a |
| fold 1/5 | 2 | 0.7 | 0.773 (34/44) | 5.12 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 6, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.643 | n/a |
| fold 1/5 | 3 | 0.7 | 0.773 (34/44) | 3.42 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 4, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 5, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.636 | n/a |
| fold 1/5 | 4 | 0.7 | 0.818 (36/44) | 6.83 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 3, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 6, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 6, 'sitting': 0, 'stand_up_fast': 2, 'standing': 0, 'stumble_recovered': 4, 'vigorous': 0, 'walking': 0} | 0.663 | n/a |
| fold 2/5 | 0 | 0.7 | 0.711 (32/45) | 5.15 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 6, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.716 | n/a |
| fold 2/5 | 1 | 0.7 | 0.8 (36/45) | 13.7 | {'bend_pickup': 1, 'chores': 3, 'crouch_kneel': 3, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 13, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.747 | n/a |
| fold 2/5 | 2 | 0.7 | 0.822 (37/45) | 6.86 | {'bend_pickup': 1, 'chores': 1, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 7, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.759 | n/a |
| fold 2/5 | 3 | 0.7 | 0.822 (37/45) | 10.3 | {'bend_pickup': 1, 'chores': 1, 'crouch_kneel': 5, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 9, 'sit_abrupt': 3, 'sitting': 1, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.723 | n/a |
| fold 2/5 | 4 | 0.7 | 0.844 (38/45) | 20.6 | {'bend_pickup': 1, 'chores': 4, 'crouch_kneel': 3, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 18, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 2} | 0.682 | n/a |
| fold 3/5 | 0 | 0.7 | 0.773 (34/44) | 5.13 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 4, 'vigorous': 0} | 0.751 | n/a |
| fold 3/5 | 1 | 0.7 | 0.886 (39/44) | 8.54 | {'bend_pickup': 1, 'chores': 7, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.765 | n/a |
| fold 3/5 | 2 | 0.7 | 0.727 (32/44) | 7.69 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.783 | n/a |
| fold 3/5 | 3 | 0.7 | 0.75 (33/44) | 5.13 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.753 | n/a |
| fold 3/5 | 4 | 0.7 | 0.841 (37/44) | 4.27 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.771 | n/a |
| fold 4/5 | 0 | 0.7 | 0.841 (37/44) | 13.8 | {'bend_pickup': 0, 'crouch_kneel': 3, 'door_pass': 1, 'door_slam': 4, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 4, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 12} | 0.812 | n/a |
| fold 4/5 | 1 | 0.7 | 0.841 (37/44) | 21.5 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'lying': 0, 'random': 7, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 18} | 0.798 | n/a |
| fold 4/5 | 2 | 0.7 | 0.932 (41/44) | 22.4 | {'bend_pickup': 0, 'crouch_kneel': 3, 'door_pass': 1, 'door_slam': 1, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'lying': 0, 'random': 9, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 4, 'vigorous': 0, 'walking': 17} | 0.853 | n/a |
| fold 4/5 | 3 | 0.7 | 0.841 (37/44) | 24.9 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 2, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'random': 9, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 20} | 0.789 | n/a |
| fold 4/5 | 4 | 0.7 | 0.932 (41/44) | 29.2 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 1, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'lying': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 28} | 0.804 | n/a |
| fold 5/5 | 0 | 0.7 | 0.773 (34/44) | 0.86 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 2, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.75 | n/a |
| fold 5/5 | 1 | 0.7 | 0.773 (34/44) | 6.02 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 2, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 4, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 3} | 0.799 | n/a |
| fold 5/5 | 2 | 0.7 | 0.773 (34/44) | 8.6 | {'bend_pickup': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 8} | 0.797 | n/a |
| fold 5/5 | 3 | 0.7 | 0.818 (36/44) | 2.58 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 2, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 1, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.812 | n/a |
| fold 5/5 | 4 | 0.7 | 0.773 (34/44) | 3.44 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 2, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 4, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 2} | 0.808 | n/a |
| fold 1/5 | 1000 (student) | 0.7 | 0.659 (29/44) | 2.56 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.74 | n/a |
| fold 1/5 | 1001 (student) | 0.7 | 0.705 (31/44) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.764 | n/a |
| fold 1/5 | 1002 (student) | 0.7 | 0.682 (30/44) | 1.71 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.787 | n/a |
| fold 1/5 | 1003 (student) | 0.7 | 0.682 (30/44) | 1.71 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.718 | n/a |
| fold 1/5 | 1004 (student) | 0.7 | 0.705 (31/44) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.729 | n/a |
| fold 2/5 | 1000 (student) | 0.7 | 0.756 (34/45) | 0.858 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.82 | n/a |
| fold 2/5 | 1001 (student) | 0.7 | 0.711 (32/45) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.819 | n/a |
| fold 2/5 | 1002 (student) | 0.7 | 0.8 (36/45) | 1.72 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.784 | n/a |
| fold 2/5 | 1003 (student) | 0.7 | 0.844 (38/45) | 0.858 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.836 | n/a |
| fold 2/5 | 1004 (student) | 0.7 | 0.778 (35/45) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.83 | n/a |
| fold 3/5 | 1000 (student) | 0.7 | 0.568 (25/44) | 2.56 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.802 | n/a |
| fold 3/5 | 1001 (student) | 0.7 | 0.659 (29/44) | 0.854 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 4, 'vigorous': 0} | 0.842 | n/a |
| fold 3/5 | 1002 (student) | 0.7 | 0.818 (36/44) | 3.42 | {'bend_pickup': 1, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.832 | n/a |
| fold 3/5 | 1003 (student) | 0.7 | 0.795 (35/44) | 3.42 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0} | 0.806 | n/a |
| fold 3/5 | 1004 (student) | 0.7 | 0.614 (27/44) | 2.56 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.803 | n/a |
| fold 4/5 | 1000 (student) | 0.7 | 0.864 (38/44) | 5.16 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 3} | 0.875 | n/a |
| fold 4/5 | 1001 (student) | 0.7 | 0.795 (35/44) | 9.46 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 10} | 0.832 | n/a |
| fold 4/5 | 1002 (student) | 0.7 | 0.886 (39/44) | 19.8 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 5, 'vigorous': 0, 'walking': 18} | 0.814 | n/a |
| fold 4/5 | 1003 (student) | 0.7 | 0.841 (37/44) | 8.6 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 7} | 0.846 | n/a |
| fold 4/5 | 1004 (student) | 0.7 | 0.75 (33/44) | 5.16 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 5} | 0.848 | n/a |
| fold 5/5 | 1000 (student) | 0.7 | 0.705 (31/44) | 1.72 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.838 | n/a |
| fold 5/5 | 1001 (student) | 0.7 | 0.795 (35/44) | 3.44 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.832 | n/a |
| fold 5/5 | 1002 (student) | 0.7 | 0.773 (34/44) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.86 | n/a |
| fold 5/5 | 1003 (student) | 0.7 | 0.705 (31/44) | 3.44 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.823 | n/a |
| fold 5/5 | 1004 (student) | 0.7 | 0.727 (32/44) | 1.72 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.841 | n/a |
