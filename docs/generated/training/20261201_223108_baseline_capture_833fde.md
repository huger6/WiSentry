# Training run `20261201_223108_baseline_capture_833fde`

- Model: `baseline`; split: `capture`; seeds: [0]
- Dataset: `3e1fb7e233-655f2d` (band `movement`, normalization `none`), 52 captures, 46 fall events
- Rooms: room_rodrigo
- Window 4.0 s, hop 0.25 s; gate: False
- Threshold: fixed 0.7; final model 0.7

## Pooled results

| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |
|---|---|---|---|
| 0.5 (23/46) | 8.92 over 0.449 h | 0.297 ± 0.125 | 3.58 |

## Operating points

Test folds pooled with one fixed threshold everywhere (`train --threshold`, `export build --threshold`). Choosing a threshold from this table looks at the test folds, so treat that point as slightly optimistic. The 10 s refractory period caps false alarms at 360 / h.

*Alarms that were falls* is the share of all alarms on test captures (state, confounder and fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far fewer falls per hour of activity, so the share there is lower.

| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | Alarms that were falls |
|---|---|---|---|---|
| 0.02 | 0.891 (41/46) | 53.5 | n/a | 0.477 (41/86) |
| 0.05 | 0.804 (37/46) | 31.2 | n/a | 0.536 (37/69) |
| 0.1 | 0.783 (36/46) | 24.5 | n/a | 0.59 (36/61) |
| 0.2 | 0.674 (31/46) | 22.3 | n/a | 0.564 (31/55) |
| 0.3 | 0.652 (30/46) | 13.4 | n/a | 0.625 (30/48) |
| 0.4 | 0.63 (29/46) | 11.1 | n/a | 0.659 (29/44) |
| 0.5 | 0.587 (27/46) | 11.1 | n/a | 0.675 (27/40) |
| 0.6 | 0.565 (26/46) | 11.1 | n/a | 0.684 (26/38) |
| 0.7 | 0.5 (23/46) | 8.92 | n/a | 0.676 (23/34) |
| 0.8 | 0.391 (18/46) | 8.92 | n/a | 0.581 (18/31) |
| 0.9 | 0.326 (15/46) | 4.46 | n/a | 0.6 (15/25) |
| 0.95 | 0.239 (11/46) | 4.46 | n/a | 0.611 (11/18) |

## Captures with the most false alarms

Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds since the capture start, on the time axis of the figures in `docs/generated/figures/` and of `evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.

| Capture | Label | Room | False alarms | Models that fired | When (s) |
|---|---|---|---|---|---|
| `test582_20261201_193318_728012` | standing | room_rodrigo | 4 | 1/1 | 31.7, 72.3, 96.8, 106.9 |
| `test544_20261201_180002_272847` | fall_forward | room_rodrigo | 1 | 1/1 | 8.2 |
| `test555_20261201_181157_566391` | fall_side_left | room_rodrigo | 1 | 1/1 | 11.1 |
| `test566_20261201_185350_390693` | fall_recovered | room_rodrigo | 1 | 1/1 | 26.7 |
| `test568_20261201_185534_365894` | fall_recovered | room_rodrigo | 1 | 1/1 | 19.3 |
| `test572_20261201_185818_291554` | fall_recovered | room_rodrigo | 1 | 1/1 | 23.1 |
| `test574_20261201_185942_825139` | fall_recovered | room_rodrigo | 1 | 1/1 | 28.6 |
| `test575_20261201_190024_899364` | fall_recovered | room_rodrigo | 1 | 1/1 | 29.1 |

## Folds

| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |
|---|---|---|---|---|---|---|---|
| fold 1/5 | 0 | 0.7 | 0.4 (4/10) | 0 | {'empty_room': 0, 'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 1, 'fall_side_left': 0} | 0.368 | n/a |
| fold 2/5 | 0 | 0.7 | 0.556 (5/9) | 0 | {'fall_backward': 0, 'fall_forward': 0, 'fall_recovered': 2, 'fall_side_left': 1, 'pet': 0} | 0.286 | n/a |
| fold 3/5 | 0 | 0.7 | 0.333 (3/9) | 34.4 | {'empty_room': 0, 'fall_backward': 0, 'fall_recovered': 0, 'fall_side_left': 0, 'fall_side_right': 0, 'standing': 4} | 0.17 | n/a |
| fold 4/5 | 0 | 0.7 | 0.556 (5/9) | 0 | {'fall_backward': 0, 'fall_forward': 1, 'fall_recovered': 1, 'fall_side_left': 0, 'fall_side_right': 0, 'walking': 0} | 0.166 | n/a |
| fold 5/5 | 0 | 0.7 | 0.667 (6/9) | 0 | {'fall_backward': 0, 'fall_recovered': 1, 'fall_side_right': 0, 'walking': 0} | 0.496 | n/a |
