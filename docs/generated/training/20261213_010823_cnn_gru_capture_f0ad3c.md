# Training run `20261213_010823_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2, 3, 4]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 723 captures, 222 fall events
- Rooms: room_hugo, academy_3, kitchen_mateus, room_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.25 ms; train throughput: 2.45e+04 windows/s
- Augmentation: time stretch 0.2; gain sigma / noise 0.2 / 0.05
- Distillation: each fold also trains one student per seed on the mean probability of its 5 seed models (teacher share 0.7); the final model is a student

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.755 (838/1110) | 7.51 over 6.45 h (32.2 h summed over seeds) | 0.725 ± 0.08 | 1.18 |

Seed spread: models of the same fold differ by 0.0509 in fall recall, 2.74 false alarms per hour and 0.0397 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.374 (415/1110) | 355 | 1.89 | 0.0231 (415/17994) |
| 0.05 | 0.868 (964/1110) | 51.7 | 0.495 | 0.243 (964/3968) |
| 0.1 | 0.858 (952/1110) | 25.6 | 0.268 | 0.383 (952/2488) |
| 0.2 | 0.84 (932/1110) | 17.7 | 0.183 | 0.47 (932/1981) |
| 0.3 | 0.827 (918/1110) | 14.9 | 0.153 | 0.51 (918/1799) |
| 0.4 | 0.81 (899/1110) | 13.5 | 0.136 | 0.532 (899/1690) |
| 0.5 | 0.801 (889/1110) | 11.8 | 0.122 | 0.559 (889/1589) |
| 0.6 | 0.787 (874/1110) | 10.4 | 0.105 | 0.589 (874/1484) |
| 0.7 | 0.777 (863/1110) | 8.9 | 0.0916 | 0.622 (863/1387) |
| 0.8 | 0.755 (838/1110) | 7.51 | 0.074 | 0.659 (838/1272) |
| 0.9 | 0.72 (799/1110) | 5.34 | 0.0492 | 0.729 (799/1096) |
| 0.95 | 0.643 (714/1110) | 2.92 | 0.0289 | 0.815 (714/876) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 5 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.823 (single models: 0.725).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.365 (81/222) | 357 | 1.89 | 0.0224 (81/3609) |
| 0.05 | 0.905 (201/222) | 56.3 | 0.571 | 0.231 (201/870) |
| 0.1 | 0.91 (202/222) | 35.7 | 0.361 | 0.322 (202/628) |
| 0.2 | 0.896 (199/222) | 23.1 | 0.23 | 0.422 (199/472) |
| 0.3 | 0.887 (197/222) | 13.8 | 0.172 | 0.525 (197/375) |
| 0.4 | 0.851 (189/222) | 8.38 | 0.104 | 0.639 (189/296) |
| 0.5 | 0.802 (178/222) | 6.05 | 0.0767 | 0.701 (178/254) |
| 0.6 | 0.752 (167/222) | 4.34 | 0.0451 | 0.77 (167/217) |
| 0.7 | 0.716 (159/222) | 2.95 | 0.0293 | 0.828 (159/192) |
| 0.8 | 0.64 (142/222) | 1.4 | 0.0135 | 0.904 (142/157) |
| 0.9 | 0.577 (128/222) | 0.62 | 0.00903 | 0.941 (128/136) |
| 0.95 | 0.509 (113/222) | 0.465 | 0.00677 | 0.95 (113/119) |

## Distilled students

One student per seed and fold, trained on the same captures as the seed models. Its target is 0.7 × the mean probability of the fold's 5 seed models (computed on the same augmented windows) + 0.3 × the label. Each student is a single network, as the receiver runs it: compare it with the seed models' pooled results and operating points above, and with the seed ensemble it imitates.

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.681 (756/1110) | 4.71 over 6.45 h (32.2 h summed over seeds) | 0.748 ± 0.0778 | 1.19 |

Seed spread: models of the same fold differ by 0.0325 in fall recall, 1.79 false alarms per hour and 0.0245 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

