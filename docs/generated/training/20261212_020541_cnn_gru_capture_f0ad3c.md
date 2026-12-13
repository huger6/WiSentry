# Training run `20261212_020541_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2, 3, 4]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 714 captures, 221 fall events
- Rooms: room_hugo, academy_3, kitchen_mateus, room_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 4.63 ms; train throughput: 2.38e+04 windows/s
- Augmentation: time stretch 0.2; gain sigma / noise 0.2 / 0.05
- Distillation: each fold also trains one student per seed on the mean probability of its 5 seed models (teacher share 0.7); the final model is a student

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.729 (806/1105) | 6.31 over 5.83 h (29.2 h summed over seeds) | 0.724 ± 0.0555 | 1.17 |

Seed spread: models of the same fold differ by 0.0618 in fall recall, 2.14 false alarms per hour and 0.0389 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.381 (421/1105) | 355 | 1.89 | 0.025 (421/16831) |
| 0.05 | 0.882 (975/1105) | 64.4 | 0.526 | 0.23 (975/4244) |
| 0.1 | 0.869 (960/1105) | 32.9 | 0.306 | 0.354 (960/2710) |
| 0.2 | 0.83 (917/1105) | 20.7 | 0.202 | 0.449 (917/2043) |
| 0.3 | 0.814 (899/1105) | 15.8 | 0.162 | 0.506 (899/1778) |
| 0.4 | 0.79 (873/1105) | 13.3 | 0.144 | 0.535 (873/1633) |
| 0.5 | 0.776 (858/1105) | 11 | 0.126 | 0.57 (858/1504) |
| 0.6 | 0.764 (844/1105) | 9.47 | 0.114 | 0.599 (844/1408) |
| 0.7 | 0.748 (827/1105) | 7.79 | 0.102 | 0.633 (827/1306) |
| 0.8 | 0.729 (806/1105) | 6.31 | 0.0851 | 0.673 (806/1197) |
| 0.9 | 0.684 (756/1105) | 3.88 | 0.0618 | 0.745 (756/1015) |
| 0.95 | 0.595 (658/1105) | 2.09 | 0.0316 | 0.83 (658/793) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 5 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.81 (single models: 0.724).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.357 (79/221) | 356 | 1.89 | 0.0234 (79/3374) |
| 0.05 | 0.891 (197/221) | 72.5 | 0.636 | 0.206 (197/956) |
| 0.1 | 0.905 (200/221) | 40.5 | 0.419 | 0.306 (200/654) |
| 0.2 | 0.905 (200/221) | 23.2 | 0.291 | 0.416 (200/481) |
| 0.3 | 0.864 (191/221) | 14.9 | 0.162 | 0.528 (191/362) |
| 0.4 | 0.833 (184/221) | 9.6 | 0.114 | 0.613 (184/300) |
| 0.5 | 0.805 (178/221) | 5.32 | 0.0686 | 0.73 (178/244) |
| 0.6 | 0.751 (166/221) | 2.06 | 0.0526 | 0.814 (166/204) |
| 0.7 | 0.692 (153/221) | 1.03 | 0.0343 | 0.874 (153/175) |
| 0.8 | 0.62 (137/221) | 0.171 | 0.0275 | 0.913 (137/150) |
| 0.9 | 0.502 (111/221) | 0 | 0.00915 | 0.965 (111/115) |
| 0.95 | 0.43 (95/221) | 0 | 0.00686 | 0.969 (95/98) |

## Distilled students

One student per seed and fold, trained on the same captures as the seed models. Its target is 0.7 × the mean probability of the fold's 5 seed models (computed on the same augmented windows) + 0.3 × the label. Each student is a single network, as the receiver runs it: compare it with the seed models' pooled results and operating points above, and with the seed ensemble it imitates.

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.662 (732/1105) | 3.16 over 5.83 h (29.2 h summed over seeds) | 0.773 ± 0.0434 | 1.23 |

Seed spread: models of the same fold differ by 0.0499 in fall recall, 1.42 false alarms per hour and 0.0303 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

