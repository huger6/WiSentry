# Training run `20261128_223400_baseline_capture_935aad`

- Model: `baseline`; split: `capture`; seeds: [0]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 164 captures, 49 fall events
- Rooms: sala_hugo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.551 (27/49) | 21.6 over 1.3 h | 0.235 ± 0.0561 | 2.28 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.429 (21/49) | 88.7 | 0.652 | 0.0857 (21/245) |
| 0.05 | 0.449 (22/49) | 67.9 | 0.518 | 0.109 (22/201) |
| 0.1 | 0.51 (25/49) | 56.3 | 0.473 | 0.138 (25/181) |
| 0.2 | 0.551 (27/49) | 50.2 | 0.411 | 0.165 (27/164) |
| 0.3 | 0.592 (29/49) | 47.1 | 0.339 | 0.195 (29/149) |
| 0.4 | 0.571 (28/49) | 38.6 | 0.304 | 0.212 (28/132) |
| 0.5 | 0.551 (27/49) | 34 | 0.241 | 0.233 (27/116) |
| 0.6 | 0.571 (28/49) | 26.2 | 0.223 | 0.283 (28/99) |
| 0.7 | 0.551 (27/49) | 21.6 | 0.161 | 0.321 (27/84) |
| 0.8 | 0.551 (27/49) | 14.7 | 0.0982 | 0.415 (27/65) |
| 0.9 | 0.347 (17/49) | 7.72 | 0.0536 | 0.447 (17/38) |
| 0.95 | 0.163 (8/49) | 3.09 | 0.0268 | 0.444 (8/18) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test218_20261122_151816_869563` | walking | sala_hugo | 9 | 1/1 | 8.2, 22.1, 59.3, 83.6, 129.4, 158.9, 176.2, 240.3, 272.9 |
| `test220_20261122_152816_571072` | random | sala_hugo | 8 | 1/1 | 8.9, 174.1, 229.7, 283.5, 311.1, 357.4, 367.7, 537.2 |
| `test217_20261122_151426_514936` | walking | sala_hugo | 7 | 1/1 | 14.0, 27.4, 84.1, 107.6, 129.4, 167.1, 178.4 |
| `test224_20261122_172340_777847` | random | sala_hugo | 2 | 1/1 | 155.8, 422.2 |
| `test111_20261121_194125_145389` | lie_down_fast | sala_hugo | 1 | 1/1 | 8.2 |
| `test116_20261121_194411_306419` | lie_down_fast | sala_hugo | 1 | 1/1 | 14.9 |
| `test119_20261121_194559_997632` | lie_down_fast | sala_hugo | 1 | 1/1 | 5.3 |
| `test123_20261121_194954_372417` | sit_abrupt | sala_hugo | 1 | 1/1 | 10.6 |
| `test132_20261122_103902_648382` | sit_abrupt | sala_hugo | 1 | 1/1 | 8.0 |
| `test139_20261122_104453_541386` | stumble_recovered | sala_hugo | 1 | 1/1 | 10.9 |
| `test143_20261122_104723_622966` | stumble_recovered | sala_hugo | 1 | 1/1 | 7.7 |
| `test145_20261122_104914_015087` | stumble_recovered | sala_hugo | 1 | 1/1 | 8.5 |
| `test146_20261122_105345_111747` | crouch_kneel | sala_hugo | 1 | 1/1 | 7.7 |
| `test148_20261122_105459_280244` | crouch_kneel | sala_hugo | 1 | 1/1 | 18.1 |
| `test149_20261122_105532_472493` | crouch_kneel | sala_hugo | 1 | 1/1 | 5.3 |
| `test151_20261122_105651_611559` | crouch_kneel | sala_hugo | 1 | 1/1 | 7.7 |
| `test181_20261122_113533_787060` | door_pass | sala_hugo | 1 | 1/1 | 11.1 |
| `test183_20261122_113742_517666` | door_pass | sala_hugo | 1 | 1/1 | 14.5 |
| `test185_20261122_113848_255101` | door_pass | sala_hugo | 1 | 1/1 | 11.1 |
| `test186_20261122_113922_573988` | door_pass | sala_hugo | 1 | 1/1 | 10.9 |

15 more captures with false alarms are listed in the JSON report (`false_alarms_by_capture` of each fold).

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.5 (5/10) | 38.9 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'pet': 0, 'sit_abrupt': 1, 'stand_up_fast': 0, 'stumble_recovered': 1, 'vigorous': 0, 'walking': 10} | 0.131 | n/a |
| fold 2/5 | 0 | 0.7 | 0.667 (6/9) | 30.1 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 0, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 0, 'fall_recovered': 2, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 2, 'random': 8, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0} | 0.285 | n/a |
| fold 3/5 | 0 | 0.7 | 0.6 (6/10) | 3.89 | {'bend_pickup': 0, 'chores': 1, 'crouch_kneel': 0, 'door_pass': 2, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'pet': 0, 'sit_abrupt': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0} | 0.281 | n/a |
| fold 4/5 | 0 | 0.7 | 0.4 (4/10) | 26.3 | {'bend_pickup': 0, 'crouch_kneel': 1, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_forward': 1, 'fall_recovered': 0, 'fall_side_left': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'lying': 0, 'random': 0, 'sedentary_activity': 0, 'sit_abrupt': 0, 'sitting': 0, 'stumble_recovered': 0, 'walking': 7} | 0.249 | n/a |
| fold 5/5 | 0 | 0.7 | 0.6 (6/10) | 8.02 | {'crouch_kneel': 2, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'fall_backward': 1, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_right': 1, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'random': 2, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 2} | 0.227 | n/a |
