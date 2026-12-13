# Training run `20261212_214545_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2, 3, 4]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 723 captures, 222 fall events
- Rooms: room_hugo, academy_3, kitchen_mateus, room_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 5.88 ms; train throughput: 1.88e+04 windows/s
- Augmentation: time stretch 0.2; gain sigma / noise 0.2 / 0.05

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.741 (823/1110) | 6.7 over 6.45 h (32.2 h summed over seeds) | 0.723 ± 0.0775 | 1.15 |

Seed spread: models of the same fold differ by 0.0512 in fall recall, 1.38 false alarms per hour and 0.0376 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.36 (400/1110) | 355 | 1.89 | 0.0222 (400/17993) |
| 0.05 | 0.862 (957/1110) | 44.8 | 0.431 | 0.267 (957/3581) |
| 0.1 | 0.859 (954/1110) | 23.5 | 0.243 | 0.406 (954/2350) |
| 0.2 | 0.832 (923/1110) | 15.8 | 0.176 | 0.488 (923/1891) |
| 0.3 | 0.82 (910/1110) | 13.3 | 0.147 | 0.532 (910/1712) |
| 0.4 | 0.806 (895/1110) | 11.7 | 0.129 | 0.561 (895/1595) |
| 0.5 | 0.794 (881/1110) | 10.5 | 0.112 | 0.587 (881/1501) |
| 0.6 | 0.788 (875/1110) | 9.21 | 0.0993 | 0.617 (875/1418) |
| 0.7 | 0.769 (854/1110) | 8.28 | 0.0903 | 0.636 (854/1342) |
| 0.8 | 0.741 (823/1110) | 6.7 | 0.0758 | 0.671 (823/1226) |
| 0.9 | 0.708 (786/1110) | 4.93 | 0.0533 | 0.73 (786/1077) |
| 0.95 | 0.639 (709/1110) | 3.29 | 0.0325 | 0.794 (709/893) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 5 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.817 (single models: 0.723).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.333 (74/222) | 357 | 1.89 | 0.0205 (74/3609) |
| 0.05 | 0.896 (199/222) | 49.8 | 0.51 | 0.251 (199/792) |
| 0.1 | 0.919 (204/222) | 31.9 | 0.325 | 0.349 (204/585) |
| 0.2 | 0.914 (203/222) | 20.5 | 0.235 | 0.446 (203/455) |
| 0.3 | 0.883 (196/222) | 11.6 | 0.151 | 0.568 (196/345) |
| 0.4 | 0.847 (188/222) | 7.44 | 0.111 | 0.648 (188/290) |
| 0.5 | 0.797 (177/222) | 4.96 | 0.0677 | 0.731 (177/242) |
| 0.6 | 0.761 (169/222) | 3.1 | 0.0406 | 0.812 (169/208) |
| 0.7 | 0.707 (157/222) | 2.17 | 0.0293 | 0.849 (157/185) |
| 0.8 | 0.626 (139/222) | 1.4 | 0.00677 | 0.914 (139/152) |
| 0.9 | 0.541 (120/222) | 0.931 | 0.00677 | 0.93 (120/129) |
| 0.95 | 0.468 (104/222) | 0.465 | 0.00226 | 0.954 (104/109) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.397 (129/325) | 354 | 1.89 | 0.0339 (129/3802) |
| 0.05 | 0.834 (271/325) | 61.4 | 0.343 | 0.294 (271/923) |
| 0.1 | 0.877 (285/325) | 31.2 | 0.176 | 0.463 (285/616) |
| 0.2 | 0.852 (277/325) | 21.6 | 0.124 | 0.543 (277/510) |
| 0.3 | 0.852 (277/325) | 17.3 | 0.108 | 0.594 (277/466) |
| 0.4 | 0.843 (274/325) | 15 | 0.0898 | 0.628 (274/436) |
| 0.5 | 0.828 (269/325) | 12.8 | 0.0796 | 0.658 (269/409) |
| 0.6 | 0.825 (268/325) | 10.6 | 0.0735 | 0.689 (268/389) |
| 0.7 | 0.806 (262/325) | 9.37 | 0.0633 | 0.714 (262/367) |
| 0.8 | 0.782 (254/325) | 7.81 | 0.051 | 0.741 (254/343) |
| 0.9 | 0.748 (243/325) | 4.53 | 0.0429 | 0.805 (243/302) |
| 0.95 | 0.655 (213/325) | 3.28 | 0.0327 | 0.832 (213/256) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.385 (25/65) | 355 | 1.9 | 0.0328 (25/763) |
| 0.05 | 0.846 (55/65) | 66.4 | 0.418 | 0.275 (55/200) |
| 0.1 | 0.908 (59/65) | 43.7 | 0.255 | 0.391 (59/151) |
| 0.2 | 0.908 (59/65) | 30.5 | 0.163 | 0.488 (59/121) |
| 0.3 | 0.877 (57/65) | 13.3 | 0.0918 | 0.64 (57/89) |
| 0.4 | 0.877 (57/65) | 7.81 | 0.051 | 0.74 (57/77) |
| 0.5 | 0.862 (56/65) | 6.25 | 0.0306 | 0.8 (56/70) |
| 0.6 | 0.862 (56/65) | 3.91 | 0.0306 | 0.862 (56/65) |
| 0.7 | 0.785 (51/65) | 1.56 | 0.0306 | 0.895 (51/57) |
| 0.8 | 0.708 (46/65) | 0.781 | 0.0204 | 0.92 (46/50) |
| 0.9 | 0.631 (41/65) | 0.781 | 0.0204 | 0.932 (41/44) |
| 0.95 | 0.446 (29/65) | 0 | 0.0102 | 0.935 (29/31) |