Operating points of the students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.365 (403/1105) | 357 | 1.89 | 0.0239 (403/16877) |
| 0.05 | 0.895 (989/1105) | 62.7 | 0.611 | 0.224 (989/4422) |
| 0.1 | 0.906 (1001/1105) | 26.2 | 0.303 | 0.394 (1001/2538) |
| 0.2 | 0.862 (953/1105) | 15 | 0.19 | 0.508 (953/1877) |
| 0.3 | 0.833 (920/1105) | 11.7 | 0.141 | 0.565 (920/1628) |
| 0.4 | 0.811 (896/1105) | 10.1 | 0.11 | 0.608 (896/1474) |
| 0.5 | 0.786 (869/1105) | 8.23 | 0.0943 | 0.644 (869/1349) |
| 0.6 | 0.756 (835/1105) | 6.52 | 0.0778 | 0.683 (835/1223) |
| 0.7 | 0.719 (794/1105) | 4.66 | 0.0581 | 0.736 (794/1079) |
| 0.8 | 0.662 (732/1105) | 3.16 | 0.0371 | 0.795 (732/921) |
| 0.9 | 0.541 (598/1105) | 1.34 | 0.0156 | 0.883 (598/677) |
| 0.95 | 0.396 (438/1105) | 0.412 | 0.00549 | 0.944 (438/464) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.409 (133/325) | 354 | 1.89 | 0.035 (133/3798) |
| 0.05 | 0.855 (278/325) | 68.9 | 0.459 | 0.269 (278/1032) |
| 0.1 | 0.868 (282/325) | 33.4 | 0.251 | 0.42 (282/672) |
| 0.2 | 0.855 (278/325) | 22.2 | 0.176 | 0.511 (278/544) |
| 0.3 | 0.846 (275/325) | 17.3 | 0.147 | 0.562 (275/489) |
| 0.4 | 0.818 (266/325) | 14.5 | 0.141 | 0.582 (266/457) |
| 0.5 | 0.794 (258/325) | 11.7 | 0.127 | 0.614 (258/420) |
| 0.6 | 0.785 (255/325) | 10.3 | 0.116 | 0.641 (255/398) |
| 0.7 | 0.775 (252/325) | 7.81 | 0.1 | 0.687 (252/367) |
| 0.8 | 0.76 (247/325) | 6.25 | 0.0857 | 0.726 (247/340) |
| 0.9 | 0.714 (232/325) | 3.91 | 0.0694 | 0.781 (232/297) |
| 0.95 | 0.6 (195/325) | 1.87 | 0.051 | 0.833 (195/234) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.4 (26/65) | 355 | 1.9 | 0.0341 (26/762) |
| 0.05 | 0.877 (57/65) | 75 | 0.582 | 0.247 (57/231) |
| 0.1 | 0.908 (59/65) | 43.7 | 0.398 | 0.351 (59/168) |
| 0.2 | 0.938 (61/65) | 22.7 | 0.276 | 0.48 (61/127) |
| 0.3 | 0.908 (59/65) | 16.4 | 0.133 | 0.596 (59/99) |
| 0.4 | 0.877 (57/65) | 7.81 | 0.0918 | 0.704 (57/81) |
| 0.5 | 0.877 (57/65) | 4.69 | 0.0612 | 0.792 (57/72) |
| 0.6 | 0.8 (52/65) | 2.34 | 0.051 | 0.825 (52/63) |
| 0.7 | 0.677 (44/65) | 1.56 | 0.0408 | 0.863 (44/51) |
| 0.8 | 0.631 (41/65) | 0 | 0.0408 | 0.911 (41/45) |
| 0.9 | 0.477 (31/65) | 0 | 0.0204 | 0.939 (31/33) |
| 0.95 | 0.4 (26/65) | 0 | 0.0204 | 0.929 (26/28) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.397 (129/325) | 355 | 1.9 | 0.0339 (129/3810) |
| 0.05 | 0.874 (284/325) | 64.2 | 0.543 | 0.269 (284/1056) |
| 0.1 | 0.902 (293/325) | 28.3 | 0.233 | 0.46 (293/637) |
| 0.2 | 0.908 (295/325) | 16.9 | 0.145 | 0.585 (295/504) |
| 0.3 | 0.877 (285/325) | 12.8 | 0.114 | 0.633 (285/450) |
| 0.4 | 0.858 (279/325) | 11.6 | 0.1 | 0.661 (279/422) |
| 0.5 | 0.815 (265/325) | 9.37 | 0.0898 | 0.692 (265/383) |
| 0.6 | 0.791 (257/325) | 7.81 | 0.0796 | 0.724 (257/355) |
| 0.7 | 0.748 (243/325) | 5.31 | 0.0694 | 0.762 (243/319) |
| 0.8 | 0.692 (225/325) | 3.75 | 0.0531 | 0.795 (225/283) |
| 0.9 | 0.557 (181/325) | 1.25 | 0.0245 | 0.892 (181/203) |
| 0.95 | 0.388 (126/325) | 0.469 | 0.0102 | 0.933 (126/135) |

