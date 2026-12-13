# Training run `20261213_020604_baseline_capture_833fde`

- Model: `baseline`; split: `capture`; seeds: [0]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 161 captures, 54 fall events
- Rooms: room_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.704 (38/54) | 13 over 1.38 h | 0.58 ± 0.204 | 1.28 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.741 (40/54) | 34.8 | 0.5 | 0.258 (40/155) |
| 0.05 | 0.796 (43/54) | 29 | 0.351 | 0.333 (43/129) |
| 0.1 | 0.759 (41/54) | 25.4 | 0.33 | 0.345 (41/119) |
| 0.2 | 0.778 (42/54) | 21.7 | 0.255 | 0.396 (42/106) |
| 0.3 | 0.759 (41/54) | 21.7 | 0.202 | 0.41 (41/100) |
| 0.4 | 0.741 (40/54) | 18.8 | 0.17 | 0.444 (40/90) |
| 0.5 | 0.741 (40/54) | 14.5 | 0.149 | 0.5 (40/80) |
| 0.6 | 0.722 (39/54) | 13 | 0.128 | 0.527 (39/74) |
| 0.7 | 0.704 (38/54) | 13 | 0.117 | 0.528 (38/72) |
| 0.8 | 0.704 (38/54) | 11.6 | 0.0957 | 0.576 (38/66) |
| 0.9 | 0.667 (36/54) | 10.9 | 0.0638 | 0.6 (36/60) |
| 0.95 | 0.611 (33/54) | 8.7 | 0.0532 | 0.647 (33/51) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test580_20261201_191841_067420` | walking | room_rodrigo | 9 | 1/1 | 19.7, 35.8, 78.5, 152.0, 176.9, 193.5, 219.2, 232.9, 287.3 |
| `test584_20261201_194810_618802` | chores | room_rodrigo | 8 | 1/1 | 21.2, 55.7, 103.0, 143.1, 194.2, 215.8, 231.9, 258.5 |
| `test527_20261201_174147_997019` | fall_backward | room_rodrigo | 1 | 1/1 | 5.6 |
| `test542_20261201_175842_613242` | fall_forward | room_rodrigo | 1 | 1/1 | 5.3 |
| `test558_20261201_181605_473049` | fall_side_right | room_rodrigo | 1 | 1/1 | 6.1 |
| `test568_20261201_185534_365894` | fall_recovered | room_rodrigo | 1 | 1/1 | 21.2 |
| `test571_20261201_185737_783532` | fall_recovered | room_rodrigo | 1 | 1/1 | 27.7 |
| `test590_20261201_201244_474437` | lie_down_fast | room_rodrigo | 1 | 1/1 | 5.3 |
| `test592_20261201_201357_775742` | lie_down_fast | room_rodrigo | 1 | 1/1 | 5.8 |
| `test609_20261201_202726_162980` | sit_abrupt | room_rodrigo | 1 | 1/1 | 9.7 |
| `test611_20261201_203148_674283` | stumble_recovered | room_rodrigo | 1 | 1/1 | 13.5 |
| `test616_20261201_203420_851999` | stumble_recovered | room_rodrigo | 1 | 1/1 | 9.9 |
| `test618_20261201_203748_794693` | stumble_recovered | room_rodrigo | 1 | 1/1 | 5.3 |
| `test636_20261201_211507_412255` | bend_pickup | room_rodrigo | 1 | 1/1 | 9.9 |
| `test643_20261201_212208_322155` | jump_stomp_clap | room_rodrigo | 1 | 1/1 | 12.8 |
| `test647_20261201_212355_458311` | jump_stomp_clap | room_rodrigo | 1 | 1/1 | 6.8 |
| `test671_20261201_213956_547239` | door_pass | room_rodrigo | 1 | 1/1 | 14.2 |
| `test676_20261201_214248_851434` | door_slam | room_rodrigo | 1 | 1/1 | 10.4 |
| `test964_20261210_205358_026159` | random | room_rodrigo | 1 | 1/1 | 66.3 |

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.909 (10/11) | 0 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 1, 'drop_object': 0, 'empty_adjacent_activity': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'pet': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1} | 0.875 | n/a |
| fold 2/5 | 0 | 0.7 | 0.727 (8/11) | 34.4 | {'bend_pickup': 0, 'chores': 8, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'walking': 0} | 0.353 | n/a |
| fold 3/5 | 0 | 0.7 | 0.5 (5/10) | 1.88 | {'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'random': 1} | 0.646 | n/a |
| fold 4/5 | 0 | 0.7 | 0.545 (6/11) | 41.7 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'walking': 9} | 0.347 | n/a |
| fold 5/5 | 0 | 0.7 | 0.818 (9/11) | 0 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'lying': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0} | 0.679 | n/a |
