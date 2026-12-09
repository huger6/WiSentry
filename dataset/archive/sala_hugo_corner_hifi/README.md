# sala_hugo falls in the old placement (archived 2026-12-05)

The 49 sala_hugo fall captures from 2026-11-21, recorded with the boards in setup `corner_hifi` of `dataset/rooms.json`: ESP32 `canto direita da porta`, emitter `canto aparelhagem`.

| Label | Captures | Generations |
|---|---|---|
| `fall_forward` | 12 | 49–60 |
| `fall_backward` | 10 | 61–66, 69–72 |
| `fall_side_left` | 8 | 73–80 |
| `fall_side_right` | 8 | 81–88 |
| `fall_recovered` | 11 | 89–91, 93–100 |

## Why they were archived

These falls barely stand out in the CSI. The median fall reaches 4.8 times its capture's median motion energy, about as much as walking. In 25 of the 49 captures, another movement is at least as strong as the fall.

On 2026-12-05 the falls were re-recorded with the emitter lowered (`canto aparelhagem baixo`). The first new falls reach about 60 times the capture median. The old falls were moved out of `dataset/raw/`, so training uses only the new ones, but they are kept for comparison.

The sala_hugo non-fall captures (events and states) were recorded in this same placement on 2026-11-21 and 2026-11-22, and they are still in `dataset/raw/`.

## Layout

Each label folder has the same layout as `dataset/raw/<label>/`: the capture CSV, its `.events.csv` with the F9 markers, and `logs/<stem>/` with the `.log` and `.meta.json`. The `.stats.csv` files are not tracked in git, as in `raw/`.

To use a capture again, move its three items back to `dataset/raw/<label>/`. The training cache will pick it up at the next `dataset build`.