Operating points of the students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.365 (405/1110) | 357 | 1.89 | 0.0224 (405/18046) |
| 0.05 | 0.891 (989/1110) | 59.7 | 0.587 | 0.221 (989/4480) |
| 0.1 | 0.89 (988/1110) | 28.3 | 0.314 | 0.364 (988/2715) |
| 0.2 | 0.86 (955/1110) | 17.7 | 0.19 | 0.474 (955/2014) |
| 0.3 | 0.825 (916/1110) | 14.1 | 0.144 | 0.526 (916/1743) |
| 0.4 | 0.813 (902/1110) | 11.6 | 0.112 | 0.576 (902/1567) |
| 0.5 | 0.784 (870/1110) | 9.77 | 0.0926 | 0.611 (870/1425) |
| 0.6 | 0.756 (839/1110) | 7.85 | 0.0736 | 0.654 (839/1283) |
| 0.7 | 0.729 (809/1110) | 6.51 | 0.0587 | 0.693 (809/1168) |
| 0.8 | 0.681 (756/1110) | 4.71 | 0.0411 | 0.749 (756/1010) |
| 0.9 | 0.579 (643/1110) | 2.36 | 0.0163 | 0.846 (643/760) |
| 0.95 | 0.441 (490/1110) | 0.962 | 0.00677 | 0.909 (490/539) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.406 (132/325) | 353 | 1.89 | 0.0348 (132/3797) |
| 0.05 | 0.831 (270/325) | 67.7 | 0.402 | 0.272 (270/992) |
| 0.1 | 0.849 (276/325) | 32.7 | 0.2 | 0.434 (276/636) |
| 0.2 | 0.852 (277/325) | 23.9 | 0.135 | 0.519 (277/534) |
| 0.3 | 0.849 (276/325) | 18.4 | 0.118 | 0.57 (276/484) |
| 0.4 | 0.834 (271/325) | 17 | 0.102 | 0.59 (271/459) |
| 0.5 | 0.822 (267/325) | 14.7 | 0.0939 | 0.614 (267/435) |
| 0.6 | 0.809 (263/325) | 12.8 | 0.0816 | 0.64 (263/411) |
| 0.7 | 0.809 (263/325) | 11.1 | 0.0714 | 0.674 (263/390) |
| 0.8 | 0.778 (253/325) | 9.37 | 0.0653 | 0.699 (253/362) |
| 0.9 | 0.748 (243/325) | 6.25 | 0.0571 | 0.755 (243/322) |
| 0.95 | 0.655 (213/325) | 3.44 | 0.0449 | 0.816 (213/261) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.385 (25/65) | 355 | 1.9 | 0.0328 (25/763) |
| 0.05 | 0.862 (56/65) | 71.9 | 0.469 | 0.26 (56/215) |
| 0.1 | 0.877 (57/65) | 44.5 | 0.265 | 0.37 (57/154) |
| 0.2 | 0.892 (58/65) | 28.1 | 0.194 | 0.464 (58/125) |
| 0.3 | 0.892 (58/65) | 18 | 0.122 | 0.574 (58/101) |
| 0.4 | 0.908 (59/65) | 9.37 | 0.0714 | 0.72 (59/82) |
| 0.5 | 0.862 (56/65) | 7.81 | 0.051 | 0.757 (56/74) |
| 0.6 | 0.8 (52/65) | 5.47 | 0.0408 | 0.8 (52/65) |
| 0.7 | 0.769 (50/65) | 3.12 | 0.0204 | 0.877 (50/57) |
| 0.8 | 0.662 (43/65) | 2.34 | 0.0204 | 0.896 (43/48) |
| 0.9 | 0.569 (37/65) | 0.781 | 0.0204 | 0.925 (37/40) |
| 0.95 | 0.523 (34/65) | 0.781 | 0.0204 | 0.919 (34/37) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.397 (129/325) | 356 | 1.9 | 0.0338 (129/3816) |
| 0.05 | 0.846 (275/325) | 74.4 | 0.514 | 0.247 (275/1112) |
| 0.1 | 0.846 (275/325) | 35 | 0.229 | 0.409 (275/672) |
| 0.2 | 0.846 (275/325) | 20.2 | 0.139 | 0.536 (275/513) |
| 0.3 | 0.831 (270/325) | 15.8 | 0.102 | 0.592 (270/456) |
| 0.4 | 0.828 (269/325) | 12.8 | 0.0755 | 0.647 (269/416) |
| 0.5 | 0.812 (264/325) | 10.3 | 0.0653 | 0.684 (264/386) |
| 0.6 | 0.797 (259/325) | 7.97 | 0.0571 | 0.721 (259/359) |
| 0.7 | 0.782 (254/325) | 6.41 | 0.051 | 0.758 (254/335) |
| 0.8 | 0.742 (241/325) | 4.22 | 0.0429 | 0.806 (241/299) |
| 0.9 | 0.646 (210/325) | 2.19 | 0.0245 | 0.875 (210/240) |
| 0.95 | 0.452 (147/325) | 0.937 | 0.0163 | 0.896 (147/164) |