### kitchen_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.492 (128/260) | 353 | 2 | 0.034 (128/3770) |
| 0.05 | 0.915 (238/260) | 115 | 0.63 | 0.182 (238/1307) |
| 0.1 | 0.808 (210/260) | 62.7 | 0.4 | 0.257 (210/817) |
| 0.2 | 0.662 (172/260) | 38 | 0.269 | 0.311 (172/553) |
| 0.3 | 0.619 (161/260) | 29.1 | 0.202 | 0.356 (161/452) |
| 0.4 | 0.569 (148/260) | 24.9 | 0.178 | 0.369 (148/401) |
| 0.5 | 0.558 (145/260) | 20.5 | 0.157 | 0.405 (145/358) |
| 0.6 | 0.531 (138/260) | 16.1 | 0.146 | 0.434 (138/318) |
| 0.7 | 0.492 (128/260) | 12.7 | 0.133 | 0.46 (128/278) |
| 0.8 | 0.469 (122/260) | 10.5 | 0.108 | 0.498 (122/245) |
| 0.9 | 0.415 (108/260) | 5.16 | 0.0774 | 0.607 (108/178) |
| 0.95 | 0.331 (86/260) | 2.5 | 0.0323 | 0.735 (86/117) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.442 (23/52) | 355 | 2 | 0.0304 (23/756) |
| 0.05 | 0.981 (51/52) | 130 | 0.742 | 0.173 (51/295) |
| 0.1 | 0.904 (47/52) | 70.4 | 0.516 | 0.246 (47/191) |
| 0.2 | 0.769 (40/52) | 43.8 | 0.398 | 0.292 (40/137) |
| 0.3 | 0.673 (35/52) | 28.9 | 0.194 | 0.376 (35/93) |
| 0.4 | 0.577 (30/52) | 18 | 0.14 | 0.435 (30/69) |
| 0.5 | 0.519 (27/52) | 10.9 | 0.0968 | 0.529 (27/51) |
| 0.6 | 0.442 (23/52) | 4.69 | 0.0753 | 0.639 (23/36) |
| 0.7 | 0.404 (21/52) | 1.56 | 0.0538 | 0.75 (21/28) |
| 0.8 | 0.365 (19/52) | 0 | 0.0323 | 0.864 (19/22) |
| 0.9 | 0.269 (14/52) | 0 | 0.0108 | 0.933 (14/15) |
| 0.95 | 0.192 (10/52) | 0 | 0.0108 | 0.909 (10/11) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.485 (126/260) | 356 | 2 | 0.0333 (126/3787) |
| 0.05 | 0.985 (256/260) | 109 | 0.716 | 0.192 (256/1330) |
| 0.1 | 0.869 (226/260) | 44.1 | 0.432 | 0.31 (226/729) |
| 0.2 | 0.708 (184/260) | 21.7 | 0.299 | 0.385 (184/478) |
| 0.3 | 0.646 (168/260) | 15.3 | 0.206 | 0.448 (168/375) |
| 0.4 | 0.608 (158/260) | 11.6 | 0.151 | 0.508 (158/311) |
| 0.5 | 0.588 (153/260) | 9.38 | 0.135 | 0.541 (153/283) |
| 0.6 | 0.538 (140/260) | 5.94 | 0.0989 | 0.609 (140/230) |
| 0.7 | 0.481 (125/260) | 3.75 | 0.071 | 0.676 (125/185) |
| 0.8 | 0.396 (103/260) | 2.03 | 0.043 | 0.746 (103/138) |
| 0.9 | 0.258 (67/260) | 0.782 | 0.0108 | 0.859 (67/78) |
| 0.95 | 0.154 (40/260) | 0 | 0.0043 | 0.952 (40/42) |

