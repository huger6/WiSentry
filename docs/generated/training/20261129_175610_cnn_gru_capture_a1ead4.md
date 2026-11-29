# Training run `20261129_175610_cnn_gru_capture_a1ead4`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 268 captures, 98 fall events
- Rooms: sala_hugo, academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.4 ms; train throughput: 1.95e+04 windows/s

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.694 (204/294) | 20.7 over 2.51 h (7.53 h summed over seeds) | 0.502 ± 0.0697 | 1.99 |

Seed spread: models of the same fold differ by 0.0801 in fall recall, 10.6 false alarms per hour and 0.0402 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.5 (147/294) | 348 | 1.65 | 0.0371 (147/3958) |
| 0.05 | 0.639 (188/294) | 155 | 0.842 | 0.0964 (188/1950) |
| 0.1 | 0.694 (204/294) | 103 | 0.618 | 0.145 (204/1406) |
| 0.2 | 0.707 (208/294) | 76.2 | 0.476 | 0.189 (208/1098) |
| 0.3 | 0.711 (209/294) | 62.5 | 0.386 | 0.222 (209/943) |
| 0.4 | 0.728 (214/294) | 52.5 | 0.331 | 0.258 (214/831) |
| 0.5 | 0.728 (214/294) | 45.4 | 0.296 | 0.285 (214/752) |
| 0.6 | 0.728 (214/294) | 38.8 | 0.259 | 0.318 (214/673) |
| 0.7 | 0.724 (213/294) | 29.6 | 0.217 | 0.371 (213/574) |
| 0.8 | 0.694 (204/294) | 20.7 | 0.158 | 0.443 (204/460) |
| 0.9 | 0.619 (182/294) | 9.96 | 0.0921 | 0.58 (182/314) |
| 0.95 | 0.415 (122/294) | 2.92 | 0.0504 | 0.718 (122/170) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.588 (single models: 0.502).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.5 (49/98) | 353 | 1.68 | 0.0366 (49/1339) |
| 0.05 | 0.612 (60/98) | 170 | 0.967 | 0.0838 (60/716) |
| 0.1 | 0.653 (64/98) | 121 | 0.724 | 0.119 (64/536) |
| 0.2 | 0.714 (70/98) | 92.4 | 0.566 | 0.163 (70/430) |
| 0.3 | 0.786 (77/98) | 65.3 | 0.454 | 0.228 (77/338) |
| 0.4 | 0.776 (76/98) | 43.4 | 0.316 | 0.304 (76/250) |
| 0.5 | 0.776 (76/98) | 27.5 | 0.217 | 0.4 (76/190) |
| 0.6 | 0.755 (74/98) | 17.1 | 0.164 | 0.49 (74/151) |
| 0.7 | 0.684 (67/98) | 11.6 | 0.0789 | 0.593 (67/113) |
| 0.8 | 0.622 (61/98) | 5.18 | 0.0526 | 0.718 (61/85) |
| 0.9 | 0.541 (53/98) | 1.59 | 0.0395 | 0.815 (53/65) |
| 0.95 | 0.296 (29/98) | 0.398 | 0.0197 | 0.853 (29/34) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.524 (77/147) | 352 | 1.7 | 0.044 (77/1749) |
| 0.05 | 0.639 (94/147) | 190 | 0.8 | 0.0958 (94/981) |
| 0.1 | 0.66 (97/147) | 126 | 0.567 | 0.139 (97/698) |
| 0.2 | 0.66 (97/147) | 91.7 | 0.383 | 0.184 (97/527) |
| 0.3 | 0.673 (99/147) | 74.4 | 0.292 | 0.22 (99/450) |
| 0.4 | 0.701 (103/147) | 62.6 | 0.258 | 0.258 (103/399) |
| 0.5 | 0.694 (102/147) | 54.9 | 0.242 | 0.281 (102/363) |
| 0.6 | 0.694 (102/147) | 45.8 | 0.192 | 0.319 (102/320) |
| 0.7 | 0.714 (105/147) | 34.6 | 0.175 | 0.382 (105/275) |
| 0.8 | 0.714 (105/147) | 26.1 | 0.117 | 0.457 (105/230) |
| 0.9 | 0.701 (103/147) | 11.8 | 0.0833 | 0.632 (103/163) |
| 0.95 | 0.592 (87/147) | 4.39 | 0.0417 | 0.791 (87/110) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.531 (26/49) | 356 | 1.75 | 0.0441 (26/590) |
| 0.05 | 0.653 (32/49) | 214 | 1.02 | 0.0858 (32/373) |
| 0.1 | 0.653 (32/49) | 154 | 0.625 | 0.116 (32/275) |
| 0.2 | 0.673 (33/49) | 121 | 0.45 | 0.149 (33/221) |
| 0.3 | 0.735 (36/49) | 80.7 | 0.375 | 0.218 (36/165) |
| 0.4 | 0.755 (37/49) | 48.6 | 0.225 | 0.325 (37/114) |
| 0.5 | 0.755 (37/49) | 26.4 | 0.15 | 0.457 (37/81) |
| 0.6 | 0.755 (37/49) | 12.4 | 0.1 | 0.617 (37/60) |
| 0.7 | 0.653 (32/49) | 9.88 | 0.05 | 0.653 (32/49) |
| 0.8 | 0.653 (32/49) | 6.59 | 0.025 | 0.762 (32/42) |
| 0.9 | 0.633 (31/49) | 3.29 | 0.025 | 0.861 (31/36) |
| 0.95 | 0.469 (23/49) | 0.824 | 0 | 0.958 (23/24) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.476 (70/147) | 344 | 1.63 | 0.0317 (70/2209) |
| 0.05 | 0.639 (94/147) | 121 | 0.857 | 0.097 (94/969) |
| 0.1 | 0.728 (107/147) | 81.3 | 0.637 | 0.151 (107/708) |
| 0.2 | 0.755 (111/147) | 61.7 | 0.509 | 0.194 (111/571) |
| 0.3 | 0.748 (110/147) | 51.4 | 0.42 | 0.223 (110/493) |
| 0.4 | 0.755 (111/147) | 43 | 0.357 | 0.257 (111/432) |
| 0.5 | 0.762 (112/147) | 36.5 | 0.315 | 0.288 (112/389) |
| 0.6 | 0.762 (112/147) | 32.2 | 0.283 | 0.317 (112/353) |
| 0.7 | 0.735 (108/147) | 24.9 | 0.232 | 0.361 (108/299) |
| 0.8 | 0.673 (99/147) | 15.7 | 0.173 | 0.43 (99/230) |
| 0.9 | 0.537 (79/147) | 8.23 | 0.0952 | 0.523 (79/151) |
| 0.95 | 0.238 (35/147) | 1.54 | 0.0536 | 0.583 (35/60) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (23/49) | 350 | 1.66 | 0.0307 (23/749) |
| 0.05 | 0.571 (28/49) | 129 | 0.946 | 0.0816 (28/343) |
| 0.1 | 0.653 (32/49) | 89.5 | 0.759 | 0.123 (32/261) |
| 0.2 | 0.755 (37/49) | 65.6 | 0.607 | 0.177 (37/209) |
| 0.3 | 0.837 (41/49) | 50.9 | 0.482 | 0.237 (41/173) |
| 0.4 | 0.796 (39/49) | 38.6 | 0.348 | 0.287 (39/136) |
| 0.5 | 0.796 (39/49) | 28.5 | 0.241 | 0.358 (39/109) |
| 0.6 | 0.755 (37/49) | 21.6 | 0.188 | 0.407 (37/91) |
| 0.7 | 0.714 (35/49) | 13.1 | 0.0893 | 0.547 (35/64) |
| 0.8 | 0.592 (29/49) | 3.86 | 0.0625 | 0.674 (29/43) |
| 0.9 | 0.449 (22/49) | 0 | 0.0446 | 0.759 (22/29) |
| 0.95 | 0.122 (6/49) | 0 | 0.0268 | 0.6 (6/10) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 21 | 3/3 | 7.9 ×2, 13.0, 26.4 ×3, 38.0, 60.8, 63.2, 66.5, 80.8 ×2, 84.3, 95.8 ×3, 118.4, 119.8, 134.1 ×2, 152.5 |
| `test230_20261124_190919_746289` | walking | academy_3 | 20 | 3/3 | 19.5, 34.9, 47.1, 61.5, 71.8, 86.2, 127.3, 148.6, 158.7, 168.8, 186.8, 212.0, 217.5, 223.5, 239.1, 251.1, 260.9, 267.2, 281.3, 291.4 |
| `test224_20261122_172340_777847` | random | sala_hugo | 19 | 3/3 | 24.8 ×2, 28.9, 56.7 ×2, 83.8, 136.6, 310.3 ×2, 352.9, 358.4, 390.5, 503.1, 597.7, 598.9, 664.3 ×2, 685.0, 734.9 |
| `test228_20261124_185154_299126` | random | academy_3 | 19 | 3/3 | 21.2, 28.6, 35.6, 48.8, 50.7, 80.9, 128.1 ×3, 301.7, 345.4 ×3, 364.6, 429.4, 505.4 ×3, 761.8 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 16 | 3/3 | 20.7, 36.3, 39.7, 50.0 ×2, 59.8, 82.9 ×2, 128.9, 158.5, 166.9, 175.3, 231.4, 234.8, 246.5, 283.7 |
| `test227_20261124_183834_557085` | random | academy_3 | 13 | 2/3 | 102.5, 134.9, 145.3, 265.0, 327.7, 397.3, 436.6, 448.6, 464.2, 530.2, 540.3, 554.5, 696.8 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 11 | 3/3 | 45.7, 78.1, 96.5 ×2, 135.2, 141.4 ×2, 154.4, 159.9, 165.9, 170.9 |
| `test220_20261122_152816_571072` | random | sala_hugo | 8 | 3/3 | 5.6 ×2, 172.6, 176.0, 195.7, 381.2, 384.1, 538.1 |
| `test226_20261124_183126_155659` | random | academy_3 | 7 | 3/3 | 8.7, 20.5, 147.2, 187.3, 259.9 ×2, 284.0 |
| `test119_20261121_194559_997632` | lie_down_fast | sala_hugo | 6 | 3/3 | 6.9 ×3, 18.8 ×3 |
| `test277_20261125_165552_470082` | chores | academy_3 | 5 | 2/3 | 54.3, 65.6, 69.4, 82.6, 115.3 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 4 | 3/3 | 10.7 ×2, 114.5, 217.5 |
| `test229_20261124_190609_733316` | random | academy_3 | 4 | 2/3 | 85.3, 92.2, 115.5 ×2 |
| `test275_20261125_165217_253153` | fall_recovered | academy_3 | 4 | 3/3 | 6.1, 28.8 ×3 |
| `test110_20261121_194050_742591` | lie_down_fast | sala_hugo | 3 | 3/3 | 8.7 ×2, 18.1 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 3 | 3/3 | 7.0 ×3 |
| `test139_20261122_104453_541386` | stumble_recovered | sala_hugo | 3 | 3/3 | 7.2 ×3 |
| `test175_20261122_113159_274478` | door_slam | sala_hugo | 3 | 3/3 | 7.2 ×3 |
| `test182_20261122_113712_515637` | door_pass | sala_hugo | 3 | 3/3 | 11.0 ×3 |
| `test267_20261125_164528_396178` | fall_recovered | academy_3 | 3 | 2/3 | 7.3, 26.9 ×2 |