### kitchen_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.523 (136/260) | 354 | 2 | 0.036 (136/3775) |
| 0.05 | 0.9 (234/260) | 80.2 | 0.615 | 0.22 (234/1063) |
| 0.1 | 0.773 (201/260) | 48.2 | 0.361 | 0.29 (201/692) |
| 0.2 | 0.696 (181/260) | 33.6 | 0.249 | 0.347 (181/522) |
| 0.3 | 0.646 (168/260) | 29.4 | 0.215 | 0.362 (168/464) |
| 0.4 | 0.615 (160/260) | 26.6 | 0.2 | 0.372 (160/430) |
| 0.5 | 0.608 (158/260) | 23.8 | 0.183 | 0.396 (158/399) |
| 0.6 | 0.577 (150/260) | 21.6 | 0.168 | 0.405 (150/370) |
| 0.7 | 0.554 (144/260) | 18.8 | 0.142 | 0.435 (144/331) |
| 0.8 | 0.531 (138/260) | 15.9 | 0.108 | 0.474 (138/291) |
| 0.9 | 0.485 (126/260) | 11.1 | 0.0645 | 0.555 (126/227) |
| 0.95 | 0.4 (104/260) | 5.63 | 0.0323 | 0.671 (104/155) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.558 (29/52) | 357 | 2 | 0.0383 (29/758) |
| 0.05 | 0.981 (51/52) | 96.2 | 0.699 | 0.207 (51/246) |
| 0.1 | 0.904 (47/52) | 65.7 | 0.495 | 0.258 (47/182) |
| 0.2 | 0.788 (41/52) | 43.8 | 0.323 | 0.32 (41/128) |
| 0.3 | 0.712 (37/52) | 25.8 | 0.258 | 0.389 (37/95) |
| 0.4 | 0.673 (35/52) | 16.4 | 0.183 | 0.473 (35/74) |
| 0.5 | 0.577 (30/52) | 13.3 | 0.129 | 0.508 (30/59) |
| 0.6 | 0.5 (26/52) | 11.7 | 0.0645 | 0.553 (26/47) |
| 0.7 | 0.442 (23/52) | 9.38 | 0.043 | 0.59 (23/39) |
| 0.8 | 0.365 (19/52) | 3.91 | 0.0108 | 0.76 (19/25) |
| 0.9 | 0.327 (17/52) | 1.56 | 0.0108 | 0.85 (17/20) |
| 0.95 | 0.269 (14/52) | 0.782 | 0 | 0.933 (14/15) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.496 (129/260) | 354 | 2 | 0.0342 (129/3775) |
| 0.05 | 0.965 (251/260) | 96.9 | 0.731 | 0.2 (251/1252) |
| 0.1 | 0.885 (230/260) | 48.8 | 0.411 | 0.307 (230/750) |
| 0.2 | 0.777 (202/260) | 32.2 | 0.258 | 0.377 (202/536) |
| 0.3 | 0.688 (179/260) | 25.5 | 0.213 | 0.4 (179/447) |
| 0.4 | 0.658 (171/260) | 21.6 | 0.161 | 0.441 (171/388) |
| 0.5 | 0.588 (153/260) | 18.6 | 0.14 | 0.449 (153/341) |
| 0.6 | 0.527 (137/260) | 15.2 | 0.11 | 0.476 (137/288) |
| 0.7 | 0.496 (129/260) | 12.8 | 0.086 | 0.512 (129/252) |
| 0.8 | 0.419 (109/260) | 9.23 | 0.0516 | 0.568 (109/192) |
| 0.9 | 0.312 (81/260) | 4.85 | 0.0129 | 0.686 (81/118) |
| 0.95 | 0.173 (45/260) | 1.88 | 0.0043 | 0.763 (45/59) |

