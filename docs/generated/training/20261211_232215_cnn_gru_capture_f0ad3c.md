# Training run `20261211_232215_cnn_gru_capture_f0ad3c`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2, 3, 4]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 714 captures, 221 fall events
- Rooms: sala_hugo, academy_3, cozinha_mateus, sala_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.83 ms; train throughput: 3.31e+04 windows/s
- Augmentation: time stretch 0.2; gain sigma / noise 0.2 / 0.05

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.748 (827/1105) | 6.79 over 5.83 h (29.2 h summed over seeds) | 0.735 ± 0.0497 | 1.16 |

Seed spread: models of the same fold differ by 0.0421 in fall recall, 1.89 false alarms per hour and 0.0342 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.379 (419/1105) | 355 | 1.89 | 0.0249 (419/16837) |
| 0.05 | 0.863 (954/1105) | 67.1 | 0.558 | 0.217 (954/4387) |
| 0.1 | 0.859 (949/1105) | 33.6 | 0.315 | 0.346 (949/2746) |
| 0.2 | 0.842 (930/1105) | 20.6 | 0.215 | 0.447 (930/2080) |
| 0.3 | 0.829 (916/1105) | 16.2 | 0.179 | 0.496 (916/1847) |
| 0.4 | 0.806 (891/1105) | 14.2 | 0.155 | 0.524 (891/1702) |
| 0.5 | 0.798 (882/1105) | 12 | 0.133 | 0.56 (882/1575) |
| 0.6 | 0.786 (869/1105) | 10.4 | 0.112 | 0.596 (869/1459) |
| 0.7 | 0.765 (845/1105) | 8.51 | 0.0966 | 0.632 (845/1338) |
| 0.8 | 0.748 (827/1105) | 6.79 | 0.081 | 0.673 (827/1229) |
| 0.9 | 0.708 (782/1105) | 4.01 | 0.0549 | 0.759 (782/1030) |
| 0.95 | 0.595 (658/1105) | 1.78 | 0.0297 | 0.844 (658/780) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 5 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.815 (single models: 0.735).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.348 (77/221) | 357 | 1.89 | 0.0228 (77/3378) |
| 0.05 | 0.887 (196/221) | 71.7 | 0.634 | 0.207 (196/948) |
| 0.1 | 0.896 (198/221) | 42 | 0.423 | 0.299 (198/663) |
| 0.2 | 0.896 (198/221) | 25.7 | 0.263 | 0.409 (198/484) |
| 0.3 | 0.887 (196/221) | 15.3 | 0.178 | 0.521 (196/376) |
| 0.4 | 0.86 (190/221) | 9.43 | 0.114 | 0.625 (190/304) |
| 0.5 | 0.833 (184/221) | 5.14 | 0.0778 | 0.73 (184/252) |
| 0.6 | 0.783 (173/221) | 2.57 | 0.0526 | 0.805 (173/215) |
| 0.7 | 0.742 (164/221) | 1.03 | 0.0412 | 0.859 (164/191) |
| 0.8 | 0.652 (144/221) | 0.514 | 0.0275 | 0.894 (144/161) |
| 0.9 | 0.552 (122/221) | 0.171 | 0.0114 | 0.953 (122/128) |
| 0.95 | 0.452 (100/221) | 0.171 | 0.00686 | 0.962 (100/104) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.415 (135/325) | 354 | 1.89 | 0.0355 (135/3804) |
| 0.05 | 0.831 (270/325) | 67.7 | 0.508 | 0.258 (270/1046) |
| 0.1 | 0.852 (277/325) | 33.6 | 0.273 | 0.405 (277/684) |
| 0.2 | 0.846 (275/325) | 20.6 | 0.167 | 0.517 (275/532) |
| 0.3 | 0.84 (273/325) | 16.1 | 0.147 | 0.564 (273/484) |
| 0.4 | 0.825 (268/325) | 13.1 | 0.137 | 0.596 (268/450) |
| 0.5 | 0.825 (268/325) | 11.2 | 0.124 | 0.623 (268/430) |
| 0.6 | 0.834 (271/325) | 9.69 | 0.106 | 0.664 (271/408) |
| 0.7 | 0.818 (266/325) | 8.44 | 0.0959 | 0.693 (266/384) |
| 0.8 | 0.794 (258/325) | 6.87 | 0.0857 | 0.723 (258/357) |
| 0.9 | 0.735 (239/325) | 3.28 | 0.0612 | 0.805 (239/297) |
| 0.95 | 0.615 (200/325) | 0.937 | 0.0429 | 0.877 (200/228) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.4 (26/65) | 355 | 1.9 | 0.0341 (26/763) |
| 0.05 | 0.862 (56/65) | 71.9 | 0.561 | 0.251 (56/223) |
| 0.1 | 0.908 (59/65) | 46.1 | 0.357 | 0.353 (59/167) |
| 0.2 | 0.908 (59/65) | 25.8 | 0.204 | 0.476 (59/124) |
| 0.3 | 0.908 (59/65) | 17.2 | 0.133 | 0.578 (59/102) |
| 0.4 | 0.877 (57/65) | 7.81 | 0.112 | 0.687 (57/83) |
| 0.5 | 0.892 (58/65) | 3.12 | 0.0816 | 0.795 (58/73) |
| 0.6 | 0.815 (53/65) | 0.781 | 0.051 | 0.855 (53/62) |
| 0.7 | 0.769 (50/65) | 0.781 | 0.051 | 0.862 (50/58) |
| 0.8 | 0.692 (45/65) | 0.781 | 0.051 | 0.865 (45/52) |
| 0.9 | 0.646 (42/65) | 0 | 0.0306 | 0.933 (42/45) |
| 0.95 | 0.462 (30/65) | 0 | 0.0204 | 0.938 (30/32) |