### kitchen_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.492 (128/260) | 353 | 2 | 0.034 (128/3767) |
| 0.05 | 0.846 (220/260) | 74.6 | 0.553 | 0.224 (220/982) |
| 0.1 | 0.75 (195/260) | 42.2 | 0.346 | 0.307 (195/636) |
| 0.2 | 0.681 (177/260) | 30.8 | 0.262 | 0.35 (177/505) |
| 0.3 | 0.638 (166/260) | 28.1 | 0.224 | 0.362 (166/459) |
| 0.4 | 0.612 (159/260) | 25.2 | 0.206 | 0.378 (159/421) |
| 0.5 | 0.592 (154/260) | 23.6 | 0.176 | 0.393 (154/392) |
| 0.6 | 0.573 (149/260) | 21.6 | 0.151 | 0.412 (149/362) |
| 0.7 | 0.55 (143/260) | 19.7 | 0.138 | 0.426 (143/336) |
| 0.8 | 0.519 (135/260) | 15.5 | 0.105 | 0.474 (135/285) |
| 0.9 | 0.481 (125/260) | 12.5 | 0.0667 | 0.525 (125/238) |
| 0.95 | 0.404 (105/260) | 9.23 | 0.0387 | 0.577 (105/182) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.462 (24/52) | 355 | 2 | 0.0317 (24/756) |
| 0.05 | 0.962 (50/52) | 81.3 | 0.624 | 0.23 (50/217) |
| 0.1 | 0.904 (47/52) | 57.9 | 0.441 | 0.28 (47/168) |
| 0.2 | 0.827 (43/52) | 36.7 | 0.333 | 0.344 (43/125) |
| 0.3 | 0.75 (39/52) | 26.6 | 0.258 | 0.402 (39/97) |
| 0.4 | 0.654 (34/52) | 18.8 | 0.183 | 0.453 (34/75) |
| 0.5 | 0.519 (27/52) | 13.3 | 0.118 | 0.491 (27/55) |
| 0.6 | 0.5 (26/52) | 7.82 | 0.0538 | 0.634 (26/41) |
| 0.7 | 0.442 (23/52) | 6.25 | 0.0323 | 0.676 (23/34) |
| 0.8 | 0.365 (19/52) | 5.47 | 0 | 0.731 (19/26) |
| 0.9 | 0.269 (14/52) | 3.91 | 0 | 0.737 (14/19) |
| 0.95 | 0.269 (14/52) | 2.35 | 0 | 0.824 (14/17) |