### room_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.424 (108/255) | 356 | 1.76 | 0.0168 (108/6424) |
| 0.05 | 0.992 (253/255) | 38.5 | 0.475 | 0.223 (253/1135) |
| 0.1 | 0.973 (248/255) | 14.3 | 0.239 | 0.394 (248/629) |
| 0.2 | 0.961 (245/255) | 8.53 | 0.162 | 0.502 (245/488) |
| 0.3 | 0.953 (243/255) | 7.26 | 0.13 | 0.546 (243/445) |
| 0.4 | 0.941 (240/255) | 6.22 | 0.108 | 0.584 (240/411) |
| 0.5 | 0.933 (238/255) | 5.18 | 0.0949 | 0.618 (238/385) |
| 0.6 | 0.929 (237/255) | 4.39 | 0.0835 | 0.653 (237/363) |
| 0.7 | 0.918 (234/255) | 3.67 | 0.0772 | 0.68 (234/344) |
| 0.8 | 0.894 (228/255) | 3.03 | 0.0646 | 0.713 (228/320) |
| 0.9 | 0.855 (218/255) | 2.23 | 0.0405 | 0.781 (218/279) |
| 0.95 | 0.784 (200/255) | 1.28 | 0.0215 | 0.858 (200/233) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.392 (20/51) | 357 | 1.76 | 0.0155 (20/1287) |
| 0.05 | 1 (51/51) | 38.3 | 0.57 | 0.21 (51/243) |
| 0.1 | 1 (51/51) | 17.5 | 0.323 | 0.338 (51/151) |
| 0.2 | 1 (51/51) | 10.8 | 0.165 | 0.477 (51/107) |
| 0.3 | 1 (51/51) | 5.98 | 0.133 | 0.573 (51/89) |
| 0.4 | 0.961 (49/51) | 4.78 | 0.0823 | 0.653 (49/75) |
| 0.5 | 0.941 (48/51) | 2.79 | 0.0633 | 0.738 (48/65) |
| 0.6 | 0.902 (46/51) | 1.59 | 0.0506 | 0.793 (46/58) |
| 0.7 | 0.882 (45/51) | 0.797 | 0.038 | 0.849 (45/53) |
| 0.8 | 0.843 (43/51) | 0.399 | 0.019 | 0.915 (43/47) |
| 0.9 | 0.745 (38/51) | 0.399 | 0.00633 | 0.95 (38/40) |
| 0.95 | 0.608 (31/51) | 0.399 | 0.00633 | 0.939 (31/33) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.431 (110/255) | 358 | 1.76 | 0.0171 (110/6444) |
| 0.05 | 0.992 (253/255) | 43.5 | 0.537 | 0.203 (253/1245) |
| 0.1 | 0.984 (251/255) | 16.4 | 0.299 | 0.358 (251/702) |
| 0.2 | 0.937 (239/255) | 8.77 | 0.175 | 0.483 (239/495) |
| 0.3 | 0.918 (234/255) | 6.7 | 0.128 | 0.552 (234/424) |
| 0.4 | 0.902 (230/255) | 5.66 | 0.103 | 0.596 (230/386) |
| 0.5 | 0.882 (225/255) | 4.54 | 0.0861 | 0.637 (225/353) |
| 0.6 | 0.863 (220/255) | 3.51 | 0.0709 | 0.683 (220/322) |
| 0.7 | 0.831 (212/255) | 2.71 | 0.0532 | 0.734 (212/289) |
| 0.8 | 0.776 (198/255) | 1.83 | 0.0329 | 0.802 (198/247) |
| 0.9 | 0.643 (164/255) | 0.797 | 0.0114 | 0.896 (164/183) |
| 0.95 | 0.506 (129/255) | 0.239 | 0.0038 | 0.956 (129/135) |