### cozinha_mateus

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.508 (132/260) | 354 | 2 | 0.035 (132/3773) |
| 0.05 | 0.908 (236/260) | 117 | 0.68 | 0.176 (236/1340) |
| 0.1 | 0.8 (208/260) | 59.6 | 0.419 | 0.259 (208/802) |
| 0.2 | 0.731 (190/260) | 34.2 | 0.295 | 0.341 (190/557) |
| 0.3 | 0.696 (181/260) | 25.3 | 0.249 | 0.385 (181/470) |
| 0.4 | 0.635 (165/260) | 22.7 | 0.204 | 0.399 (165/414) |
| 0.5 | 0.608 (158/260) | 18 | 0.168 | 0.439 (158/360) |
| 0.6 | 0.569 (148/260) | 14.4 | 0.142 | 0.471 (148/314) |
| 0.7 | 0.515 (134/260) | 10.9 | 0.12 | 0.502 (134/267) |
| 0.8 | 0.496 (129/260) | 7.97 | 0.0968 | 0.558 (129/231) |
| 0.9 | 0.458 (119/260) | 3.44 | 0.0667 | 0.684 (119/174) |
| 0.95 | 0.346 (90/260) | 0.938 | 0.0366 | 0.783 (90/115) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.442 (23/52) | 356 | 2 | 0.0304 (23/757) |
| 0.05 | 0.981 (51/52) | 130 | 0.763 | 0.172 (51/297) |
| 0.1 | 0.885 (46/52) | 68.8 | 0.548 | 0.242 (46/190) |
| 0.2 | 0.827 (43/52) | 43 | 0.366 | 0.319 (43/135) |
| 0.3 | 0.769 (40/52) | 20.3 | 0.226 | 0.444 (40/90) |
| 0.4 | 0.692 (36/52) | 12.5 | 0.14 | 0.537 (36/67) |
| 0.5 | 0.615 (32/52) | 6.25 | 0.0968 | 0.64 (32/50) |
| 0.6 | 0.538 (28/52) | 3.13 | 0.0645 | 0.718 (28/39) |
| 0.7 | 0.481 (25/52) | 0.782 | 0.0538 | 0.781 (25/32) |
| 0.8 | 0.385 (20/52) | 0 | 0.0323 | 0.833 (20/24) |
| 0.9 | 0.25 (13/52) | 0 | 0.0108 | 0.929 (13/14) |
| 0.95 | 0.212 (11/52) | 0 | 0.0108 | 0.917 (11/12) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.435 (111/255) | 357 | 1.76 | 0.0173 (111/6432) |
| 0.05 | 0.984 (251/255) | 43.6 | 0.522 | 0.203 (251/1236) |
| 0.1 | 0.965 (246/255) | 17.5 | 0.271 | 0.357 (246/689) |
| 0.2 | 0.933 (238/255) | 9.65 | 0.184 | 0.468 (238/509) |
| 0.3 | 0.922 (235/255) | 7.81 | 0.156 | 0.511 (235/460) |
| 0.4 | 0.914 (233/255) | 7.02 | 0.132 | 0.543 (233/429) |
| 0.5 | 0.894 (228/255) | 5.98 | 0.115 | 0.573 (228/398) |
| 0.6 | 0.89 (227/255) | 5.34 | 0.0937 | 0.61 (227/372) |
| 0.7 | 0.878 (224/255) | 4.39 | 0.0797 | 0.647 (224/346) |
| 0.8 | 0.863 (220/255) | 3.59 | 0.0671 | 0.683 (220/322) |
| 0.9 | 0.831 (212/255) | 2.63 | 0.0418 | 0.76 (212/279) |
| 0.95 | 0.749 (191/255) | 1.75 | 0.0228 | 0.827 (191/231) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.412 (21/51) | 358 | 1.76 | 0.0163 (21/1291) |
| 0.05 | 1 (51/51) | 43.5 | 0.595 | 0.196 (51/260) |
| 0.1 | 1 (51/51) | 21.1 | 0.373 | 0.307 (51/166) |
| 0.2 | 0.98 (50/51) | 10.8 | 0.234 | 0.431 (50/116) |
| 0.3 | 0.98 (50/51) | 5.98 | 0.165 | 0.549 (50/91) |
| 0.4 | 0.98 (50/51) | 5.18 | 0.0886 | 0.649 (50/77) |
| 0.5 | 0.922 (47/51) | 3.19 | 0.057 | 0.734 (47/64) |
| 0.6 | 0.882 (45/51) | 2.39 | 0.038 | 0.789 (45/57) |
| 0.7 | 0.863 (44/51) | 1.2 | 0.0316 | 0.846 (44/52) |
| 0.8 | 0.784 (40/51) | 0.797 | 0.019 | 0.889 (40/45) |
| 0.9 | 0.647 (33/51) | 0.399 | 0.00633 | 0.943 (33/35) |
| 0.95 | 0.549 (28/51) | 0.399 | 0 | 0.966 (28/29) |