### room_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.412 (105/255) | 356 | 1.76 | 0.0163 (105/6428) |
| 0.05 | 1 (255/255) | 31.7 | 0.395 | 0.26 (255/982) |
| 0.1 | 0.961 (245/255) | 14.5 | 0.209 | 0.406 (245/604) |
| 0.2 | 0.949 (242/255) | 7.49 | 0.151 | 0.522 (242/464) |
| 0.3 | 0.945 (241/255) | 5.66 | 0.119 | 0.589 (241/409) |
| 0.4 | 0.929 (237/255) | 4.94 | 0.103 | 0.62 (237/382) |
| 0.5 | 0.918 (234/255) | 4.31 | 0.0911 | 0.648 (234/361) |
| 0.6 | 0.914 (233/255) | 3.59 | 0.081 | 0.681 (233/342) |
| 0.7 | 0.898 (229/255) | 3.19 | 0.0747 | 0.698 (229/328) |
| 0.8 | 0.867 (221/255) | 2.63 | 0.0709 | 0.713 (221/310) |
| 0.9 | 0.851 (217/255) | 2.07 | 0.0519 | 0.764 (217/284) |
| 0.95 | 0.8 (204/255) | 0.877 | 0.0278 | 0.861 (204/237) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.373 (19/51) | 357 | 1.76 | 0.0148 (19/1288) |
| 0.05 | 1 (51/51) | 33.1 | 0.5 | 0.235 (51/217) |
| 0.1 | 1 (51/51) | 17.1 | 0.291 | 0.357 (51/143) |
| 0.2 | 1 (51/51) | 9.57 | 0.209 | 0.468 (51/109) |
| 0.3 | 1 (51/51) | 4.39 | 0.12 | 0.63 (51/81) |
| 0.4 | 0.98 (50/51) | 3.19 | 0.0949 | 0.685 (50/73) |
| 0.5 | 0.961 (49/51) | 1.99 | 0.0633 | 0.766 (49/64) |
| 0.6 | 0.882 (45/51) | 1.2 | 0.038 | 0.833 (45/54) |
| 0.7 | 0.843 (43/51) | 0.797 | 0.0253 | 0.878 (43/49) |
| 0.8 | 0.725 (37/51) | 0.399 | 0.00633 | 0.949 (37/39) |
| 0.9 | 0.627 (32/51) | 0 | 0.00633 | 0.97 (32/33) |
| 0.95 | 0.549 (28/51) | 0 | 0 | 1 (28/28) |