61 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 5 | 8.1 ×4, 32.9, 37.7 ×2, 39.4, 41.3, 48.5, 81.2, 127.5, 133.7, 142.6, 152.7 |
| `test227_20261124_183834_557085` | random | academy_3 | 4 | 8.2, 92.9, 135.4, 175.7, 212.9, 224.0, 227.8, 417.4, 418.6, 516.8, 518.7, 521.6, 605.3 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 6 | 11.1, 26.2, 27.4, 78.1, 93.9, 108.5, 113.8, 121.7, 141.4, 161.6, 167.1, 170.0 |
| `test228_20261124_185154_299126` | random | academy_3 | 4 | 5.6, 50.8 ×2, 234.1, 277.3, 344.9, 364.4, 387.4, 391.0, 447.9, 497.1, 625.0 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 4 | 11.3, 19.0, 46.9, 49.5, 55.6 ×2, 83.8, 88.4, 100.4 ×2 |
| `test207_20261122_124504_680940` | random | sala_hugo | 2 | 7.3, 33.7, 104.9, 188.9, 191.3, 209.1, 217.0, 233.1, 238.9 |
| `test277_20261125_165552_470082` | chores | academy_3 | 6 | 9.9, 68.2 ×3, 69.4, 75.9, 85.5, 107.6 |
| `test224_20261122_172340_777847` | random | sala_hugo | 4 | 24.8, 32.9, 57.7, 182.7, 186.3, 352.9, 686.2 |
| `test226_20261124_183126_155659` | random | academy_3 | 2 | 6.3, 187.3, 215.3, 288.3, 299.3 |
| `test230_20261124_190919_746289` | walking | academy_3 | 4 | 55.5, 145.7, 208.1, 212.0 |
| `test231_20261124_191527_935850` | walking | academy_3 | 3 | 90.5, 153.4, 185.3, 198.3 |
| `test118_20261121_194528_345211` | lie_down_fast | sala_hugo | 2 | 18.5 ×2 |
| `test145_20261122_104914_015087` | stumble_recovered | sala_hugo | 1 | 5.1, 8.5 |
| `test189_20261122_114659_570054` | jump_stomp_clap | sala_hugo | 1 | 10.1, 17.3 |
| `test229_20261124_190609_733316` | random | academy_3 | 2 | 67.0 ×2 |
| `test112_20261121_194156_282662` | lie_down_fast | sala_hugo | 1 | 14.9 |
| `test114_20261121_194311_446702` | lie_down_fast | sala_hugo | 1 | 16.9 |
| `test115_20261121_194342_030383` | lie_down_fast | sala_hugo | 1 | 11.6 |
| `test120_20261121_194634_861110` | lie_down_fast | sala_hugo | 1 | 6.3 |
| `test126_20261122_103527_504233` | sit_abrupt | sala_hugo | 1 | 5.6 |