### room_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.144 (39/270) | 356 | 2 | 0.00975 (39/3998) |
| 0.05 | 0.767 (207/270) | 34.5 | 0.506 | 0.266 (207/778) |
| 0.1 | 0.841 (227/270) | 18.8 | 0.296 | 0.427 (227/531) |
| 0.2 | 0.848 (229/270) | 13.8 | 0.202 | 0.524 (229/437) |
| 0.3 | 0.856 (231/270) | 11.9 | 0.168 | 0.569 (231/406) |
| 0.4 | 0.844 (228/270) | 11.2 | 0.155 | 0.585 (228/390) |
| 0.5 | 0.837 (226/270) | 10 | 0.136 | 0.611 (226/370) |
| 0.6 | 0.83 (224/270) | 8.55 | 0.102 | 0.659 (224/340) |
| 0.7 | 0.822 (222/270) | 7.25 | 0.0872 | 0.689 (222/322) |
| 0.8 | 0.811 (219/270) | 6.09 | 0.066 | 0.732 (219/299) |
| 0.9 | 0.785 (212/270) | 4.78 | 0.0404 | 0.791 (212/268) |
| 0.95 | 0.73 (197/270) | 2.9 | 0.0213 | 0.868 (197/227) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.13 (7/54) | 357 | 2 | 0.00874 (7/801) |
| 0.05 | 0.796 (43/54) | 37.7 | 0.553 | 0.259 (43/166) |
| 0.1 | 0.87 (47/54) | 32.6 | 0.394 | 0.333 (47/141) |
| 0.2 | 0.907 (49/54) | 21.7 | 0.287 | 0.438 (49/112) |
| 0.3 | 0.944 (51/54) | 13 | 0.202 | 0.567 (51/90) |
| 0.4 | 0.852 (46/54) | 6.52 | 0.0957 | 0.708 (46/65) |
| 0.5 | 0.815 (44/54) | 3.62 | 0.0745 | 0.786 (44/56) |
| 0.6 | 0.796 (43/54) | 1.45 | 0.0213 | 0.915 (43/47) |
| 0.7 | 0.759 (41/54) | 0.725 | 0.0106 | 0.953 (41/43) |
| 0.8 | 0.685 (37/54) | 0 | 0 | 1 (37/37) |
| 0.9 | 0.667 (36/54) | 0 | 0 | 1 (36/36) |
| 0.95 | 0.63 (34/54) | 0 | 0 | 1 (34/34) |

