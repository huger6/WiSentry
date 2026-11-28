# academy_3: captures to re-record (session of 2026-11-25)

On 2026-11-25 the receiver ran firmware `9cb2007` from the `model-firmware` branch. 40 of the 98 academy_3 captures of that day (generations 238–336) have CSI gaps of 50–148 ms. The pings left on time but their replies arrived late, so the cause looks like the radio link, not the on-device model.

The training configuration is unchanged: segments are still split at every gap above 50 ms (`segment_gap_factor` 5).

## Criterion

- **Event capture:** acceptable when the event is whole. All 10–11 four-second windows in which it appears, as in a clean capture, must fit in one segment with no gap above 50 ms. Gaps far from the event only remove background time.
- **State capture:** acceptable when it keeps at least 90 % of its duration. A clean capture keeps 97–99 %.

Result: **75 acceptable, 23 not acceptable.**

`fall_forward` test264 had a clean signal but no F9 marker. A marker was added by hand on 2026-11-25 at the motion-energy peak, 7.16 s after the start. The capture now gives 11 of 11 positive windows.

## What to re-record

| Label | Acceptable / target | Re-record | Replaces | Notes from the original captures |
|---|---|---|---|---|
| `fall_side_left` | 2 / 8 | **6** | 244, 245, 246, 247, 249, 251 | 244–247 were Rodrigo, 249 and 251 Hugo |
| `sit_abrupt` | 7 / 12 | **5** | 303, 309, 310, 311, 313 | Hugo |
| `stumble_recovered` | 8 / 12 | **4** | 315, 316, 318, 320 | Hugo |
| `fall_from_chair` | 6 / 8 | **2** | 242, 243 | Rodrigo, falling to the right side |
| `lie_down_fast` | 11 / 12 | **1** | 299 | Mateus |
| `lying` | 1 of 2 captures | **1 × 2 min** | 282 | Mateus lying on the table |
| `standing` | 1 of 2 captures | **1 × 2 min** | 289 | Hugo standing at the back of the room |

**Total: 18 event captures of 20 s and 2 state captures of 2 min, about 30–40 min with resets.**

On 2026-11-28, `fall_from_chair` 14, 15, 17 and 21 and `fall_forward` 238 were also deleted, because no model could learn their fall. Their replacements are listed in `rerecord_falls_2026-11-28.md`.

The 20 captures in the "Replaces" column were deleted on 2026-11-26, before re-recording, together with their `.events.csv` and `logs/<stem>/` folders. They remain in git history. `fall_forward` 238, 240 and 241 were kept: they are not acceptable, but nothing will replace them.

The cause was confirmed on 2026-11-26. A speedtest on another network on channel 36, next to the boards, reproduced the gaps. Most of the lost samples came from the receiver's ping loop, which waits up to 30 ms for each reply before it sends the next ping.

- The `fall_from_chair` count includes 6 captures from 2026-11-18. The target is 2 per direction, and both missing ones are falls to the right.
- These labels need nothing: `fall_forward` (13 / 12), `fall_backward` (12 / 12), `fall_side_right` (8 / 8), `fall_recovered` (12 / 12) and `crouch_kneel` (10 / 10). Their counts include the 2026-11-18 captures, counted as the trainer counts them, even though those use the old 8–10 s layout.
- `fall_forward` 238, 240 and 241 are not acceptable, but the target is met without them.

## Recording checklist

1. Use the same room setup as on 2026-11-25: receiver at `mesa frente direita`, emitter at `mesa tras lado esquerdo`.
2. Fill in `person_position`, which was empty on 2026-11-25, and write who performs each capture in `notes`.
3. After each capture, check for gaps:

   ```powershell
   python -m ml_pipeline.preprocessing.sampling <capture.csv> --gap-factor 5
   ```

   `Long gaps: 0%` means the capture is clean. Any other value: repeat the capture straight away, while still in the room. For reference, test248 had 3 gaps and shows 0.15 %.
4. Check which firmware recorded the capture: `firmware_id` in its `.meta.json`.
5. Keep laptops near the boards off 5 GHz Wi-Fi during captures, including the collector PC, which only needs USB.

## Per-capture verdicts

### Not acceptable (23)

The captures marked "Yes" were deleted on 2026-11-26.

| Capture | Label | Reason | Re-record |
|---|---|---|---|
| 238 | `fall_forward` | 0 of 11 windows: gaps 0.9 s before and 1.8 s after the event | No, target met. Deleted on 2026-11-28 |
| 240 | `fall_forward` | Excluded: the marker falls in a gap | No, target met |
| 241 | `fall_forward` | Excluded: the marker falls in a gap | No, target met |
| 242 | `fall_from_chair` | 0 of 11 windows: gaps 1.8 s before and 1.3 s after | Yes |
| 243 | `fall_from_chair` | 0 of 11 windows: gap 1.0 s after | Yes |
| 244 | `fall_side_left` | Excluded: 21 gaps, no segment of 3 s | Yes |
| 245 | `fall_side_left` | Excluded: 19 gaps, no segment of 3 s | Yes |
| 246 | `fall_side_left` | 1 of 11 windows | Yes |
| 247 | `fall_side_left` | Excluded: the marker falls in a gap | Yes |
| 249 | `fall_side_left` | 3 of 11 windows | Yes |
| 251 | `fall_side_left` | 1 of 11 windows: gap 1.0 s after | Yes |
| 299 | `lie_down_fast` | 5 of 11 windows: gap 1.8 s before | Yes |
| 303 | `sit_abrupt` | 0 of 11 windows: gap 0.3 s after | Yes |
| 309 | `sit_abrupt` | 4 of 11 windows | Yes |
| 310 | `sit_abrupt` | 0 of 11 windows: gap 0.3 s after | Yes |
| 311 | `sit_abrupt` | 2 of 11 windows | Yes |
| 313 | `sit_abrupt` | 3 of 11 windows | Yes |
| 315 | `stumble_recovered` | Excluded: the marker falls in a gap | Yes |
| 316 | `stumble_recovered` | Excluded: the marker falls in a gap | Yes |
| 318 | `stumble_recovered` | 0 of 11 windows: gap 0.6 s after | Yes |
| 320 | `stumble_recovered` | Excluded: the marker falls in a gap | Yes |
| 282 | `lying` | Keeps 79 %: loses 25 s to 29 gaps of up to 133 ms | Yes |
| 289 | `standing` | Keeps 88 %: loses 13 s | Yes |

### Acceptable (75)

Captures marked * have gaps, but none near the event.

| Label | Captures |
|---|---|
| `fall_forward` | 239, 261, 262, 263, 264 (marker added) |
| `fall_side_left` | 248*, 250 |
| `fall_backward` | 252, 253, 254, 255, 256 |
| `fall_side_right` | 257, 258, 259, 260 |
| `fall_recovered` | 265–276 |
| `lie_down_fast` | 291, 292*, 293, 294*, 295*, 296, 297, 298, 300, 301, 302 |
| `sit_abrupt` | 304*, 305*, 306, 307*, 308*, 312*, 314 |
| `stumble_recovered` | 317*, 319*, 321, 322, 323, 324, 325, 326 |
| `crouch_kneel` | 327–336 |
| `chores` | 277, 278 |
| `lying` | 279 (keeps 94 %) |
| `vigorous` | 280, 284 |
| `sedentary_activity` | 281, 285 (keeps 92 %) |
| `sitting` | 286 (keeps 94 %), 288 (keeps 90 %, borderline) |
| `standing` | 287 (keeps 96 %) |
| `empty_adjacent_activity` | 290 (keeps 97 %) |