### room_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.439 (112/255) | 357 | 1.76 | 0.0174 (112/6436) |
| 0.05 | 0.988 (252/255) | 40.6 | 0.499 | 0.214 (252/1177) |
| 0.1 | 0.969 (247/255) | 17.2 | 0.268 | 0.358 (247/689) |
| 0.2 | 0.953 (243/255) | 9.65 | 0.171 | 0.478 (243/508) |
| 0.3 | 0.945 (241/255) | 7.18 | 0.135 | 0.544 (241/443) |
| 0.4 | 0.941 (240/255) | 5.82 | 0.118 | 0.587 (240/409) |
| 0.5 | 0.933 (238/255) | 4.86 | 0.101 | 0.625 (238/381) |
| 0.6 | 0.91 (232/255) | 4.46 | 0.0911 | 0.641 (232/362) |
| 0.7 | 0.894 (228/255) | 3.75 | 0.0797 | 0.671 (228/340) |
| 0.8 | 0.871 (222/255) | 2.87 | 0.0696 | 0.707 (222/314) |
| 0.9 | 0.82 (209/255) | 1.99 | 0.0481 | 0.766 (209/273) |
| 0.95 | 0.733 (187/255) | 1.04 | 0.0241 | 0.85 (187/220) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.412 (21/51) | 358 | 1.76 | 0.0163 (21/1290) |
| 0.05 | 1 (51/51) | 44.6 | 0.589 | 0.195 (51/262) |
| 0.1 | 0.98 (50/51) | 21.1 | 0.354 | 0.307 (50/163) |
| 0.2 | 0.98 (50/51) | 9.97 | 0.228 | 0.446 (50/112) |
| 0.3 | 0.98 (50/51) | 5.58 | 0.158 | 0.562 (50/89) |
| 0.4 | 0.98 (50/51) | 5.18 | 0.114 | 0.617 (50/81) |
| 0.5 | 0.961 (49/51) | 2.79 | 0.0443 | 0.778 (49/63) |
| 0.6 | 0.941 (48/51) | 0.797 | 0.038 | 0.857 (48/56) |
| 0.7 | 0.882 (45/51) | 0.797 | 0.0253 | 0.882 (45/51) |
| 0.8 | 0.804 (41/51) | 0.399 | 0.0253 | 0.891 (41/46) |
| 0.9 | 0.667 (34/51) | 0 | 0.00633 | 0.971 (34/35) |
| 0.95 | 0.549 (28/51) | 0 | 0 | 1 (28/28) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.42 (107/255) | 358 | 1.76 | 0.0166 (107/6446) |
| 0.05 | 1 (255/255) | 40.8 | 0.58 | 0.204 (255/1250) |
| 0.1 | 0.976 (249/255) | 14 | 0.263 | 0.389 (249/640) |
| 0.2 | 0.957 (244/255) | 7.49 | 0.154 | 0.527 (244/463) |
| 0.3 | 0.941 (240/255) | 5.74 | 0.113 | 0.596 (240/403) |
| 0.4 | 0.922 (235/255) | 5.1 | 0.0835 | 0.64 (235/367) |
| 0.5 | 0.914 (233/255) | 4.31 | 0.0709 | 0.675 (233/345) |
| 0.6 | 0.886 (226/255) | 3.75 | 0.057 | 0.706 (226/320) |
| 0.7 | 0.863 (220/255) | 2.87 | 0.0342 | 0.772 (220/285) |
| 0.8 | 0.816 (208/255) | 1.99 | 0.0177 | 0.842 (208/247) |
| 0.9 | 0.698 (178/255) | 0.797 | 0.00759 | 0.913 (178/195) |
| 0.95 | 0.514 (131/255) | 0.239 | 0.00127 | 0.97 (131/135) |