Distilled students:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.137 (37/270) | 358 | 2 | 0.00922 (37/4011) |
| 0.05 | 0.778 (210/270) | 40.7 | 0.606 | 0.241 (210/871) |
| 0.1 | 0.859 (232/270) | 24.5 | 0.332 | 0.393 (232/591) |
| 0.2 | 0.885 (239/270) | 18.3 | 0.2 | 0.509 (239/470) |
| 0.3 | 0.863 (233/270) | 15.4 | 0.149 | 0.56 (233/416) |
| 0.4 | 0.859 (232/270) | 12.2 | 0.119 | 0.615 (232/377) |
| 0.5 | 0.844 (228/270) | 10.6 | 0.0851 | 0.661 (228/345) |
| 0.6 | 0.826 (223/270) | 8.84 | 0.0596 | 0.71 (223/314) |
| 0.7 | 0.793 (214/270) | 7.68 | 0.0489 | 0.733 (214/292) |
| 0.8 | 0.77 (208/270) | 6.23 | 0.0426 | 0.765 (208/272) |
| 0.9 | 0.696 (188/270) | 3.04 | 0.0191 | 0.858 (188/219) |
| 0.95 | 0.626 (169/270) | 1.45 | 0.00426 | 0.934 (169/181) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test405_20261201_133601_171580` | random | kitchen_mateus | 57 | 5/5 | 9.7 ×4, 12.5, 43.4 ×2, 53.8 ×4, 74.3 ×4, 76.6, 89.2 ×5, 113.4 ×3, 125.9 ×2, 128.5 ×2, 155.8 ×2, 165.2, 166.6, 182.9 ×3, 222.5, 225.4, 228.1, 233.7 ×2, 242.2, 262.1, 272.0, 284.7, 322.1, 330.5, 343.3, 349.3, 353.3, 362.2 ×3, 375.4, 389.7 ×3, 419.3 |
| `test278_20261125_165916_864906` | chores | academy_3 | 35 | 5/5 | 7.7 ×2, 26.2 ×4, 38.1 ×2, 42.1 ×3, 48.7 ×2, 62.5, 63.7, 80.3 ×3, 91.7 ×3, 95.3, 97.5, 118.9 ×3, 123.7 ×2, 134.8 ×2, 151.0 ×3, 161.6, 176.2 |
| `test581_20261201_192539_385554` | walking | room_rodrigo | 25 | 4/5 | 5.3 ×2, 17.2 ×2, 41.3, 69.2, 73.7 ×2, 75.4, 95.6, 107.6, 109.3 ×2, 124.9 ×2, 137.0 ×2, 152.1 ×2, 177.2, 189.9, 239.8, 245.7 ×2, 293.8 |
| `test793_20261202_155618_945663` | chores | kitchen_mateus | 23 | 5/5 | 21.0 ×3, 22.9, 33.2 ×2, 36.5 ×2, 82.9 ×2, 119.6, 130.6, 138.7 ×2, 152.9, 155.8, 191.1, 199.3 ×2, 216.4 ×4 |
| `test955_20261206_175417_117086` | random | room_hugo | 16 | 5/5 | 67.7 ×3, 69.1 ×2, 79.9 ×3, 92.5 ×2, 103.0 ×2, 590.6 ×2, 593.1, 620.5 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 10 | 5/5 | 191.7 ×3, 228.5, 456.1, 582.7 ×3, 713.8, 777.2 |
| `test584_20261201_194810_618802` | chores | room_rodrigo | 10 | 4/5 | 27.7, 29.8, 56.2 ×2, 78.8, 142.6 ×2, 182.9, 195.9, 299.8 |
| `test224_20261122_172340_777847` | random | room_hugo | 9 | 3/5 | 30.6 ×3, 76.9, 535.6 ×2, 666.5, 740.9 ×2 |
| `test477_20261201_152110_802749` | walking | kitchen_mateus | 8 | 5/5 | 111.2, 132.3, 242.7, 333.0 ×4, 572.2 |
| `test227_20261124_183834_557085` | random | academy_3 | 7 | 3/5 | 38.5 ×3, 270.3, 415.3, 604.9, 632.0 |
| `test228_20261124_185154_299126` | random | academy_3 | 6 | 4/5 | 91.7, 112.1 ×2, 379.7, 505.7 ×2 |
| `test580_20261201_191841_067420` | walking | room_rodrigo | 6 | 3/5 | 37.7, 161.8, 166.6, 194.0, 238.9, 266.0 |
| `test175_20261122_113159_274478` | door_slam | room_hugo | 5 | 5/5 | 6.9 ×5 |
| `test223_20261122_171113_786310` | chores | room_hugo | 5 | 4/5 | 191.3 ×2, 209.3, 271.0, 287.1 |
| `test226_20261124_183126_155659` | random | academy_3 | 5 | 3/5 | 13.3 ×2, 122.6 ×2, 223.3 |
| `test275_20261125_165217_253153` | fall_recovered | academy_3 | 5 | 5/5 | 25.7, 28.7 ×4 |
| `test301_20261125_180107_940304` | lie_down_fast | academy_3 | 5 | 5/5 | 8.9 ×5 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 5 | 5/5 | 9.5 ×5 |
| `test423_20261201_141859_264270` | lie_down_fast | kitchen_mateus | 5 | 5/5 | 10.1 ×2, 11.3 ×2, 17.8 |
| `test115_20261121_194342_030383` | lie_down_fast | room_hugo | 4 | 4/5 | 9.3 ×3, 11.6 |

109 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test224_20261122_172340_777847` | random | room_hugo | 6 | 30.8 ×6 |
| `test405_20261201_133601_171580` | random | kitchen_mateus | 4 | 43.3, 89.3, 128.5 ×2 |
| `test228_20261124_185154_299126` | random | academy_3 | 3 | 111.9 ×2, 129.9 |
| `test110_20261121_194050_742591` | lie_down_fast | room_hugo | 2 | 10.9 ×2 |
| `test227_20261124_183834_557085` | random | academy_3 | 2 | 604.9, 611.3 |
| `test277_20261125_165552_470082` | chores | academy_3 | 2 | 24.5, 68.2 |
| `test403_20261201_123149_651536` | random | kitchen_mateus | 2 | 263.8, 365.8 |
| `test461_20261201_150027_740216` | crouch_kneel | kitchen_mateus | 2 | 10.7 ×2 |
| `test646_20261201_212328_108584` | jump_stomp_clap | room_rodrigo | 2 | 11.9 ×2 |
| `test921_20261206_170437_022085` | random | room_hugo | 2 | 272.5 ×2 |
| `test129_20261122_103708_215117` | sit_abrupt | room_hugo | 1 | 9.9 |
| `test139_20261122_104453_541386` | stumble_recovered | room_hugo | 1 | 8.2 |
| `test164_20261122_112006_278360` | bend_pickup | room_hugo | 1 | 16.9 |
| `test180_20261122_113456_482260` | door_slam | room_hugo | 1 | 8.5 |
| `test207_20261122_124504_680940` | random | room_hugo | 1 | 226.1 |
| `test278_20261125_165916_864906` | chores | academy_3 | 1 | 23.8 |
| `test281_20261125_171154_772400` | sedentary_activity | academy_3 | 1 | 5.3 |
| `test290_20261125_174725_404178` | empty_adjacent_activity | academy_3 | 1 | 42.8 |
| `test296_20261125_175645_943357` | lie_down_fast | academy_3 | 1 | 12.1 |
| `test298_20261125_175809_909766` | lie_down_fast | academy_3 | 1 | 14.2 |

