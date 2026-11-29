# Training run `20261129_174311_cnn_gru_capture_a1ead4`

- Model: `cnn_gru`; split: `capture`; seeds: [0, 1, 2]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 268 captures, 98 fall events
- Rooms: sala_hugo, academy_3
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.8; final model 0.8
- Parameters: 21601; MACs/window: 2733552; per-hop latency: 2.44 ms; train throughput: 1.85e+04 windows/s

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.704 (207/294) | 18.7 over 2.51 h (7.53 h summed over seeds) | 0.555 ± 0.0722 | 1.62 |

Seed spread: models of the same fold differ by 0.0996 in fall recall, 3.67 false alarms per hour and 0.0589 in window AP (standard deviation across seeds, mean over 5 folds). Smaller is a more repeatable training.

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.514 (151/294) | 352 | 1.67 | 0.0377 (151/4003) |
| 0.05 | 0.656 (193/294) | 136 | 0.811 | 0.109 (193/1774) |
| 0.1 | 0.687 (202/294) | 89.9 | 0.539 | 0.161 (202/1253) |
| 0.2 | 0.718 (211/294) | 63.7 | 0.419 | 0.217 (211/971) |
| 0.3 | 0.735 (216/294) | 51.7 | 0.34 | 0.259 (216/834) |
| 0.4 | 0.724 (213/294) | 42.5 | 0.285 | 0.293 (213/728) |
| 0.5 | 0.741 (218/294) | 35.2 | 0.252 | 0.335 (218/651) |
| 0.6 | 0.735 (216/294) | 29.5 | 0.213 | 0.372 (216/580) |
| 0.7 | 0.731 (215/294) | 24.8 | 0.178 | 0.411 (215/523) |
| 0.8 | 0.704 (207/294) | 18.7 | 0.134 | 0.47 (207/440) |
| 0.9 | 0.588 (173/294) | 9.96 | 0.0724 | 0.579 (173/299) |
| 0.95 | 0.415 (122/294) | 3.98 | 0.0285 | 0.731 (122/167) |

## Seed ensemble

Each fold's test captures scored with the mean probability of its 3 seed models, as a receiver running all of them would score them. Compare with the operating points above, which score one model at a time. Window AP (fold mean): 0.613 (single models: 0.555).

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.5 (49/98) | 355 | 1.68 | 0.0365 (49/1342) |
| 0.05 | 0.612 (60/98) | 142 | 0.855 | 0.0974 (60/616) |
| 0.1 | 0.684 (67/98) | 98.8 | 0.592 | 0.149 (67/451) |
| 0.2 | 0.745 (73/98) | 70.1 | 0.474 | 0.204 (73/357) |
| 0.3 | 0.776 (76/98) | 51.8 | 0.382 | 0.262 (76/290) |
| 0.4 | 0.755 (74/98) | 36.3 | 0.243 | 0.332 (74/223) |
| 0.5 | 0.786 (77/98) | 25.9 | 0.184 | 0.414 (77/186) |
| 0.6 | 0.755 (74/98) | 21.1 | 0.164 | 0.443 (74/167) |
| 0.7 | 0.663 (65/98) | 15.5 | 0.125 | 0.485 (65/134) |
| 0.8 | 0.622 (61/98) | 8.76 | 0.0658 | 0.616 (61/99) |
| 0.9 | 0.49 (48/98) | 3.59 | 0.0263 | 0.774 (48/62) |
| 0.95 | 0.316 (31/98) | 1.59 | 0.0197 | 0.816 (31/38) |

## Operating points by room

The pooled tables above, split by the room of each test capture, so that a model trained on several rooms can be compared with a single-room model on the same room.

### academy_3

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.544 (80/147) | 348 | 1.68 | 0.0462 (80/1733) |
| 0.05 | 0.653 (96/147) | 146 | 0.633 | 0.121 (96/791) |
| 0.1 | 0.673 (99/147) | 95.5 | 0.35 | 0.181 (99/548) |
| 0.2 | 0.714 (105/147) | 64.8 | 0.25 | 0.257 (105/409) |
| 0.3 | 0.714 (105/147) | 50.2 | 0.183 | 0.305 (105/344) |
| 0.4 | 0.707 (104/147) | 38.4 | 0.15 | 0.353 (104/295) |
| 0.5 | 0.707 (104/147) | 30.2 | 0.133 | 0.402 (104/259) |
| 0.6 | 0.714 (105/147) | 26.1 | 0.117 | 0.439 (105/239) |
| 0.7 | 0.707 (104/147) | 21.4 | 0.1 | 0.479 (104/217) |
| 0.8 | 0.707 (104/147) | 14.8 | 0.0833 | 0.559 (104/186) |
| 0.9 | 0.701 (103/147) | 7.96 | 0.05 | 0.691 (103/149) |
| 0.95 | 0.633 (93/147) | 3.29 | 0.025 | 0.845 (93/110) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.531 (26/49) | 351 | 1.73 | 0.0446 (26/583) |
| 0.05 | 0.592 (29/49) | 155 | 0.675 | 0.104 (29/280) |
| 0.1 | 0.673 (33/49) | 106 | 0.425 | 0.165 (33/200) |
| 0.2 | 0.714 (35/49) | 71.7 | 0.325 | 0.23 (35/152) |
| 0.3 | 0.755 (37/49) | 50.2 | 0.2 | 0.308 (37/120) |
| 0.4 | 0.735 (36/49) | 32.1 | 0.075 | 0.409 (36/88) |
| 0.5 | 0.776 (38/49) | 18.9 | 0.05 | 0.543 (38/70) |
| 0.6 | 0.714 (35/49) | 14.8 | 0.05 | 0.565 (35/62) |
| 0.7 | 0.653 (32/49) | 10.7 | 0.05 | 0.604 (32/53) |
| 0.8 | 0.653 (32/49) | 6.59 | 0.05 | 0.711 (32/45) |
| 0.9 | 0.633 (31/49) | 3.29 | 0.025 | 0.861 (31/36) |
| 0.95 | 0.571 (28/49) | 2.47 | 0 | 0.903 (28/31) |

