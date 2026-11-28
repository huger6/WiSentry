# Falls to re-record (captures removed on 2026-11-28)

On 2026-11-28, 16 fall captures were deleted because no model could learn their fall. The files are still in git history, for example at commit `8bde377`.

- **13 captures: the fall barely shows in the CSI.** Each fall's peak motion energy (centered, 0.5 s window) was compared with its capture's median. In academy_3 the median fall reaches 28 times the capture median; these falls reach 1.2–4.2 times, about as much as walking.
- **3 captures cannot be labeled.** Either the fall falls in the first half-second of the processed signal, so no 4 s window can contain it as a positive, or the capture is shorter than one window.

Each `.csv`, `.events.csv` and `logs/<stem>/` folder was deleted, together with its processed CSV and figures.

## Removed captures

| Capture | Room | Label | Direction (from `notes`) | Reason | Fall peak |
|---|---|---|---|---|---|
| 14 | academy_3 | `fall_from_chair` | backward | The fall lies at the very start, so no window can be labeled | 5.3× |
| 15 | academy_3 | `fall_from_chair` | backward | Barely visible; a burst before it is stronger | 3.5× |
| 17 | academy_3 | `fall_from_chair` | forward | The fall lies at the very start, so no window can be labeled | 6.5× |
| 21 | academy_3 | `fall_from_chair` | left | Barely visible | 4.2× |
| 238 | academy_3 | `fall_forward` | — | 3.6 s capture, shorter than one window (also listed in `rerecord_academy_3_2026-11-25.md`) | — |
| 67 | sala_hugo | `fall_backward` | backward | Not visible | 2.8× |
| 68 | sala_hugo | `fall_backward` | backward | Not visible | 2.8× |
| 92 | sala_hugo | `fall_recovered` | backward | Not visible; the recovery at the end is visible | 2.6× |
| 101 | sala_hugo | `fall_from_chair` | backward | Barely visible | 3.4× |
| 102 | sala_hugo | `fall_from_chair` | backward | Not visible | 1.2× |
| 103 | sala_hugo | `fall_from_chair` | forward | Not visible | 1.7× |
| 104 | sala_hugo | `fall_from_chair` | forward | Not visible | 1.8× |
| 105 | sala_hugo | `fall_from_chair` | side left | Not visible | 1.6× |
| 106 | sala_hugo | `fall_from_chair` | side left | Not visible | 1.9× |
| 107 | sala_hugo | `fall_from_chair` | side right | Not visible | 2.0× |
| 108 | sala_hugo | `fall_from_chair` | side right | Not visible | 2.8× |

All of them were performed by Hugo, except 238 (Rodrigo).

## What to re-record

| Room | Label | Re-record | Directions |
|---|---|---|---|
| sala_hugo | `fall_from_chair` | **8** | 2 backward, 2 forward, 2 side left, 2 side right |
| sala_hugo | `fall_backward` | **2** | backward |
| sala_hugo | `fall_recovered` | **1** | backward |
| academy_3 | `fall_from_chair` | **4** | 2 backward, 1 forward, 1 left |

In academy_3, only test16 (forward) and test20 (left) remain as `fall_from_chair`. The 2 falls to the right listed in `rerecord_academy_3_2026-11-25.md` are still missing, so the room needs 6 `fall_from_chair` captures in total to reach 8. `fall_forward` 238 needs no replacement, because the academy_3 target for that label is met without it.

## Recording checklist

1. **Place the fall in the boards' path.** The academy_3 falls are clear: the fall happens in open space, across the line between the two boards and close to it. The sala_hugo falls happened between two sofas, about 1 m to the side of that line, and in a diagonal direction. Fall across the line, away from furniture that blocks the body near the floor. If the boards move, update `esp32_position` and `router_position` in the session file.
2. **Leave at least 3 s standing still before the fall**, so the fall does not land in the trimmed first second (as happened in 14 and 17). Use the 20 s layout: about 5 s standing, the fall marked with F9, then at least 10 s afterwards.
3. **Check the signal after the first 2–3 captures**, before recording the whole batch. Run `python -m ml_pipeline.visualization.generate <capture.csv>` and open the `motion_energy` plot. The fall should stand clearly above the rest of the capture. In academy_3 it usually reaches 15–50 times the quiet level; the sala_hugo falls currently reach about 4 times.
4. Check every capture for gaps (`python -m ml_pipeline.preprocessing.sampling <capture.csv> --gap-factor 5` should report `Long gaps: 0%`), and record with `firmware/collector`.
5. Write who performs each capture, and the direction of the fall, in `notes`.