### room_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.181 (48/265) | 355 | 2 | 0.017 (48/2827) |
| 0.05 | 0.781 (207/265) | 50.3 | 0.539 | 0.284 (207/728) |
| 0.1 | 0.834 (221/265) | 33.3 | 0.336 | 0.415 (221/532) |
| 0.2 | 0.845 (224/265) | 25.4 | 0.218 | 0.511 (224/438) |
| 0.3 | 0.838 (222/265) | 19.4 | 0.182 | 0.563 (222/394) |
| 0.4 | 0.826 (219/265) | 16.8 | 0.157 | 0.598 (219/366) |
| 0.5 | 0.819 (217/265) | 14.4 | 0.139 | 0.629 (217/345) |
| 0.6 | 0.826 (219/265) | 13.4 | 0.118 | 0.664 (219/330) |
| 0.7 | 0.826 (219/265) | 12.8 | 0.109 | 0.682 (219/321) |
| 0.8 | 0.811 (215/265) | 10.7 | 0.0886 | 0.721 (215/298) |
| 0.9 | 0.781 (207/265) | 7.86 | 0.0614 | 0.775 (207/267) |
| 0.95 | 0.717 (190/265) | 5.24 | 0.0227 | 0.856 (190/222) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.17 (9/53) | 356 | 2 | 0.0159 (9/566) |
| 0.05 | 0.717 (38/53) | 64.2 | 0.67 | 0.226 (38/168) |
| 0.1 | 0.83 (44/53) | 48.4 | 0.455 | 0.333 (44/132) |
| 0.2 | 0.925 (49/53) | 32.7 | 0.307 | 0.467 (49/105) |
| 0.3 | 0.887 (47/53) | 19.6 | 0.17 | 0.58 (47/81) |
| 0.4 | 0.887 (47/53) | 13.1 | 0.114 | 0.681 (47/69) |
| 0.5 | 0.849 (45/53) | 5.24 | 0.0909 | 0.776 (45/58) |
| 0.6 | 0.811 (43/53) | 1.31 | 0.0568 | 0.878 (43/49) |
| 0.7 | 0.811 (43/53) | 0 | 0.0227 | 0.956 (43/45) |
| 0.8 | 0.679 (36/53) | 0 | 0.0114 | 0.973 (36/37) |
| 0.9 | 0.604 (32/53) | 0 | 0 | 1 (32/32) |
| 0.95 | 0.585 (31/53) | 0 | 0 | 1 (31/31) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.155 (41/265) | 357 | 2 | 0.0145 (41/2834) |
| 0.05 | 0.732 (194/265) | 54.2 | 0.63 | 0.247 (194/786) |
| 0.1 | 0.879 (233/265) | 33 | 0.318 | 0.438 (233/532) |
| 0.2 | 0.868 (230/265) | 25.4 | 0.191 | 0.532 (230/432) |
| 0.3 | 0.857 (227/265) | 23 | 0.15 | 0.568 (227/400) |
| 0.4 | 0.845 (224/265) | 21.5 | 0.127 | 0.599 (224/374) |
| 0.5 | 0.823 (218/265) | 17.3 | 0.0977 | 0.645 (218/338) |
| 0.6 | 0.8 (212/265) | 14.4 | 0.0909 | 0.667 (212/318) |
| 0.7 | 0.777 (206/265) | 11 | 0.075 | 0.71 (206/290) |
| 0.8 | 0.74 (196/265) | 7.86 | 0.0477 | 0.775 (196/253) |
| 0.9 | 0.649 (172/265) | 4.19 | 0.025 | 0.856 (172/201) |
| 0.95 | 0.532 (141/265) | 1.57 | 0.00909 | 0.928 (141/152) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test405_20261201_133601_171580` | random | kitchen_mateus | 26 | 5/5 | 9.7, 74.5 ×2, 80.5 ×2, 89.1 ×2, 128.5, 150.3, 151.7 ×2, 165.2 ×2, 210.1, 241.3 ×2, 276.3, 285.2, 329.3, 330.8, 340.6, 349.5, 362.2 ×2, 391.0, 417.7 |
| `test581_20261201_192539_385554` | walking | room_rodrigo | 22 | 5/5 | 5.3 ×2, 18.1, 41.8, 48.8, 74.0, 108.8, 137.1 ×2, 139.5, 153.9 ×2, 165.8 ×2, 177.7, 202.9, 210.1, 245.3 ×2, 281.5 ×3 |
| `test580_20261201_191841_067420` | walking | room_rodrigo | 18 | 5/5 | 36.3, 69.7, 108.8, 123.9, 177.5 ×2, 182.2, 183.9, 193.9 ×2, 247.5, 260.9 ×3, 263.1, 275.6 ×2, 298.4 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 15 | 5/5 | 8.8 ×3, 77.8, 131.2 ×2, 262.1, 365.6, 380.7, 489.9, 555.4, 572.6 ×2, 589.9 ×2 |
| `test224_20261122_172340_777847` | random | room_hugo | 14 | 5/5 | 11.5 ×2, 28.6, 30.6 ×3, 77.4 ×3, 535.4 ×2, 740.8 ×3 |
| `test278_20261125_165916_864906` | chores | academy_3 | 12 | 3/5 | 7.7, 19.1 ×2, 80.9 ×2, 95.3, 118.6, 125.8 ×2, 142.6 ×2, 160.6 |
| `test477_20261201_152110_802749` | walking | kitchen_mateus | 12 | 5/5 | 37.7, 39.9, 61.5 ×2, 139.0, 242.7, 270.1, 288.5, 332.9, 367.5, 385.0, 518.5 |
| `test955_20261206_175417_117086` | random | room_hugo | 9 | 5/5 | 68.6 ×4, 80.0 ×2, 92.2, 101.1, 102.3 |
| `test223_20261122_171113_786310` | chores | room_hugo | 7 | 4/5 | 10.1, 11.3, 107.8, 269.3 ×2, 287.5 ×2 |
| `test226_20261124_183126_155659` | random | academy_3 | 7 | 4/5 | 13.1 ×2, 123.2 ×4, 223.0 |
| `test228_20261124_185154_299126` | random | academy_3 | 7 | 5/5 | 5.6, 67.1 ×4, 127.5, 443.3 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 7 | 3/5 | 189.9 ×3, 456.5 ×2, 579.4, 583.0 |
| `test793_20261202_155618_945663` | chores | kitchen_mateus | 6 | 5/5 | 21.4, 23.0 ×2, 216.4 ×3 |
| `test175_20261122_113159_274478` | door_slam | room_hugo | 5 | 5/5 | 6.8 ×5 |
| `test301_20261125_180107_940304` | lie_down_fast | academy_3 | 5 | 5/5 | 8.8 ×5 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 5 | 5/5 | 9.1 ×5 |
| `test430_20261201_142426_834974` | lie_down_fast | kitchen_mateus | 5 | 5/5 | 8.6 ×5 |
| `test474_20261201_151420_427090` | bend_pickup | kitchen_mateus | 5 | 5/5 | 9.4, 11.5 ×4 |
| `test703_20261202_182646_007132` | sit_abrupt | academy_3 | 5 | 5/5 | 9.0 ×5 |
| `test122_20261121_194920_414880` | sit_abrupt | room_hugo | 4 | 4/5 | 7.7, 15.5 ×3 |

122 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test227_20261124_183834_557085` | random | academy_3 | 5 | 38.5, 165.2, 212.9, 383.1, 466.9, 632.0 |
| `test129_20261122_103708_215117` | sit_abrupt | room_hugo | 4 | 9.9 ×4 |
| `test220_20261122_152816_571072` | random | room_hugo | 3 | 278.5 ×2, 289.3, 293.1 |
| `test228_20261124_185154_299126` | random | academy_3 | 4 | 111.9, 129.4, 427.5, 443.3 |
| `test277_20261125_165552_470082` | chores | academy_3 | 4 | 32.2, 38.3 ×2, 68.5 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 3 | 61.7, 129.7, 582.8, 766.5 |
| `test423_20261201_141859_264270` | lie_down_fast | kitchen_mateus | 4 | 11.8 ×3, 19.7 |
| `test762_20261202_151336_524021` | drop_object | kitchen_mateus | 3 | 5.6 ×3 |
| `test955_20261206_175417_117086` | random | room_hugo | 3 | 69.4, 104.3 ×2 |
| `test223_20261122_171113_786310` | chores | room_hugo | 2 | 167.6, 215.8 |
| `test278_20261125_165916_864906` | chores | academy_3 | 2 | 132.1, 161.8 |
| `test405_20261201_133601_171580` | random | kitchen_mateus | 2 | 343.0, 407.1 |
| `test461_20261201_150027_740216` | crouch_kneel | kitchen_mateus | 2 | 10.6 ×2 |
| `test649_20261201_212509_191878` | jump_stomp_clap | room_rodrigo | 2 | 7.7 ×2 |
| `test769_20261202_152005_889974` | door_pass | kitchen_mateus | 2 | 8.2 ×2 |
| `test793_20261202_155618_945663` | chores | kitchen_mateus | 2 | 41.3, 199.5 |
| `test150_20261122_105602_965643` | crouch_kneel | room_hugo | 1 | 10.1 |
| `test226_20261124_183126_155659` | random | academy_3 | 1 | 187.3 |
| `test281_20261125_171154_772400` | sedentary_activity | academy_3 | 1 | 6.1 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 1 | 10.6 |