13 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.773 (34/44) | 4.64 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 3} | 0.708 | n/a |
| fold 1/5 | 1 | 0.8 | 0.841 (37/44) | 1.55 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.749 | n/a |
| fold 1/5 | 2 | 0.8 | 0.773 (34/44) | 0.774 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 1} | 0.823 | n/a |
| fold 1/5 | 3 | 0.8 | 0.705 (31/44) | 2.32 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 1, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 0} | 0.748 | n/a |
| fold 1/5 | 4 | 0.8 | 0.727 (32/44) | 1.55 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.702 | n/a |
| fold 2/5 | 0 | 0.8 | 0.822 (37/45) | 4.64 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 1} | 0.802 | n/a |
| fold 2/5 | 1 | 0.8 | 0.8 (36/45) | 4.64 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 4} | 0.817 | n/a |
| fold 2/5 | 2 | 0.8 | 0.844 (38/45) | 2.32 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.82 | n/a |
| fold 2/5 | 3 | 0.8 | 0.733 (33/45) | 4.64 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 3} | 0.784 | n/a |
| fold 2/5 | 4 | 0.8 | 0.822 (37/45) | 7.74 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 4} | 0.847 | n/a |
| fold 3/5 | 0 | 0.8 | 0.614 (27/44) | 2.33 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 1} | 0.628 | n/a |
| fold 3/5 | 1 | 0.8 | 0.636 (28/44) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.682 | n/a |
| fold 3/5 | 2 | 0.8 | 0.727 (32/44) | 2.33 | {'bend_pickup': 1, 'chores': 2, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.68 | n/a |
| fold 3/5 | 3 | 0.8 | 0.682 (30/44) | 2.33 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.703 | n/a |
| fold 3/5 | 4 | 0.8 | 0.773 (34/44) | 5.44 | {'bend_pickup': 1, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.741 | n/a |
| fold 4/5 | 0 | 0.8 | 0.75 (33/44) | 26.4 | {'bend_pickup': 0, 'chores': 13, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 12, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 9} | 0.593 | n/a |
| fold 4/5 | 1 | 0.8 | 0.795 (35/44) | 18.7 | {'bend_pickup': 0, 'chores': 10, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 13, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.643 | n/a |
| fold 4/5 | 2 | 0.8 | 0.659 (29/44) | 28 | {'bend_pickup': 0, 'chores': 18, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 14, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 4} | 0.534 | n/a |
| fold 4/5 | 3 | 0.8 | 0.773 (34/44) | 17.9 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 15, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.688 | n/a |
| fold 4/5 | 4 | 0.8 | 0.773 (34/44) | 38.1 | {'bend_pickup': 0, 'chores': 19, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 19, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 11} | 0.615 | n/a |
| fold 5/5 | 0 | 0.8 | 0.667 (30/45) | 1.55 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.749 | n/a |
| fold 5/5 | 1 | 0.8 | 0.844 (38/45) | 4.65 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 2, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 6, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.794 | n/a |
| fold 5/5 | 2 | 0.8 | 0.778 (35/45) | 3.1 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 4, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.751 | n/a |
| fold 5/5 | 3 | 0.8 | 0.822 (37/45) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.833 | n/a |
| fold 5/5 | 4 | 0.8 | 0.733 (33/45) | 2.33 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 3, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.694 | n/a |
| fold 1/5 | 1000 (student) | 0.8 | 0.795 (35/44) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.794 | n/a |
| fold 1/5 | 1001 (student) | 0.8 | 0.841 (37/44) | 1.55 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.761 | n/a |
| fold 1/5 | 1002 (student) | 0.8 | 0.818 (36/44) | 0 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.775 | n/a |
| fold 1/5 | 1003 (student) | 0.8 | 0.727 (32/44) | 0.774 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.74 | n/a |
| fold 1/5 | 1004 (student) | 0.8 | 0.705 (31/44) | 1.55 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 1} | 0.795 | n/a |
| fold 2/5 | 1000 (student) | 0.8 | 0.667 (30/45) | 2.32 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.844 | n/a |
| fold 2/5 | 1001 (student) | 0.8 | 0.711 (32/45) | 1.55 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.821 | n/a |
| fold 2/5 | 1002 (student) | 0.8 | 0.756 (34/45) | 3.1 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.814 | n/a |
| fold 2/5 | 1003 (student) | 0.8 | 0.733 (33/45) | 0.774 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.827 | n/a |
| fold 2/5 | 1004 (student) | 0.8 | 0.733 (33/45) | 1.55 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.784 | n/a |
| fold 3/5 | 1000 (student) | 0.8 | 0.545 (24/44) | 1.55 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.686 | n/a |
| fold 3/5 | 1001 (student) | 0.8 | 0.545 (24/44) | 3.11 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 1, 'walking': 0} | 0.661 | n/a |
| fold 3/5 | 1002 (student) | 0.8 | 0.523 (23/44) | 1.55 | {'bend_pickup': 1, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.657 | n/a |
| fold 3/5 | 1003 (student) | 0.8 | 0.523 (23/44) | 3.11 | {'bend_pickup': 1, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.651 | n/a |
| fold 3/5 | 1004 (student) | 0.8 | 0.545 (24/44) | 0.777 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.756 | n/a |
| fold 4/5 | 1000 (student) | 0.8 | 0.636 (28/44) | 8.55 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.693 | n/a |
| fold 4/5 | 1001 (student) | 0.8 | 0.591 (26/44) | 15.6 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 8, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 8} | 0.634 | n/a |
| fold 4/5 | 1002 (student) | 0.8 | 0.659 (29/44) | 19.4 | {'bend_pickup': 0, 'chores': 12, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 7} | 0.66 | n/a |
| fold 4/5 | 1003 (student) | 0.8 | 0.682 (30/44) | 22.6 | {'bend_pickup': 0, 'chores': 12, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 13, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 4} | 0.619 | n/a |
| fold 4/5 | 1004 (student) | 0.8 | 0.705 (31/44) | 25.7 | {'bend_pickup': 0, 'chores': 10, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 11, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 12} | 0.61 | n/a |
| fold 5/5 | 1000 (student) | 0.8 | 0.667 (30/45) | 0.775 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.834 | n/a |
| fold 5/5 | 1001 (student) | 0.8 | 0.711 (32/45) | 1.55 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'walking': 0} | 0.807 | n/a |
| fold 5/5 | 1002 (student) | 0.8 | 0.711 (32/45) | 0.775 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 1, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.813 | n/a |
| fold 5/5 | 1003 (student) | 0.8 | 0.756 (34/45) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.84 | n/a |
| fold 5/5 | 1004 (student) | 0.8 | 0.733 (33/45) | 0 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.833 | n/a |
