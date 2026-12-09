# sala_hugo falls in the weak emitter position (archived 2026-12-06)

The 37 sala_hugo fall captures from the afternoon of 2026-12-05, recorded in setup `corner_hifi_low` of `dataset/rooms.json` (ESP32 `canto direito porta`, emitter `canto aparelhagem baixo`). Earlier that afternoon the emitter had been moved about 4 cm to the left of its morning position. The metadata text did not change.

| Label | Captures | Generations |
|---|---|---|
| `fall_backward` | 12 | 811, 813–822, 852 |
| `fall_side_left` | 8 | 823–830 |
| `fall_side_right` | 7 | 831, 833–838 |
| `fall_recovered` | 10 | 839–842, 844, 845, 847–850 |

## Why they were archived

In this position the falls barely stand out: about 4 times the capture median (2–8×), against about 60× for the morning `fall_forward` captures 794–806 (RSSI −48 dBm here, −53 dBm in the morning). No non-fall capture was recorded in this position, so a model could tell these falls apart by the position alone.

On 2026-12-06 every fall label except `fall_forward` was re-recorded in a strong position (falls 8–284×), together with the non-fall events and states. The 37 captures here are therefore no longer needed for training.

The marker of test839 was moved 1 s earlier on 2026-12-05; its original is in `test839_….events.csv.bak`.

## Layout

The same as `dataset/raw/<label>/`: the capture CSV, its `.events.csv` with the F9 markers, and `logs/<stem>/` with the `.log`, `.meta.json` and `.stats.csv`.

To use a capture again, move its items back to `dataset/raw/<label>/`. The training cache picks it up at the next `dataset build`.