### room_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.141 (38/270) | 356 | 2 | 0.00951 (38/3996) |
| 0.05 | 0.781 (211/270) | 25.8 | 0.464 | 0.304 (211/694) |
| 0.1 | 0.848 (229/270) | 15.4 | 0.27 | 0.464 (229/494) |
| 0.2 | 0.841 (227/270) | 11.6 | 0.185 | 0.551 (227/412) |
| 0.3 | 0.837 (226/270) | 9.57 | 0.16 | 0.598 (226/378) |
| 0.4 | 0.833 (225/270) | 8.55 | 0.138 | 0.632 (225/356) |
| 0.5 | 0.83 (224/270) | 7.54 | 0.119 | 0.661 (224/339) |
| 0.6 | 0.833 (225/270) | 6.67 | 0.106 | 0.692 (225/325) |
| 0.7 | 0.815 (220/270) | 5.94 | 0.0979 | 0.707 (220/311) |
| 0.8 | 0.789 (213/270) | 4.93 | 0.0809 | 0.74 (213/288) |
| 0.9 | 0.744 (201/270) | 3.48 | 0.0532 | 0.794 (201/253) |
| 0.95 | 0.693 (187/270) | 2.17 | 0.034 | 0.858 (187/218) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.111 (6/54) | 358 | 2 | 0.00748 (6/802) |
| 0.05 | 0.796 (43/54) | 35.5 | 0.511 | 0.272 (43/158) |
| 0.1 | 0.87 (47/54) | 23.9 | 0.34 | 0.382 (47/123) |
| 0.2 | 0.926 (50/54) | 15.9 | 0.255 | 0.5 (50/100) |
| 0.3 | 0.907 (49/54) | 9.42 | 0.16 | 0.628 (49/78) |
| 0.4 | 0.87 (47/54) | 4.35 | 0.128 | 0.723 (47/65) |
| 0.5 | 0.833 (45/54) | 1.45 | 0.0638 | 0.849 (45/53) |
| 0.6 | 0.778 (42/54) | 1.45 | 0.0426 | 0.875 (42/48) |
| 0.7 | 0.741 (40/54) | 1.45 | 0.0319 | 0.889 (40/45) |
| 0.8 | 0.685 (37/54) | 0 | 0 | 1 (37/37) |
| 0.9 | 0.611 (33/54) | 0 | 0 | 1 (33/33) |
| 0.95 | 0.611 (33/54) | 0 | 0 | 1 (33/33) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test405_20261201_133601_171580` | random | kitchen_mateus | 54 | 5/5 | 8.0, 9.8 ×2, 21.2, 29.6, 53.2 ×2, 63.2, 72.5, 74.5 ×4, 89.1 ×5, 99.2, 110.5, 112.6 ×2, 128.5 ×3, 130.1, 155.8, 168.3, 178.6, 182.9, 200.0, 211.3 ×3, 222.6 ×3, 225.4, 233.5 ×2, 242.2, 263.3, 272.2, 343.3 ×2, 361.8 ×5, 389.3, 392.0, 407.3 ×2 |
| `test278_20261125_165916_864906` | chores | academy_3 | 29 | 5/5 | 25.9 ×3, 38.0, 41.6, 42.8, 45.7, 48.5, 63.2, 80.4 ×4, 95.3 ×3, 123.2, 125.5 ×4, 142.9 ×3, 149.8 ×2, 152.9, 160.4, 174.8 |
| `test793_20261202_155618_945663` | chores | kitchen_mateus | 23 | 5/5 | 20.8 ×2, 22.8 ×3, 32.9, 36.2 ×2, 41.6, 70.5 ×2, 117.7, 119.6, 137.8, 139.0, 198.8, 201.7, 216.3 ×5, 257.3 |
| `test581_20261201_192539_385554` | walking | room_rodrigo | 20 | 4/5 | 6.8, 17.6 ×2, 41.3, 69.7, 74.3 ×3, 95.7 ×2, 139.7, 153.2 ×2, 182.2, 242.5, 245.3 ×3, 294.3 ×2 |
| `test955_20261206_175417_117086` | random | room_hugo | 12 | 5/5 | 67.7, 69.2 ×2, 83.3, 86.7 ×2, 93.4, 103.5 ×3, 590.3 ×2 |
| `test477_20261201_152110_802749` | walking | kitchen_mateus | 11 | 5/5 | 152.0, 199.5, 270.3, 332.9 ×5, 367.5, 530.9, 572.2 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 9 | 4/5 | 191.5 ×2, 228.7 ×2, 456.5, 582.7 ×4 |
| `test224_20261122_172340_777847` | random | room_hugo | 8 | 5/5 | 30.8 ×3, 77.3, 535.0, 734.0, 741.1 ×2 |
| `test227_20261124_183834_557085` | random | academy_3 | 7 | 4/5 | 164.9, 243.9, 270.8, 415.3, 514.6, 575.3, 693.9 |
| `test584_20261201_194810_618802` | chores | room_rodrigo | 7 | 4/5 | 28.1 ×3, 30.1, 78.3, 110.7, 142.4 |
| `test228_20261124_185154_299126` | random | academy_3 | 6 | 4/5 | 83.8, 129.4, 357.7, 379.5, 443.2 ×2 |
| `test423_20261201_141859_264270` | lie_down_fast | kitchen_mateus | 6 | 5/5 | 9.9 ×2, 11.6, 16.6, 19.9 ×2 |
| `test901_20261206_161200_322628` | walking | room_hugo | 6 | 4/5 | 5.6 ×2, 141.6 ×4 |
| `test964_20261210_205358_026159` | random | room_rodrigo | 6 | 4/5 | 7.0, 69.2, 311.1, 675.2, 1286.5, 1521.7 |
| `test129_20261122_103708_215117` | sit_abrupt | room_hugo | 5 | 5/5 | 8.2 ×5 |
| `test301_20261125_180107_940304` | lie_down_fast | academy_3 | 5 | 5/5 | 8.7 ×5 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 5 | 5/5 | 9.1 ×4, 11.3 |
| `test175_20261122_113159_274478` | door_slam | room_hugo | 4 | 4/5 | 7.1 ×4 |
| `test226_20261124_183126_155659` | random | academy_3 | 4 | 3/5 | 13.3, 123.4 ×2, 223.5 |
| `test430_20261201_142426_834974` | lie_down_fast | kitchen_mateus | 4 | 4/5 | 8.6 ×4 |

103 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test403_20261201_123149_651536` | random | kitchen_mateus | 5 | 14.7, 209.1, 512.5, 544.1, 546.5 |
| `test224_20261122_172340_777847` | random | room_hugo | 4 | 30.8 ×4 |
| `test129_20261122_103708_215117` | sit_abrupt | room_hugo | 3 | 9.9 ×3 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 3 | 11.1 ×3 |
| `test405_20261201_133601_171580` | random | kitchen_mateus | 2 | 72.8, 89.1, 227.8 |
| `test938_20261206_172012_424648` | stumble_recovered | room_hugo | 3 | 7.0 ×3 |
| `test277_20261125_165552_470082` | chores | academy_3 | 2 | 68.2, 115.5 |
| `test402_20261201_121354_007415` | random | kitchen_mateus | 2 | 458.9, 543.2 |
| `test485_20261201_154115_714514` | stand_up_fast | kitchen_mateus | 2 | 8.1 ×2 |
| `test580_20261201_191841_067420` | walking | room_rodrigo | 1 | 37.7, 154.9 |
| `test760_20261202_192239_490651` | door_pass | academy_3 | 2 | 14.3 ×2 |
| `test905_20261206_165356_463737` | lie_down_fast | room_hugo | 2 | 11.9 ×2 |
| `test180_20261122_113456_482260` | door_slam | room_hugo | 1 | 8.5 |
| `test223_20261122_171113_786310` | chores | room_hugo | 1 | 193.5 |
| `test226_20261124_183126_155659` | random | academy_3 | 1 | 281.3 |
| `test228_20261124_185154_299126` | random | academy_3 | 1 | 128.9 |
| `test231_20261124_191527_935850` | walking | academy_3 | 1 | 139.0 |
| `test278_20261125_165916_864906` | chores | academy_3 | 1 | 23.3 |
| `test281_20261125_171154_772400` | sedentary_activity | academy_3 | 1 | 5.8 |
| `test290_20261125_174725_404178` | empty_adjacent_activity | academy_3 | 1 | 42.8 |