### sala_rodrigo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.155 (41/265) | 356 | 2 | 0.0145 (41/2828) |
| 0.05 | 0.743 (197/265) | 59.4 | 0.552 | 0.258 (197/765) |
| 0.1 | 0.823 (218/265) | 43.2 | 0.33 | 0.382 (218/571) |
| 0.2 | 0.857 (227/265) | 33.8 | 0.239 | 0.471 (227/482) |
| 0.3 | 0.857 (227/265) | 28.8 | 0.184 | 0.524 (227/433) |
| 0.4 | 0.849 (225/265) | 25.7 | 0.164 | 0.55 (225/409) |
| 0.5 | 0.86 (228/265) | 23 | 0.139 | 0.589 (228/387) |
| 0.6 | 0.842 (223/265) | 21.2 | 0.12 | 0.611 (223/365) |
| 0.7 | 0.834 (221/265) | 18.1 | 0.102 | 0.648 (221/341) |
| 0.8 | 0.83 (220/265) | 15.2 | 0.0841 | 0.69 (220/319) |
| 0.9 | 0.8 (212/265) | 10.7 | 0.0591 | 0.757 (212/280) |
| 0.95 | 0.668 (177/265) | 4.71 | 0.0205 | 0.859 (177/206) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.132 (7/53) | 357 | 2 | 0.0123 (7/567) |
| 0.05 | 0.717 (38/53) | 66.8 | 0.648 | 0.226 (38/168) |
| 0.1 | 0.792 (42/53) | 58.9 | 0.455 | 0.3 (42/140) |
| 0.2 | 0.868 (46/53) | 45.8 | 0.273 | 0.422 (46/109) |
| 0.3 | 0.887 (47/53) | 34 | 0.205 | 0.505 (47/93) |
| 0.4 | 0.887 (47/53) | 20.9 | 0.136 | 0.61 (47/77) |
| 0.5 | 0.887 (47/53) | 13.1 | 0.0909 | 0.723 (47/65) |
| 0.6 | 0.887 (47/53) | 5.24 | 0.0682 | 0.825 (47/57) |
| 0.7 | 0.849 (45/53) | 1.31 | 0.0341 | 0.918 (45/49) |
| 0.8 | 0.736 (39/53) | 0 | 0.0114 | 0.975 (39/40) |
| 0.9 | 0.642 (34/53) | 0 | 0 | 1 (34/34) |
| 0.95 | 0.585 (31/53) | 0 | 0 | 1 (31/31) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test580_20261201_191841_067420` | walking | sala_rodrigo | 29 | 5/5 | 21.2 ×4, 37.5, 79.3 ×2, 94.4, 99.4, 124.6, 137.3, 154.9, 161.8, 167.6, 177.7, 182.0, 193.6 ×2, 198.5, 219.7 ×2, 239.1, 240.8, 248.5, 261.5 ×2, 266.2, 277.5, 298.4 |
| `test581_20261201_192539_385554` | walking | sala_rodrigo | 28 | 5/5 | 5.3, 17.7 ×2, 31.0, 56.2, 74.0 ×3, 107.9 ×2, 123.2, 137.1, 152.7 ×3, 165.7, 177.5 ×2, 209.5 ×2, 248.0, 255.9 ×2, 269.3, 281.6 ×2, 294.5 ×2 |
| `test405_20261201_133601_171580` | random | cozinha_mateus | 20 | 5/5 | 18.1, 80.5, 89.2 ×2, 150.3, 152.0, 165.2, 183.4, 214.6, 227.3, 242.1 ×2, 276.1, 330.3, 340.6, 343.3, 362.9 ×2, 392.6 ×2 |
| `test224_20261122_172340_777847` | random | sala_hugo | 16 | 5/5 | 5.3, 11.7 ×3, 30.5 ×4, 77.3 ×3, 335.3, 536.0 ×2, 740.8 ×2 |
| `test278_20261125_165916_864906` | chores | academy_3 | 15 | 5/5 | 8.0, 19.3, 45.4, 80.7 ×2, 95.3, 119.0 ×2, 125.7 ×2, 142.6 ×2, 160.1, 161.8 ×2 |
| `test955_20261206_175417_117086` | random | sala_hugo | 15 | 5/5 | 68.9 ×5, 80.0 ×2, 86.5, 101.6 ×2, 102.8, 463.0, 590.2, 593.1, 1016.9 |
| `test403_20261201_123149_651536` | random | cozinha_mateus | 12 | 5/5 | 8.6 ×2, 14.5, 131.2 ×2, 262.9, 365.1 ×2, 500.7, 530.7, 546.3, 555.9 |
| `test402_20261201_121354_007415` | random | cozinha_mateus | 9 | 5/5 | 190.1, 191.6, 228.5, 286.5 ×3, 456.5 ×2, 579.4 |
| `test228_20261124_185154_299126` | random | academy_3 | 8 | 5/5 | 5.3, 67.1 ×2, 83.1, 112.1, 129.2, 345.2, 443.3 |
| `test227_20261124_183834_557085` | random | academy_3 | 7 | 4/5 | 8.2, 38.5, 164.2, 243.9, 415.3 ×2, 569.6 |
| `test226_20261124_183126_155659` | random | academy_3 | 6 | 4/5 | 13.3, 66.3, 123.1 ×2, 223.0 ×2 |
| `test477_20261201_152110_802749` | walking | cozinha_mateus | 6 | 5/5 | 37.7, 270.5, 288.8, 333.2 ×2, 518.5 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 5 | 3/5 | 10.1, 13.0, 269.1 ×2, 287.3 |
| `test301_20261125_180107_940304` | lie_down_fast | academy_3 | 5 | 5/5 | 8.7 ×5 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 5 | 5/5 | 9.1 ×5 |
| `test430_20261201_142426_834974` | lie_down_fast | cozinha_mateus | 5 | 5/5 | 8.5 ×5 |
| `test474_20261201_151420_427090` | bend_pickup | cozinha_mateus | 5 | 5/5 | 9.9 ×3, 11.9 ×2 |
| `test703_20261202_182646_007132` | sit_abrupt | academy_3 | 5 | 5/5 | 8.9 ×5 |
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 4 | 4/5 | 7.5, 15.4 ×3 |
| `test175_20261122_113159_274478` | door_slam | sala_hugo | 4 | 4/5 | 6.8 ×4 |

113 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test402_20261201_121354_007415` | random | cozinha_mateus | 4 | 99.9, 129.7, 231.9, 582.8, 711.7 |
| `test405_20261201_133601_171580` | random | cozinha_mateus | 4 | 74.9, 107.8, 222.3, 263.1, 271.0 |
| `test278_20261125_165916_864906` | chores | academy_3 | 3 | 48.8 ×2, 119.8, 160.6 |
| `test129_20261122_103708_215117` | sit_abrupt | sala_hugo | 3 | 9.9 ×3 |
| `test793_20261202_155618_945663` | chores | cozinha_mateus | 3 | 97.7, 140.2, 218.5 |
| `test115_20261121_194342_030383` | lie_down_fast | sala_hugo | 2 | 10.4, 11.6 |
| `test220_20261122_152816_571072` | random | sala_hugo | 2 | 278.5, 293.1 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 2 | 215.6, 270.8 |
| `test226_20261124_183126_155659` | random | academy_3 | 1 | 5.1, 68.5 |
| `test228_20261124_185154_299126` | random | academy_3 | 2 | 111.8 ×2 |
| `test277_20261125_165552_470082` | chores | academy_3 | 2 | 42.5, 66.3 |
| `test326_20261125_182234_797180` | stumble_recovered | academy_3 | 2 | 11.5 ×2 |
| `test403_20261201_123149_651536` | random | cozinha_mateus | 2 | 546.5, 555.4 |
| `test423_20261201_141859_264270` | lie_down_fast | cozinha_mateus | 2 | 11.8, 19.5 |
| `test464_20261201_150322_512358` | crouch_kneel | cozinha_mateus | 2 | 5.3, 10.6 |
| `test769_20261202_152005_889974` | door_pass | cozinha_mateus | 2 | 8.2 ×2 |
| `test938_20261206_172012_424648` | stumble_recovered | sala_hugo | 2 | 7.0 ×2 |
| `test955_20261206_175417_117086` | random | sala_hugo | 2 | 103.3, 787.5 |
| `test110_20261121_194050_742591` | lie_down_fast | sala_hugo | 1 | 17.8 |
| `test114_20261121_194311_446702` | lie_down_fast | sala_hugo | 1 | 15.4 |