17 more captures are listed in the JSON report (`training.hard_negatives` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.8 (16/20) | 17.9 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 9, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 1, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.536 | n/a |
| fold 1/5 | 1 | 0.8 | 0.9 (18/20) | 25.9 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 2, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 4, 'pet': 0, 'random': 9, 'sedentary_activity': 1, 'sit_abrupt': 3, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 1} | 0.503 | n/a |
| fold 1/5 | 2 | 0.8 | 0.8 (16/20) | 9.95 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.493 | n/a |
| fold 2/5 | 0 | 0.8 | 0.75 (15/20) | 36.3 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 1, 'lying': 0, 'random': 12, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 6} | 0.516 | n/a |
| fold 2/5 | 1 | 0.8 | 0.8 (16/20) | 12.1 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 2, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 1, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 5} | 0.589 | n/a |
| fold 2/5 | 2 | 0.8 | 0.5 (10/20) | 4.04 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 2, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'lying': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 2} | 0.634 | n/a |
| fold 3/5 | 0 | 0.8 | 0.7 (14/20) | 15.9 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 0, 'door_pass': 2, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 3, 'sedentary_activity': 1, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 2} | 0.443 | n/a |
| fold 3/5 | 1 | 0.8 | 0.7 (14/20) | 19.9 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 7} | 0.605 | n/a |
| fold 3/5 | 2 | 0.8 | 0.75 (15/20) | 29.8 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 3, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 7} | 0.525 | n/a |
| fold 4/5 | 0 | 0.8 | 0.579 (11/19) | 7.91 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'lie_down_fast': 2, 'random': 4, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.442 | n/a |
| fold 4/5 | 1 | 0.8 | 0.579 (11/19) | 5.93 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'lie_down_fast': 4, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.355 | n/a |
| fold 4/5 | 2 | 0.8 | 0.474 (9/19) | 3.95 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 1, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.443 | n/a |
| fold 5/5 | 0 | 0.8 | 0.579 (11/19) | 15.9 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 2, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.457 | n/a |
| fold 5/5 | 1 | 0.8 | 0.895 (17/19) | 75.5 | {'bend_pickup': 0, 'chores': 9, 'crouch_kneel': 2, 'door_pass': 0, 'door_slam': 1, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'pet': 0, 'random': 11, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 18} | 0.52 | n/a |
| fold 5/5 | 2 | 0.8 | 0.579 (11/19) | 29.8 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 6, 'sit_abrupt': 0, 'sitting': 1, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.476 | n/a |
