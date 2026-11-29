# Training run `20261129_124041_cnn_gru_capture_a1ead4`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 268 captures, 98 fall events
- Rooms: sala_hugo, academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.61 ms; train throughput: 8.1e+03 windows/s

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.663 (195/294) | 27.8 over 2.51 h (7.53 h summed over seeds) | 0.529 ± 0.0646 | 1.79 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.5 (147/294) | 342 | 1.66 | 0.0375 (147/3916) |
| 0.05 | 0.622 (183/294) | 155 | 0.873 | 0.0928 (183/1973) |
| 0.1 | 0.653 (192/294) | 108 | 0.636 | 0.133 (192/1443) |
| 0.2 | 0.67 (197/294) | 79.8 | 0.498 | 0.173 (197/1139) |
| 0.3 | 0.667 (196/294) | 68.5 | 0.43 | 0.194 (196/1009) |
| 0.4 | 0.68 (200/294) | 58.7 | 0.379 | 0.222 (200/901) |
| 0.5 | 0.687 (202/294) | 50.9 | 0.349 | 0.246 (202/822) |
| 0.6 | 0.673 (198/294) | 44.8 | 0.309 | 0.264 (198/751) |
| 0.7 | 0.663 (195/294) | 37 | 0.276 | 0.291 (195/669) |
| 0.8 | 0.663 (195/294) | 27.8 | 0.228 | 0.346 (195/563) |
| 0.9 | 0.605 (178/294) | 15.1 | 0.134 | 0.467 (178/381) |
| 0.95 | 0.456 (134/294) | 5.18 | 0.0461 | 0.65 (134/206) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.605 (single models: 0.529).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.49 (48/98) | 355 | 1.68 | 0.0357 (48/1344) |
| 0.05 | 0.582 (57/98) | 176 | 1.03 | 0.0762 (57/748) |
| 0.1 | 0.684 (67/98) | 132 | 0.809 | 0.115 (67/583) |
| 0.2 | 0.714 (70/98) | 98.4 | 0.592 | 0.155 (70/452) |
| 0.3 | 0.714 (70/98) | 75.3 | 0.533 | 0.185 (70/379) |
| 0.4 | 0.755 (74/98) | 47.8 | 0.329 | 0.278 (74/266) |
| 0.5 | 0.735 (72/98) | 33.9 | 0.289 | 0.324 (72/222) |
| 0.6 | 0.745 (73/98) | 25.1 | 0.204 | 0.406 (73/180) |
| 0.7 | 0.622 (61/98) | 16.3 | 0.132 | 0.459 (61/133) |
| 0.8 | 0.622 (61/98) | 10.8 | 0.0855 | 0.555 (61/110) |
| 0.9 | 0.459 (45/98) | 3.19 | 0.0263 | 0.738 (45/61) |
| 0.95 | 0.296 (29/98) | 0.797 | 0.0197 | 0.853 (29/34) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.531 (78/147) | 339 | 1.69 | 0.0458 (78/1703) |
| 0.05 | 0.626 (92/147) | 183 | 0.8 | 0.0959 (92/959) |
| 0.1 | 0.639 (94/147) | 131 | 0.533 | 0.132 (94/710) |
| 0.2 | 0.646 (95/147) | 94.2 | 0.408 | 0.175 (95/543) |
| 0.3 | 0.673 (99/147) | 79.3 | 0.317 | 0.208 (99/476) |
| 0.4 | 0.694 (102/147) | 65.3 | 0.292 | 0.244 (102/418) |
| 0.5 | 0.694 (102/147) | 54.6 | 0.275 | 0.274 (102/372) |
| 0.6 | 0.68 (100/147) | 46.1 | 0.242 | 0.3 (100/333) |
| 0.7 | 0.68 (100/147) | 38.4 | 0.208 | 0.336 (100/298) |
| 0.8 | 0.687 (101/147) | 27.7 | 0.175 | 0.404 (101/250) |
| 0.9 | 0.707 (104/147) | 16.2 | 0.125 | 0.542 (104/192) |
| 0.95 | 0.619 (91/147) | 6.86 | 0.0667 | 0.689 (91/132) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.51 (25/49) | 355 | 1.75 | 0.0424 (25/589) |
| 0.05 | 0.612 (30/49) | 205 | 1.02 | 0.0817 (30/367) |
| 0.1 | 0.735 (36/49) | 159 | 0.825 | 0.124 (36/291) |
| 0.2 | 0.755 (37/49) | 114 | 0.525 | 0.171 (37/217) |
| 0.3 | 0.755 (37/49) | 86.5 | 0.45 | 0.209 (37/177) |
| 0.4 | 0.714 (35/49) | 53.5 | 0.225 | 0.289 (35/121) |
| 0.5 | 0.735 (36/49) | 33.8 | 0.2 | 0.375 (36/96) |
| 0.6 | 0.776 (38/49) | 25.5 | 0.15 | 0.463 (38/82) |
| 0.7 | 0.633 (31/49) | 14 | 0.075 | 0.544 (31/57) |
| 0.8 | 0.633 (31/49) | 8.24 | 0.025 | 0.66 (31/47) |
| 0.9 | 0.531 (26/49) | 4.12 | 0.025 | 0.788 (26/33) |
| 0.95 | 0.531 (26/49) | 0.824 | 0.025 | 0.929 (26/28) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (69/147) | 345 | 1.64 | 0.0312 (69/2213) |
| 0.05 | 0.619 (91/147) | 129 | 0.899 | 0.0897 (91/1014) |
| 0.1 | 0.667 (98/147) | 85.9 | 0.673 | 0.134 (98/733) |
| 0.2 | 0.694 (102/147) | 66.4 | 0.53 | 0.171 (102/596) |
| 0.3 | 0.66 (97/147) | 58.4 | 0.47 | 0.182 (97/533) |
| 0.4 | 0.667 (98/147) | 52.5 | 0.411 | 0.203 (98/483) |
| 0.5 | 0.68 (100/147) | 47.3 | 0.375 | 0.222 (100/450) |
| 0.6 | 0.667 (98/147) | 43.5 | 0.333 | 0.234 (98/418) |
| 0.7 | 0.646 (95/147) | 35.8 | 0.301 | 0.256 (95/371) |
| 0.8 | 0.639 (94/147) | 27.8 | 0.247 | 0.3 (94/313) |
| 0.9 | 0.503 (74/147) | 14.1 | 0.137 | 0.392 (74/189) |
| 0.95 | 0.293 (43/147) | 3.6 | 0.0387 | 0.581 (43/74) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (23/49) | 355 | 1.66 | 0.0305 (23/755) |
| 0.05 | 0.551 (27/49) | 150 | 1.03 | 0.0709 (27/381) |
| 0.1 | 0.633 (31/49) | 107 | 0.804 | 0.106 (31/292) |
| 0.2 | 0.673 (33/49) | 83.3 | 0.616 | 0.14 (33/235) |
| 0.3 | 0.673 (33/49) | 64.8 | 0.562 | 0.163 (33/202) |
| 0.4 | 0.796 (39/49) | 42.4 | 0.366 | 0.269 (39/145) |
| 0.5 | 0.735 (36/49) | 34 | 0.321 | 0.286 (36/126) |
| 0.6 | 0.714 (35/49) | 24.7 | 0.223 | 0.357 (35/98) |
| 0.7 | 0.612 (30/49) | 18.5 | 0.152 | 0.395 (30/76) |
| 0.8 | 0.612 (30/49) | 13.1 | 0.107 | 0.476 (30/63) |
| 0.9 | 0.388 (19/49) | 2.31 | 0.0268 | 0.679 (19/28) |
| 0.95 | 0.0612 (3/49) | 0.772 | 0.0179 | 0.5 (3/6) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test224_20261122_172340_777847` | random | sala_hugo | 25 | 3/3 | 14.2, 24.5 ×2, 29.6, 56.6 ×3, 82.7 ×2, 137.3, 265.0, 310.1, 314.9, 351.2, 352.4, 392.2, 502.9, 597.5 ×2, 664.2 ×3, 689.2 ×2, 734.7 |
| `test227_20261124_183834_557085` | random | academy_3 | 25 | 3/3 | 40.9, 43.5, 88.1, 93.9, 102.5, 135.2 ×2, 145.3, 176.0, 240.8, 248.0, 256.4, 266.5, 327.4, 397.0, 417.2, 436.4, 448.6, 464.2, 529.7, 539.8, 554.6 ×2, 688.6, 697.0 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 22 | 3/3 | 7.3, 11.1, 30.1, 78.1 ×3, 92.2 ×3, 108.5, 133.3, 134.7, 141.4, 143.3, 152.0, 153.4, 158.5, 162.1, 166.1, 170.9, 176.9 ×2 |
| `test278_20261125_165916_864906` | chores | academy_3 | 22 | 3/3 | 7.8 ×3, 20.2, 26.5 ×2, 32.5, 37.7, 46.1 ×2, 73.7, 81.1 ×2, 95.1 ×2, 118.4, 133.9 ×2, 143.1, 150.8, 152.9, 174.8 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 19 | 2/3 | 24.8, 36.3, 46.4, 56.5, 66.8, 77.6, 82.6, 87.9, 98.2, 122.7, 149.1, 159.2, 169.3, 181.0, 206.5, 224.0, 234.1, 245.8, 279.2 |
| `test228_20261124_185154_299126` | random | academy_3 | 17 | 3/3 | 28.9, 36.1, 48.8, 57.9, 116.9, 127.3, 128.7, 140.0, 345.2, 364.5 ×2, 377.8 ×2, 443.6, 505.1 ×2, 626.2 |
| `test220_20261122_152816_571072` | random | sala_hugo | 16 | 3/3 | 5.3 ×2, 7.3, 41.8, 51.4, 172.5 ×2, 175.3, 182.5, 195.9, 197.1, 232.9, 309.7, 537.7, 675.4 ×2 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 12 | 3/3 | 10.9 ×2, 35.1, 47.0 ×2, 68.5 ×2, 86.2 ×2, 100.1, 116.1 ×2 |
| `test226_20261124_183126_155659` | random | academy_3 | 12 | 3/3 | 8.7, 20.9, 49.0, 144.8, 179.3, 204.3, 259.6 ×3, 269.3, 284.0, 299.1 |
| `test230_20261124_190919_746289` | walking | academy_3 | 11 | 3/3 | 55.8 ×3, 127.3, 145.5 ×2, 189.4, 223.6 ×2, 267.4, 290.5 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 8 | 1/3 | 10.6, 21.4, 83.6, 106.9, 118.4, 217.5, 231.7, 298.1 |
| `test277_20261125_165552_470082` | chores | academy_3 | 7 | 1/3 | 16.4, 26.5, 48.5, 65.6, 82.4, 94.9, 115.5 |
| `test207_20261122_124504_680940` | random | sala_hugo | 6 | 3/3 | 40.6, 102.5, 149.6, 193.7, 230.6 ×2 |
| `test110_20261121_194050_742591` | lie_down_fast | sala_hugo | 5 | 3/3 | 8.9 ×3, 18.9 ×2 |
| `test192_20261122_114846_723245` | jump_stomp_clap | sala_hugo | 4 | 3/3 | 8.8 ×3, 20.0 |
| `test229_20261124_190609_733316` | random | academy_3 | 4 | 1/3 | 65.3, 79.7, 93.7, 114.8 |
| `test95_20261121_191248_085160` | fall_recovered | sala_hugo | 4 | 3/3 | 6.1, 24.3 ×3 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 3 | 3/3 | 7.0 ×3 |
| `test121_20261121_194721_030172` | lie_down_fast | sala_hugo | 3 | 3/3 | 6.6 ×3 |
| `test123_20261121_194954_372417` | sit_abrupt | sala_hugo | 3 | 3/3 | 9.3 ×3 |

93 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 4 | 6.8, 8.7, 29.8, 33.2, 38.0, 39.4, 45.9, 63.2, 79.5, 96.1 ×2, 142.6 ×2, 152.0 |
| `test230_20261124_190919_746289` | walking | academy_3 | 5 | 6.1, 35.0 ×2, 55.6 ×2, 67.7, 86.0, 145.9 ×2, 212.0, 261.4, 273.9, 283.0 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 6 | 50.9, 53.6, 78.1, 92.9, 167.1 ×2, 168.8, 176.9, 179.8 ×2 |
| `test226_20261124_183126_155659` | random | academy_3 | 5 | 5.1, 12.5, 90.9 ×2, 149.6, 187.3, 223.3, 238.4, 253.3, 260.0 |
| `test227_20261124_183834_557085` | random | academy_3 | 3 | 21.4, 134.9, 152.5, 160.4, 178.4, 212.8 ×2, 247.5, 267.2 |
| `test228_20261124_185154_299126` | random | academy_3 | 5 | 40.4, 48.5, 50.7, 111.9, 332.5, 494.5, 505.5, 762.8, 764.2 |
| `test16_20261118_172302_518072` | fall_from_chair | academy_3 | 8 | 6.9 ×8 |
| `test224_20261122_172340_777847` | random | sala_hugo | 4 | 24.8 ×2, 57.2 ×2, 387.4 ×3, 686.2 |
| `test277_20261125_165552_470082` | chores | academy_3 | 5 | 17.3, 32.5, 60.3, 65.6, 83.8, 102.3 ×2 |
| `test30_20261118_175332_499564` | fall_backward | academy_3 | 7 | 7.5 ×7 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 3 | 17.8, 56.7, 68.5, 83.3, 99.9 ×2 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 3 | 15.7, 40.1, 50.3 ×3, 165.7 |
| `test220_20261122_152816_571072` | random | sala_hugo | 3 | 236.7, 353.6, 381.4, 384.1, 465.7 |
| `test274_20261125_165121_747908` | fall_recovered | academy_3 | 5 | 13.5 ×5 |
| `test58_20261121_181556_652487` | fall_forward | sala_hugo | 5 | 8.2 ×5 |
| `test70_20261121_182905_191249` | fall_backward | sala_hugo | 5 | 5.6, 12.8 ×4 |
| `test72_20261121_183040_748109` | fall_backward | sala_hugo | 5 | 11.1 ×5 |
| `test207_20261122_124504_680940` | random | sala_hugo | 4 | 32.9, 34.4, 36.5, 169.7 |
| `test57_20261121_181511_544289` | fall_forward | sala_hugo | 4 | 8.5 ×4 |
| `test61_20261121_182102_899562` | fall_backward | sala_hugo | 4 | 12.5 ×4 |

69 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.7 (14/20) | 11.9 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.447 | n/a |
| fold 1/5 | 1 | 0.8 | 0.75 (15/20) | 23.9 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 12, 'sedentary_activity': 0, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.607 | n/a |
| fold 1/5 | 2 | 0.8 | 0.7 (14/20) | 5.97 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.557 | n/a |
| fold 2/5 | 0 | 0.8 | 0.75 (15/20) | 48.5 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 2, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'lying': 0, 'random': 15, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 3, 'walking': 9} | 0.487 | n/a |
| fold 2/5 | 1 | 0.8 | 0.65 (13/20) | 32.3 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 6, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 3, 'lie_down_fast': 3, 'lying': 0, 'random': 1, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'walking': 15} | 0.593 | n/a |
| fold 2/5 | 2 | 0.8 | 0.75 (15/20) | 38.4 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 4, 'fall_side_left': 0, 'fall_side_right': 2, 'jump_stomp_clap': 2, 'lie_down_fast': 2, 'lying': 0, 'random': 9, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 4, 'walking': 10} | 0.657 | n/a |
| fold 3/5 | 0 | 0.8 | 0.4 (8/20) | 3.97 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.575 | n/a |
| fold 3/5 | 1 | 0.8 | 0.65 (13/20) | 87.4 | {'bend_pickup': 1, 'chores': 15, 'crouch_kneel': 4, 'door_pass': 3, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 3, 'fall_forward': 2, 'fall_recovered': 4, 'fall_side_left': 2, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 10, 'sedentary_activity': 1, 'sit_abrupt': 3, 'stand_up_fast': 0, 'stumble_recovered': 4, 'vigorous': 0, 'walking': 18} | 0.589 | n/a |
| fold 3/5 | 2 | 0.8 | 0.35 (7/20) | 1.99 | {'bend_pickup': 0, 'chores': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 0} | 0.489 | n/a |
| fold 4/5 | 0 | 0.8 | 0.632 (12/19) | 17.8 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 1, 'fall_forward': 1, 'fall_from_chair': 0, 'fall_recovered': 1, 'fall_side_left': 1, 'fall_side_right': 0, 'lie_down_fast': 3, 'random': 9, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.46 | n/a |
| fold 4/5 | 1 | 0.8 | 0.632 (12/19) | 13.8 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 1, 'fall_backward': 1, 'fall_forward': 1, 'fall_from_chair': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 3, 'random': 6, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.521 | n/a |
| fold 4/5 | 2 | 0.8 | 0.632 (12/19) | 13.8 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 3, 'random': 7, 'sedentary_activity': 0, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.471 | n/a |
| fold 5/5 | 0 | 0.8 | 0.947 (18/19) | 43.7 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 12, 'sit_abrupt': 3, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 2} | 0.538 | n/a |
| fold 5/5 | 1 | 0.8 | 0.684 (13/19) | 35.7 | {'bend_pickup': 0, 'chores': 6, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 7, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 5} | 0.525 | n/a |
| fold 5/5 | 2 | 0.8 | 0.737 (14/19) | 37.7 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 6, 'sit_abrupt': 1, 'sitting': 1, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 4} | 0.424 | n/a |