12 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.818 (36/44) | 3.1 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 4} | 0.708 | n/a |
| fold 1/5 | 1 | 0.8 | 0.795 (35/44) | 0.774 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 4, 'vigorous': 0, 'walking': 0} | 0.706 | n/a |
| fold 1/5 | 2 | 0.8 | 0.795 (35/44) | 2.32 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.73 | n/a |
| fold 1/5 | 3 | 0.8 | 0.727 (32/44) | 3.1 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 2} | 0.716 | n/a |
| fold 1/5 | 4 | 0.8 | 0.75 (33/44) | 3.1 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.723 | n/a |
| fold 2/5 | 0 | 0.8 | 0.756 (34/45) | 4.64 | {'bend_pickup': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 3} | 0.738 | n/a |
| fold 2/5 | 1 | 0.8 | 0.8 (36/45) | 3.1 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 1} | 0.817 | n/a |
| fold 2/5 | 2 | 0.8 | 0.822 (37/45) | 3.1 | {'bend_pickup': 2, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.838 | n/a |
| fold 2/5 | 3 | 0.8 | 0.667 (30/45) | 3.1 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 3} | 0.744 | n/a |
| fold 2/5 | 4 | 0.8 | 0.8 (36/45) | 4.64 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 3} | 0.815 | n/a |
| fold 3/5 | 0 | 0.8 | 0.591 (26/44) | 2.33 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.623 | n/a |
| fold 3/5 | 1 | 0.8 | 0.636 (28/44) | 3.11 | {'bend_pickup': 1, 'chores': 1, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.695 | n/a |
| fold 3/5 | 2 | 0.8 | 0.568 (25/44) | 3.88 | {'bend_pickup': 1, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.671 | n/a |
| fold 3/5 | 3 | 0.8 | 0.682 (30/44) | 1.55 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 5, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.729 | n/a |
| fold 3/5 | 4 | 0.8 | 0.75 (33/44) | 2.33 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 6, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 1} | 0.732 | n/a |
| fold 4/5 | 0 | 0.8 | 0.659 (29/44) | 21.8 | {'bend_pickup': 0, 'chores': 9, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 12, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 7} | 0.599 | n/a |
| fold 4/5 | 1 | 0.8 | 0.682 (30/44) | 21.8 | {'bend_pickup': 0, 'chores': 9, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 15, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 4} | 0.62 | n/a |
| fold 4/5 | 2 | 0.8 | 0.659 (29/44) | 24.1 | {'bend_pickup': 0, 'chores': 15, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 14, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.522 | n/a |
| fold 4/5 | 3 | 0.8 | 0.75 (33/44) | 17.1 | {'bend_pickup': 0, 'chores': 11, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 11, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.675 | n/a |
| fold 4/5 | 4 | 0.8 | 0.795 (35/44) | 28 | {'bend_pickup': 0, 'chores': 15, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 14, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 7} | 0.687 | n/a |
| fold 5/5 | 0 | 0.8 | 0.711 (32/45) | 1.55 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.772 | n/a |
| fold 5/5 | 1 | 0.8 | 0.822 (37/45) | 2.33 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 2, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 3, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.796 | n/a |
| fold 5/5 | 2 | 0.8 | 0.822 (37/45) | 1.55 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'walking': 0} | 0.811 | n/a |
| fold 5/5 | 3 | 0.8 | 0.844 (38/45) | 3.88 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 5, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.86 | n/a |
| fold 5/5 | 4 | 0.8 | 0.822 (37/45) | 1.55 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 2, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 0} | 0.746 | n/a |