### sala_hugo

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.483 (71/147) | 356 | 1.66 | 0.0313 (71/2270) |
| 0.05 | 0.66 (97/147) | 128 | 0.875 | 0.0987 (97/983) |
| 0.1 | 0.701 (103/147) | 84.6 | 0.607 | 0.146 (103/705) |
| 0.2 | 0.721 (106/147) | 62.8 | 0.479 | 0.189 (106/562) |
| 0.3 | 0.755 (111/147) | 53 | 0.396 | 0.227 (111/490) |
| 0.4 | 0.741 (109/147) | 46.3 | 0.333 | 0.252 (109/433) |
| 0.5 | 0.776 (114/147) | 39.9 | 0.295 | 0.291 (114/392) |
| 0.6 | 0.755 (111/147) | 32.7 | 0.247 | 0.326 (111/341) |
| 0.7 | 0.755 (111/147) | 28 | 0.205 | 0.363 (111/306) |
| 0.8 | 0.701 (103/147) | 22.4 | 0.152 | 0.406 (103/254) |
| 0.9 | 0.476 (70/147) | 11.8 | 0.0804 | 0.467 (70/150) |
| 0.95 | 0.197 (29/147) | 4.63 | 0.0298 | 0.509 (29/57) |

Seed ensemble:

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.469 (23/49) | 358 | 1.66 | 0.0303 (23/759) |
| 0.05 | 0.633 (31/49) | 130 | 0.92 | 0.0923 (31/336) |
| 0.1 | 0.694 (34/49) | 91.8 | 0.652 | 0.135 (34/251) |
| 0.2 | 0.776 (38/49) | 68.7 | 0.527 | 0.185 (38/205) |
| 0.3 | 0.796 (39/49) | 53.2 | 0.446 | 0.229 (39/170) |
| 0.4 | 0.776 (38/49) | 40.1 | 0.304 | 0.281 (38/135) |
| 0.5 | 0.796 (39/49) | 32.4 | 0.232 | 0.336 (39/116) |
| 0.6 | 0.796 (39/49) | 27 | 0.205 | 0.371 (39/105) |
| 0.7 | 0.673 (33/49) | 20.1 | 0.152 | 0.407 (33/81) |
| 0.8 | 0.592 (29/49) | 10.8 | 0.0714 | 0.537 (29/54) |
| 0.9 | 0.347 (17/49) | 3.86 | 0.0268 | 0.654 (17/26) |
| 0.95 | 0.0612 (3/49) | 0.772 | 0.0268 | 0.429 (3/7) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test224_20261122_172340_777847` | random | sala_hugo | 25 | 3/3 | 11.1, 24.6 ×3, 56.5 ×3, 79.9 ×2, 82.9, 309.9, 351.2, 352.4 ×2, 387.7, 503.1, 597.5 ×2, 599.6, 664.1 ×3, 684.9 ×2, 689.1 |
| `test278_20261125_165916_864906` | chores | academy_3 | 24 | 3/3 | 7.5 ×3, 26.2 ×2, 32.5, 36.5, 47.1, 62.2, 80.2 ×2, 84.3, 95.3 ×3, 118.5 ×2, 129.4, 134.0 ×2, 142.6, 150.8, 152.7 ×2 |
| `test218_20261122_151816_869563` | walking | sala_hugo | 19 | 3/3 | 32.5, 37.0, 43.7, 49.9 ×2, 60.3 ×2, 75.2, 82.4 ×2, 88.6, 129.2, 156.8, 166.9 ×2, 176.9, 223.5, 233.8, 236.2 |
| `test220_20261122_152816_571072` | random | sala_hugo | 15 | 3/3 | 5.3, 6.5, 42.1, 172.6 ×2, 175.3, 191.3, 200.2, 233.2 ×2, 309.7, 383.8 ×2, 537.2, 757.3 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 13 | 3/3 | 26.5, 78.1 ×2, 91.9 ×3, 140.9 ×2, 154.6, 161.1, 166.4, 177.2 ×2 |
| `test230_20261124_190919_746289` | walking | academy_3 | 13 | 3/3 | 5.3, 55.5 ×2, 135.7, 145.6 ×2, 149.6, 212.0, 223.6 ×2, 238.6, 243.7, 267.2 |
| `test208_20261122_125107_579025` | walking | sala_hugo | 6 | 3/3 | 11.1, 46.5 ×2, 85.9 ×2, 100.4 |
| `test223_20261122_171113_786310` | chores | sala_hugo | 5 | 2/3 | 10.5 ×2, 118.4, 286.5 ×2 |
| `test228_20261124_185154_299126` | random | academy_3 | 5 | 3/3 | 344.9, 429.4, 505.2 ×3 |
| `test122_20261121_194920_414880` | sit_abrupt | sala_hugo | 4 | 3/3 | 6.8 ×2, 15.2, 17.1 |
| `test207_20261122_124504_680940` | random | sala_hugo | 4 | 3/3 | 40.6 ×2, 219.9, 230.5 |
| `test227_20261124_183834_557085` | random | academy_3 | 4 | 2/3 | 38.5, 40.9, 256.6, 469.5 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 3 | 3/3 | 6.9 ×3 |
| `test129_20261122_103708_215117` | sit_abrupt | sala_hugo | 3 | 3/3 | 7.2 ×3 |
| `test139_20261122_104453_541386` | stumble_recovered | sala_hugo | 3 | 3/3 | 7.3 ×3 |
| `test143_20261122_104723_622966` | stumble_recovered | sala_hugo | 3 | 3/3 | 6.3 ×3 |
| `test175_20261122_113159_274478` | door_slam | sala_hugo | 3 | 3/3 | 7.2 ×3 |
| `test186_20261122_113922_573988` | door_pass | sala_hugo | 3 | 3/3 | 6.5 ×3 |
| `test260_20261125_163651_943240` | fall_side_right | academy_3 | 3 | 3/3 | 5.3 ×3 |
| `test277_20261125_165552_470082` | chores | academy_3 | 3 | 2/3 | 32.5, 69.1 ×2 |

49 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.8 | 0.6 (12/20) | 5.97 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 3, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.433 | n/a |
| fold 1/5 | 1 | 0.8 | 0.9 (18/20) | 3.98 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 2, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.666 | n/a |
| fold 1/5 | 2 | 0.8 | 0.75 (15/20) | 1.99 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.61 | n/a |
| fold 2/5 | 0 | 0.8 | 0.6 (12/20) | 16.2 | {'bend_pickup': 0, 'crouch_kneel': 2, 'door_pass': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 7} | 0.493 | n/a |
| fold 2/5 | 1 | 0.8 | 0.75 (15/20) | 8.08 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 4} | 0.649 | n/a |
| fold 2/5 | 2 | 0.8 | 0.75 (15/20) | 22.2 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 3, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 3, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 8} | 0.629 | n/a |
| fold 3/5 | 0 | 0.8 | 0.55 (11/20) | 27.8 | {'bend_pickup': 0, 'chores': 4, 'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 1, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 8} | 0.628 | n/a |
| fold 3/5 | 1 | 0.8 | 0.75 (15/20) | 13.9 | {'bend_pickup': 1, 'chores': 1, 'crouch_kneel': 2, 'door_pass': 3, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 2, 'stand_up_fast': 0, 'stumble_recovered': 2, 'vigorous': 0, 'walking': 6} | 0.555 | n/a |
| fold 3/5 | 2 | 0.8 | 0.8 (16/20) | 17.9 | {'bend_pickup': 0, 'chores': 3, 'crouch_kneel': 0, 'door_pass': 3, 'door_slam': 1, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 1, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 3, 'vigorous': 0, 'walking': 5} | 0.547 | n/a |
| fold 4/5 | 0 | 0.8 | 0.684 (13/19) | 13.8 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 2, 'random': 7, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.547 | n/a |
| fold 4/5 | 1 | 0.8 | 0.526 (10/19) | 9.89 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_from_chair': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 2, 'random': 5, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.503 | n/a |
| fold 4/5 | 2 | 0.8 | 0.632 (12/19) | 13.8 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_from_chair': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'lie_down_fast': 1, 'random': 7, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.425 | n/a |
| fold 5/5 | 0 | 0.8 | 0.895 (17/19) | 37.7 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'random': 9, 'sit_abrupt': 2, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 3} | 0.596 | n/a |
| fold 5/5 | 1 | 0.8 | 0.579 (11/19) | 41.7 | {'bend_pickup': 0, 'chores': 7, 'crouch_kneel': 1, 'door_pass': 0, 'door_slam': 1, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 8, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 6} | 0.502 | n/a |
| fold 5/5 | 2 | 0.8 | 0.789 (15/19) | 45.7 | {'bend_pickup': 0, 'chores': 10, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'random': 8, 'sit_abrupt': 1, 'sitting': 1, 'stand_up_fast': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 4} | 0.544 | n/a |
