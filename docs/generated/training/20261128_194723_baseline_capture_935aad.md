# Training run `20261128_194723_baseline_capture_935aad`

- Model: `baseline`; split: `capture`; seeds: [0]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 175 captures, 60 fall events
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.55 (33/60) | 27 over 1.3 h | 0.222 ± 0.102 | 2.51 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.333 (20/60) | 162 | 0.929 | 0.0491 (20/407) |
| 0.05 | 0.4 (24/60) | 122 | 0.75 | 0.0743 (24/323) |
| 0.1 | 0.367 (22/60) | 100 | 0.598 | 0.0812 (22/271) |
| 0.2 | 0.367 (22/60) | 76.4 | 0.518 | 0.0987 (22/223) |
| 0.3 | 0.367 (22/60) | 64.8 | 0.473 | 0.111 (22/198) |
| 0.4 | 0.4 (24/60) | 52.5 | 0.393 | 0.14 (24/171) |
| 0.5 | 0.467 (28/60) | 43.2 | 0.33 | 0.189 (28/148) |
| 0.6 | 0.533 (32/60) | 34 | 0.259 | 0.256 (32/125) |
| 0.7 | 0.55 (33/60) | 27 | 0.188 | 0.32 (33/103) |
| 0.8 | 0.45 (27/60) | 18.5 | 0.152 | 0.346 (27/78) |
| 0.9 | 0.283 (17/60) | 8.49 | 0.0536 | 0.436 (17/39) |
| 0.95 | 0.167 (10/60) | 2.31 | 0.0268 | 0.556 (10/18) |

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.667 (8/12) | 56.5 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'drop_object': 0, 'empty_room': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 2, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'pet': 0, 'sit_abrupt': 0, 'sitting': 0, 'stand_up_fast': 0, 'stumble_recovered': 0, 'walking': 15} | 0.112 | n/a |
| fold 2/5 | 0 | 0.7 | 0.417 (5/12) | 27.3 | {'bend_pickup': 0, 'crouch_kneel': 0, 'door_pass': 1, 'door_slam': 0, 'empty_room': 0, 'fall_backward': 0, 'fall_forward': 2, 'fall_from_chair': 0, 'fall_recovered': 1, 'fall_side_left': 1, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 1, 'lying': 0, 'random': 0, 'sit_abrupt': 0, 'stand_up_fast': 0, 'standing': 0, 'stumble_recovered': 0, 'vigorous': 0, 'walking': 7} | 0.233 | n/a |
| fold 3/5 | 0 | 0.7 | 0.417 (5/12) | 12.1 | {'bend_pickup': 0, 'chores': 2, 'crouch_kneel': 2, 'door_slam': 0, 'drop_object': 0, 'empty_adjacent_activity': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_from_chair': 0, 'fall_recovered': 1, 'fall_side_left': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 2, 'pet': 0, 'sitting': 0, 'stand_up_fast': 0, 'standing': 1, 'stumble_recovered': 0} | 0.347 | n/a |
| fold 4/5 | 0 | 0.7 | 0.583 (7/12) | 34.9 | {'bend_pickup': 1, 'crouch_kneel': 0, 'door_slam': 0, 'fall_backward': 0, 'fall_forward': 1, 'fall_from_chair': 0, 'fall_recovered': 1, 'fall_side_right': 0, 'jump_stomp_clap': 0, 'lie_down_fast': 0, 'random': 9, 'sit_abrupt': 3, 'stand_up_fast': 0, 'stumble_recovered': 2, 'vigorous': 0} | 0.1 | n/a |
| fold 5/5 | 0 | 0.7 | 0.667 (8/12) | 3.74 | {'bend_pickup': 0, 'door_pass': 3, 'drop_object': 0, 'fall_backward': 1, 'fall_forward': 0, 'fall_from_chair': 1, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 1, 'jump_stomp_clap': 1, 'lie_down_fast': 0, 'lying': 0, 'random': 1, 'sedentary_activity': 0, 'sit_abrupt': 1, 'sitting': 0, 'stand_up_fast': 1, 'stumble_recovered': 0} | 0.319 | n/a |
