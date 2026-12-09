# Training run `20261203_221041_baseline_capture_833fde`

- Model: `baseline`; split: `capture`; seeds: [0]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 152 captures, 53 fall events
- Rooms: sala_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.792 (42/53) | 24.9 over 0.764 h | 0.586 ± 0.147 | 1.3 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.811 (43/53) | 64.2 | 0.511 | 0.276 (43/156) |
| 0.05 | 0.849 (45/53) | 53.7 | 0.364 | 0.338 (45/133) |
| 0.1 | 0.868 (46/53) | 40.6 | 0.273 | 0.404 (46/114) |
| 0.2 | 0.792 (42/53) | 35.4 | 0.227 | 0.424 (42/99) |
| 0.3 | 0.755 (40/53) | 34 | 0.193 | 0.435 (40/92) |
| 0.4 | 0.755 (40/53) | 30.1 | 0.159 | 0.476 (40/84) |
| 0.5 | 0.774 (41/53) | 26.2 | 0.148 | 0.512 (41/80) |
| 0.6 | 0.792 (42/53) | 24.9 | 0.148 | 0.545 (42/77) |
| 0.7 | 0.792 (42/53) | 24.9 | 0.102 | 0.575 (42/73) |
| 0.8 | 0.736 (39/53) | 22.3 | 0.102 | 0.582 (39/67) |
| 0.9 | 0.66 (35/53) | 18.3 | 0.0909 | 0.593 (35/59) |
| 0.95 | 0.547 (29/53) | 14.4 | 0.0909 | 0.58 (29/50) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test584_20261201_194810_618802` | chores | sala_rodrigo | 10 | 1/1 | 20.5, 55.5, 77.1, 100.6, 110.7, 136.4, 194.0, 215.8, 231.7, 258.3 |
| `test580_20261201_191841_067420` | walking | sala_rodrigo | 5 | 1/1 | 50.0, 107.3, 149.3, 192.8, 290.0 |
| `test581_20261201_192539_385554` | walking | sala_rodrigo | 4 | 1/1 | 55.7, 95.1, 203.8, 269.6 |
| `test533_20261201_174635_901544` | fall_backward | sala_rodrigo | 1 | 1/1 | 6.1 |
| `test568_20261201_185534_365894` | fall_recovered | sala_rodrigo | 1 | 1/1 | 21.7 |
| `test574_20261201_185942_825139` | fall_recovered | sala_rodrigo | 1 | 1/1 | 24.8 |
| `test592_20261201_201357_775742` | lie_down_fast | sala_rodrigo | 1 | 1/1 | 5.8 |
| `test601_20261201_202254_248463` | sit_abrupt | sala_rodrigo | 1 | 1/1 | 10.1 |
| `test603_20261201_202352_269223` | sit_abrupt | sala_rodrigo | 1 | 1/1 | 8.9 |
| `test609_20261201_202726_162980` | sit_abrupt | sala_rodrigo | 1 | 1/1 | 6.8 |
| `test611_20261201_203148_674283` | stumble_recovered | sala_rodrigo | 1 | 1/1 | 12.5 |
| `test616_20261201_203420_851999` | stumble_recovered | sala_rodrigo | 1 | 1/1 | 9.9 |
| `test636_20261201_211507_412255` | bend_pickup | sala_rodrigo | 1 | 1/1 | 9.4 |
| `test647_20261201_212355_458311` | jump_stomp_clap | sala_rodrigo | 1 | 1/1 | 7.0 |
| `test676_20261201_214248_851434` | door_slam | sala_rodrigo | 1 | 1/1 | 10.4 |

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.909 (10/11) | 66.9 | {'bend_pickup': 0, 'chores': 10, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 1} | 0.366 | n/a |
| fold 2/5 | 0 | 0.7 | 0.727 (8/11) | 33.5 | {'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 5} | 0.686 | n/a |
| fold 3/5 | 0 | 0.7 | 0.5 (5/10) | 24.1 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 4} | 0.466 | n/a |
| fold 4/5 | 0 | 0.7 | 0.909 (10/11) | 0 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 0} | 0.654 | n/a |
| fold 5/5 | 0 | 0.7 | 0.9 (9/10) | 0 | {'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'lie_down_fast': 0, 'pet': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 1} | 0.76 | n/a |