13 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.75 (33/44) | 2.56 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 2, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.696 | n/a |
| fold 1/5 | 1 | 0.8 | 0.682 (30/44) | 2.56 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 6, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.615 | n/a |
| fold 1/5 | 2 | 0.8 | 0.773 (34/44) | 2.56 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 6, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.671 | n/a |
| fold 1/5 | 3 | 0.8 | 0.75 (33/44) | 1.71 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.681 | n/a |
| fold 1/5 | 4 | 0.8 | 0.591 (26/44) | 1.71 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.6 | n/a |
| fold 2/5 | 0 | 0.8 | 0.8 (36/45) | 11.2 | {'bend_pickup': 1, 'chores': 1, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 3, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 11, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.693 | n/a |
| fold 2/5 | 1 | 0.8 | 0.733 (33/45) | 11.2 | {'bend_pickup': 1, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 11, 'sit_abrupt': 5, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 0} | 0.723 | n/a |
| fold 2/5 | 2 | 0.8 | 0.822 (37/45) | 5.15 | {'bend_pickup': 2, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 5, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.775 | n/a |
| fold 2/5 | 3 | 0.8 | 0.711 (32/45) | 10.3 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 10, 'sit_abrupt': 5, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.654 | n/a |
| fold 2/5 | 4 | 0.8 | 0.778 (35/45) | 12 | {'bend_pickup': 2, 'chores': 3, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 11, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.733 | n/a |
| fold 3/5 | 0 | 0.8 | 0.705 (31/44) | 0.854 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.795 | n/a |
| fold 3/5 | 1 | 0.8 | 0.591 (26/44) | 5.98 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.732 | n/a |
| fold 3/5 | 2 | 0.8 | 0.705 (31/44) | 8.54 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.75 | n/a |
| fold 3/5 | 3 | 0.8 | 0.795 (35/44) | 1.71 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.773 | n/a |
| fold 3/5 | 4 | 0.8 | 0.727 (32/44) | 5.98 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 3, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.704 | n/a |
| fold 4/5 | 0 | 0.8 | 0.682 (30/44) | 7.74 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 4} | 0.687 | n/a |
| fold 4/5 | 1 | 0.8 | 0.818 (36/44) | 10.3 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 4, 'vigorous': 0, 'walking': 9} | 0.784 | n/a |
| fold 4/5 | 2 | 0.8 | 0.727 (32/44) | 9.46 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 7} | 0.77 | n/a |
| fold 4/5 | 3 | 0.8 | 0.795 (35/44) | 16.3 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 14} | 0.752 | n/a |
| fold 4/5 | 4 | 0.8 | 0.659 (29/44) | 8.6 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 7} | 0.672 | n/a |
| fold 5/5 | 0 | 0.8 | 0.841 (37/44) | 6.88 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 7} | 0.79 | n/a |
| fold 5/5 | 1 | 0.8 | 0.75 (33/44) | 1.72 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.811 | n/a |
| fold 5/5 | 2 | 0.8 | 0.614 (27/44) | 5.16 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 3} | 0.701 | n/a |
| fold 5/5 | 3 | 0.8 | 0.727 (32/44) | 2.58 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 1, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.784 | n/a |
| fold 5/5 | 4 | 0.8 | 0.705 (31/44) | 5.16 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 3} | 0.745 | n/a |
| fold 1/5 | 1000 (student) | 0.8 | 0.568 (25/44) | 1.71 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.712 | n/a |
| fold 1/5 | 1001 (student) | 0.8 | 0.659 (29/44) | 1.71 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.716 | n/a |
| fold 1/5 | 1002 (student) | 0.8 | 0.705 (31/44) | 2.56 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.751 | n/a |
| fold 1/5 | 1003 (student) | 0.8 | 0.659 (29/44) | 2.56 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.725 | n/a |
| fold 1/5 | 1004 (student) | 0.8 | 0.682 (30/44) | 0.854 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.726 | n/a |
| fold 2/5 | 1000 (student) | 0.8 | 0.667 (30/45) | 1.72 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.808 | n/a |
| fold 2/5 | 1001 (student) | 0.8 | 0.711 (32/45) | 3.43 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 4, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.752 | n/a |
| fold 2/5 | 1002 (student) | 0.8 | 0.533 (24/45) | 1.72 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.734 | n/a |
| fold 2/5 | 1003 (student) | 0.8 | 0.622 (28/45) | 2.57 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 3, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.792 | n/a |
| fold 2/5 | 1004 (student) | 0.8 | 0.667 (30/45) | 2.57 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.756 | n/a |
| fold 3/5 | 1000 (student) | 0.8 | 0.682 (30/44) | 2.56 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.816 | n/a |
| fold 3/5 | 1001 (student) | 0.8 | 0.636 (28/44) | 2.56 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.771 | n/a |
| fold 3/5 | 1002 (student) | 0.8 | 0.591 (26/44) | 0.854 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.811 | n/a |
| fold 3/5 | 1003 (student) | 0.8 | 0.591 (26/44) | 5.98 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.687 | n/a |
| fold 3/5 | 1004 (student) | 0.8 | 0.614 (27/44) | 2.56 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.808 | n/a |
| fold 4/5 | 1000 (student) | 0.8 | 0.773 (34/44) | 6.02 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 5} | 0.828 | n/a |
| fold 4/5 | 1001 (student) | 0.8 | 0.75 (33/44) | 9.46 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 9} | 0.75 | n/a |
| fold 4/5 | 1002 (student) | 0.8 | 0.75 (33/44) | 6.02 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 4} | 0.788 | n/a |
| fold 4/5 | 1003 (student) | 0.8 | 0.773 (34/44) | 12.9 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 10} | 0.727 | n/a |
| fold 4/5 | 1004 (student) | 0.8 | 0.568 (25/44) | 3.44 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.787 | n/a |
| fold 5/5 | 1000 (student) | 0.8 | 0.682 (30/44) | 0.86 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.799 | n/a |
| fold 5/5 | 1001 (student) | 0.8 | 0.682 (30/44) | 2.58 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.791 | n/a |
| fold 5/5 | 1002 (student) | 0.8 | 0.614 (27/44) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.803 | n/a |
| fold 5/5 | 1003 (student) | 0.8 | 0.705 (31/44) | 0.86 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.824 | n/a |
| fold 5/5 | 1004 (student) | 0.8 | 0.682 (30/44) | 0.86 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.867 | n/a |