22 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.75 (33/44) | 3.42 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 2, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.663 | n/a |
| fold 1/5 | 1 | 0.8 | 0.795 (35/44) | 3.42 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.701 | n/a |
| fold 1/5 | 2 | 0.8 | 0.773 (34/44) | 4.27 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 6, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 0} | 0.682 | n/a |
| fold 1/5 | 3 | 0.8 | 0.705 (31/44) | 2.56 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 4, 'sitting': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.671 | n/a |
| fold 1/5 | 4 | 0.8 | 0.682 (30/44) | 2.56 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.665 | n/a |
| fold 2/5 | 0 | 0.8 | 0.844 (38/45) | 6.01 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 3, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 6, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.777 | n/a |
| fold 2/5 | 1 | 0.8 | 0.733 (33/45) | 10.3 | {'bend_pickup': 1, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 11, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.719 | n/a |
| fold 2/5 | 2 | 0.8 | 0.822 (37/45) | 5.15 | {'bend_pickup': 1, 'chores': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 6, 'sit_abrupt': 5, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 0} | 0.761 | n/a |
| fold 2/5 | 3 | 0.8 | 0.778 (35/45) | 10.3 | {'bend_pickup': 1, 'chores': 1, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 10, 'sit_abrupt': 5, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.698 | n/a |
| fold 2/5 | 4 | 0.8 | 0.778 (35/45) | 10.3 | {'bend_pickup': 2, 'chores': 3, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'pet': 0, 'random': 7, 'sit_abrupt': 2, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.699 | n/a |
| fold 3/5 | 0 | 0.8 | 0.705 (31/44) | 2.56 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.765 | n/a |
| fold 3/5 | 1 | 0.8 | 0.705 (31/44) | 3.42 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.802 | n/a |
| fold 3/5 | 2 | 0.8 | 0.659 (29/44) | 7.69 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.7 | n/a |
| fold 3/5 | 3 | 0.8 | 0.659 (29/44) | 3.42 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.735 | n/a |
| fold 3/5 | 4 | 0.8 | 0.727 (32/44) | 5.13 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 3, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.682 | n/a |
| fold 4/5 | 0 | 0.8 | 0.75 (33/44) | 18.1 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 15} | 0.698 | n/a |
| fold 4/5 | 1 | 0.8 | 0.864 (38/44) | 12 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'lying': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 8} | 0.823 | n/a |
| fold 4/5 | 2 | 0.8 | 0.841 (37/44) | 12 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 3, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 10} | 0.772 | n/a |
| fold 4/5 | 3 | 0.8 | 0.818 (36/44) | 10.3 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 4, 'vigorous': 0, 'walking': 8} | 0.771 | n/a |
| fold 4/5 | 4 | 0.8 | 0.773 (34/44) | 18.9 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 1, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 19} | 0.697 | n/a |
| fold 5/5 | 0 | 0.8 | 0.727 (32/44) | 4.3 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 4} | 0.768 | n/a |
| fold 5/5 | 1 | 0.8 | 0.727 (32/44) | 1.72 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 3, 'lying': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.797 | n/a |
| fold 5/5 | 2 | 0.8 | 0.591 (26/44) | 3.44 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 1} | 0.724 | n/a |
| fold 5/5 | 3 | 0.8 | 0.75 (33/44) | 5.16 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 1, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 1, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.82 | n/a |
| fold 5/5 | 4 | 0.8 | 0.75 (33/44) | 3.44 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.789 | n/a |
