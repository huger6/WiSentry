# Training run `20261129_172742_cnn_gru_capture_a1ead4`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 268 captures, 98 fall events
- Rooms: sala_hugo, academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.5 ms; train throughput: 1.9e+04 windows/s

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.602 (177/294) | 12.7 over 2.51 h (7.53 h summed over seeds) | 0.558 ± 0.0619 | 1.57 |

Seed spread: models of the same fold differ by 0.0811 in fall recall, 4.72 false alarms per hour and 0.0363 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.514 (151/294) | 353 | 1.68 | 0.0376 (151/4012) |
| 0.05 | 0.646 (190/294) | 129 | 0.761 | 0.113 (190/1682) |
| 0.1 | 0.704 (207/294) | 74.4 | 0.509 | 0.186 (207/1112) |
| 0.2 | 0.711 (209/294) | 49.7 | 0.353 | 0.253 (209/825) |
| 0.3 | 0.731 (215/294) | 38.2 | 0.283 | 0.311 (215/692) |
| 0.4 | 0.724 (213/294) | 30.9 | 0.232 | 0.354 (213/602) |
| 0.5 | 0.718 (211/294) | 25.6 | 0.189 | 0.397 (211/531) |
| 0.6 | 0.697 (205/294) | 21.4 | 0.156 | 0.438 (205/468) |
| 0.7 | 0.667 (196/294) | 17.1 | 0.118 | 0.483 (196/406) |
| 0.8 | 0.602 (177/294) | 12.7 | 0.0877 | 0.527 (177/336) |
| 0.9 | 0.493 (145/294) | 6.37 | 0.0482 | 0.639 (145/227) |
| 0.95 | 0.344 (101/294) | 1.86 | 0.0307 | 0.754 (101/134) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.615 (single models: 0.558).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.51 (50/98) | 354 | 1.68 | 0.0373 (50/1341) |
| 0.05 | 0.612 (60/98) | 133 | 0.836 | 0.103 (60/584) |
| 0.1 | 0.684 (67/98) | 87.2 | 0.559 | 0.16 (67/419) |
| 0.2 | 0.735 (72/98) | 55.8 | 0.395 | 0.237 (72/304) |
| 0.3 | 0.776 (76/98) | 39 | 0.289 | 0.317 (76/240) |
| 0.4 | 0.786 (77/98) | 27.1 | 0.204 | 0.403 (77/191) |
| 0.5 | 0.786 (77/98) | 18.7 | 0.151 | 0.494 (77/156) |
| 0.6 | 0.673 (66/98) | 13.5 | 0.0987 | 0.532 (66/124) |
| 0.7 | 0.602 (59/98) | 8.37 | 0.0592 | 0.641 (59/92) |
| 0.8 | 0.551 (54/98) | 5.18 | 0.0395 | 0.72 (54/75) |
| 0.9 | 0.388 (38/98) | 1.2 | 0.0197 | 0.844 (38/45) |
| 0.95 | 0.276 (27/98) | 0.398 | 0.0132 | 0.9 (27/30) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.544 (80/147) | 348 | 1.73 | 0.046 (80/1740) |
| 0.05 | 0.646 (95/147) | 140 | 0.55 | 0.127 (95/746) |
| 0.1 | 0.66 (97/147) | 73.6 | 0.308 | 0.214 (97/453) |
| 0.2 | 0.68 (100/147) | 45.8 | 0.158 | 0.31 (100/323) |
| 0.3 | 0.721 (106/147) | 33.5 | 0.117 | 0.391 (106/271) |
| 0.4 | 0.701 (103/147) | 23.6 | 0.0833 | 0.458 (103/225) |
| 0.5 | 0.694 (102/147) | 18.9 | 0.075 | 0.505 (102/202) |
| 0.6 | 0.714 (105/147) | 14.3 | 0.075 | 0.574 (105/183) |
| 0.7 | 0.694 (102/147) | 12.4 | 0.05 | 0.6 (102/170) |
| 0.8 | 0.68 (100/147) | 9.33 | 0.05 | 0.654 (100/153) |
| 0.9 | 0.66 (97/147) | 6.04 | 0.0417 | 0.729 (97/133) |
| 0.95 | 0.585 (86/147) | 2.2 | 0.0417 | 0.851 (86/101) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.551 (27/49) | 350 | 1.73 | 0.0464 (27/582) |
| 0.05 | 0.612 (30/49) | 139 | 0.6 | 0.118 (30/254) |
| 0.1 | 0.653 (32/49) | 88.1 | 0.325 | 0.183 (32/175) |
| 0.2 | 0.694 (34/49) | 50.2 | 0.2 | 0.286 (34/119) |
| 0.3 | 0.755 (37/49) | 32.9 | 0.125 | 0.402 (37/92) |
| 0.4 | 0.755 (37/49) | 17.3 | 0.075 | 0.536 (37/69) |
| 0.5 | 0.755 (37/49) | 12.4 | 0.05 | 0.617 (37/60) |
| 0.6 | 0.694 (34/49) | 9.06 | 0.025 | 0.654 (34/52) |
| 0.7 | 0.633 (31/49) | 6.59 | 0.025 | 0.756 (31/41) |
| 0.8 | 0.633 (31/49) | 6.59 | 0.025 | 0.756 (31/41) |
| 0.9 | 0.592 (29/49) | 2.47 | 0.025 | 0.879 (29/33) |
| 0.95 | 0.531 (26/49) | 0.824 | 0.025 | 0.929 (26/28) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.483 (71/147) | 357 | 1.66 | 0.0312 (71/2272) |
| 0.05 | 0.646 (95/147) | 118 | 0.836 | 0.101 (95/936) |
| 0.1 | 0.748 (110/147) | 75.1 | 0.58 | 0.167 (110/659) |
| 0.2 | 0.741 (109/147) | 53.2 | 0.423 | 0.217 (109/502) |
| 0.3 | 0.741 (109/147) | 42.7 | 0.342 | 0.259 (109/421) |
| 0.4 | 0.748 (110/147) | 37.8 | 0.286 | 0.292 (110/377) |
| 0.5 | 0.741 (109/147) | 31.9 | 0.229 | 0.331 (109/329) |
| 0.6 | 0.68 (100/147) | 28 | 0.185 | 0.351 (100/285) |
| 0.7 | 0.639 (94/147) | 21.6 | 0.143 | 0.398 (94/236) |
| 0.8 | 0.524 (77/147) | 15.9 | 0.101 | 0.421 (77/183) |
| 0.9 | 0.327 (48/147) | 6.69 | 0.0506 | 0.511 (48/94) |
| 0.95 | 0.102 (15/147) | 1.54 | 0.0268 | 0.455 (15/33) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (23/49) | 358 | 1.66 | 0.0303 (23/759) |
| 0.05 | 0.612 (30/49) | 127 | 0.92 | 0.0909 (30/330) |
| 0.1 | 0.714 (35/49) | 86.4 | 0.643 | 0.143 (35/244) |
| 0.2 | 0.776 (38/49) | 61 | 0.464 | 0.205 (38/185) |
| 0.3 | 0.796 (39/49) | 44.8 | 0.348 | 0.264 (39/148) |
| 0.4 | 0.816 (40/49) | 36.3 | 0.25 | 0.328 (40/122) |
| 0.5 | 0.816 (40/49) | 24.7 | 0.188 | 0.417 (40/96) |
| 0.6 | 0.653 (32/49) | 17.7 | 0.125 | 0.444 (32/72) |
| 0.7 | 0.571 (28/49) | 10 | 0.0714 | 0.549 (28/51) |
| 0.8 | 0.469 (23/49) | 3.86 | 0.0446 | 0.676 (23/34) |
| 0.9 | 0.184 (9/49) | 0 | 0.0179 | 0.75 (9/12) |
| 0.95 | 0.0204 (1/49) | 0 | 0.00893 | 0.5 (1/2) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test278_20261125_165916_864906` | chores | academy_3 | 20 | 3/3 | 7.8 ×3, 20.5, 26.2 ×2, 32.9, 37.7, 41.8, 62.7, 80.8 ×3, 95.5 ×3, 127.5, 134.0, 150.8, 152.7 |
| `test224_20261122_172340_777847` | random | sala_hugo | 15 | 3/3 | 24.5 ×2, 30.8, 56.7 ×2, 83.1, 310.1, 352.4 ×3, 503.1, 664.3 ×2, 689.3 ×2 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 12 | 3/3 | 26.9, 78.4 ×2, 92.0 ×2, 96.5, 121.0, 142.7 ×2, 152.2, 161.1, 171.2 |
| `test220_20261122_152816_571072` | random | sala_hugo | 12 | 3/3 | 5.3, 6.8, 42.1, 51.4, 172.6, 175.6 ×2, 383.8, 537.9, 675.4 ×2, 757.5 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 11 | 2/3 | 20.9, 36.8 ×2, 50.0, 60.1, 82.5 ×2, 161.1, 166.6, 174.3, 236.2 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 5 | 3/3 | 11.3, 47.1, 85.9 ×2, 100.4 |
| `test228_20261124_185154_299126` | random | academy_3 | 5 | 3/3 | 58.4, 345.2, 505.6 ×3 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 4 | 2/3 | 10.9 ×2, 217.5, 286.6 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 3 | 3/3 | 7.2 ×3 |
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 3 | 3/3 | 6.8 ×2, 15.4 |
| `test175_20261122_113159_274478` | door_slam | sala_hugo | 3 | 3/3 | 7.3 ×3 |
| `test207_20261122_124504_680940` | random | sala_hugo | 3 | 2/3 | 40.4, 219.9, 230.9 |
| `test227_20261124_183834_557085` | random | academy_3 | 3 | 3/3 | 32.5, 41.3, 93.9 |
| `test230_20261124_190919_746289` | walking | academy_3 | 3 | 2/3 | 55.7 ×2, 223.7 |
| `test277_20261125_165552_470082` | chores | academy_3 | 3 | 3/3 | 69.8 ×3 |
| `test331_20261125_182728_593152` | crouch_kneel | academy_3 | 3 | 3/3 | 9.2 ×3 |
| `test95_20261121_191248_085160` | fall_recovered | sala_hugo | 3 | 3/3 | 25.0 ×2, 29.8 |
| `test121_20261121_194721_030172` | lie_down_fast | sala_hugo | 2 | 2/3 | 7.0 ×2 |
| `test123_20261121_194954_372417` | sit_abrupt | sala_hugo | 2 | 2/3 | 9.7 ×2 |
| `test129_20261122_103708_215117` | sit_abrupt | sala_hugo | 2 | 2/3 | 7.0 ×2 |

32 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Hardest training negatives

Every 2 epochs, each model scored the non-fall windows of its training captures without a fall, and the hardest 2% (p(fall) at least 0.5) were drawn 5.0× more often until the next pass. This table lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | Models that mined it | When (s) |
|---|---|---|---|---|
| `test217_20261122_151426_514936` | walking | sala_hugo | 3 | 26.0, 78.1, 179.8 ×2 |
| `test224_20261122_172340_777847` | random | sala_hugo | 3 | 24.8, 56.7, 388.4 |
| `test152_20261122_105721_496673` | crouch_kneel | sala_hugo | 2 | 5.5 ×2 |
| `test220_20261122_152816_571072` | random | sala_hugo | 2 | 5.3, 172.6 |
| `test227_20261124_183834_557085` | random | academy_3 | 1 | 417.4, 551.6 |
| `test277_20261125_165552_470082` | chores | academy_3 | 1 | 68.2, 77.1 |
| `test278_20261125_165916_864906` | chores | academy_3 | 2 | 7.7, 48.5 |
| `test118_20261121_194528_345211` | lie_down_fast | sala_hugo | 1 | 18.5 |
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 1 | 15.4 |
| `test125_20261121_195147_494134` | sit_abrupt | sala_hugo | 1 | 8.5 |
| `test139_20261122_104453_541386` | stumble_recovered | sala_hugo | 1 | 8.0 |
| `test192_20261122_114846_723245` | jump_stomp_clap | sala_hugo | 1 | 20.0 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 1 | 56.7 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 1 | 40.4 |
| `test226_20261124_183126_155659` | random | academy_3 | 1 | 8.5 |
| `test228_20261124_185154_299126` | random | academy_3 | 1 | 50.7 |
| `test230_20261124_190919_746289` | walking | academy_3 | 1 | 55.5 |

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.7 (14/20) | 5.97 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.642 | n/a |
| fold 1/5 | 1 | 0.8 | 0.55 (11/20) | 1.99 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.593 | n/a |
| fold 1/5 | 2 | 0.8 | 0.55 (11/20) | 1.99 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.605 | n/a |
| fold 2/5 | 0 | 0.8 | 0.55 (11/20) | 16.2 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 5, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 7} | 0.494 | n/a |
| fold 2/5 | 1 | 0.8 | 0.75 (15/20) | 8.08 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 3} | 0.656 | n/a |
| fold 2/5 | 2 | 0.8 | 0.55 (11/20) | 16.2 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 7} | 0.554 | n/a |
| fold 3/5 | 0 | 0.8 | 0.45 (9/20) | 1.99 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.577 | n/a |
| fold 3/5 | 1 | 0.8 | 0.65 (13/20) | 11.9 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 3} | 0.618 | n/a |
| fold 3/5 | 2 | 0.8 | 0.7 (14/20) | 21.9 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 8} | 0.593 | n/a |
| fold 4/5 | 0 | 0.8 | 0.526 (10/19) | 9.89 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'lie_down_fast': 1, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.504 | n/a |
| fold 4/5 | 1 | 0.8 | 0.579 (11/19) | 5.93 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 2, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.54 | n/a |
| fold 4/5 | 2 | 0.8 | 0.632 (12/19) | 13.8 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 2, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 2, 'random': 7, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.42 | n/a |
| fold 5/5 | 0 | 0.8 | 0.526 (10/19) | 17.9 | {'bend_pickup': 0, 'chores': 5, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 4, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 0} | 0.514 | n/a |
| fold 5/5 | 1 | 0.8 | 0.579 (11/19) | 33.8 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 7, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 2} | 0.497 | n/a |
| fold 5/5 | 2 | 0.8 | 0.737 (14/19) | 23.8 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 4, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 1} | 0.559 | n/a |
