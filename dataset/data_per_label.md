# Data collection targets per label

Recording targets **per room** for every label in `dataset/labels.md`. Every room aims for the same targets, so `train --split room` compares like with like. Aim for **at least 3 rooms**: leave-one-room-out works with 2, but only says something about generalization from 3 up.

- **Events** are counted in marked events (one F9 press each). Event captures with no usable marker are excluded from training.
- **Continuous states** are counted in minutes of recording.
- The live per-label counts are in `dataset/status.md`, which is regenerated automatically. This file is the plan, not the count.

## General recording rules

### Event captures

| | Falls (`fall_*`) | Other events (confounders) |
|---|---|---|
| Events per capture | 1 | up to 3, at least 15 s apart |
| Before the event | 6 s still (see [Fall timings](#fall-timings)) | at least 6 s before the first event |
| After the event | 12–14 s (see [Fall timings](#fall-timings)) | at least 10 s after the last event |
| Capture length | 20 s | 30–60 s |

- Press F9 **at impact**, not before the movement starts. The trainer aligns each marker to the motion-energy peak in [marker − 2 s, marker + 3 s].
- Events closer than 15 s get merged by the 10 s alarm refractory period and by marker alignment.

### Fall timings

Every fall capture lasts **20 s** and uses a segment plan from `dataset/segment_plans/`. The collector beeps at the start of each segment, so **the second beep means "fall now"**. Do not pass `--duration`: the length comes from the plan.

| Label | Segment plan | Timeline | Captures per room |
|---|---|---|---|
| `fall_forward` | `fall_standing.csv` | 0–6 s standing still → beep: fall, F9 at impact → lie still until the end | 12 |
| `fall_backward` | `fall_standing.csv` | same as above | 12 |
| `fall_side_left` | `fall_standing.csv` | same as above | 8 |
| `fall_side_right` | `fall_standing.csv` | same as above | 8 |
| `fall_from_chair` | `fall_chair.csv` | 0–6 s seated still → beep: fall, F9 at impact → lie still until the end | 8 (2 per direction) |
| `fall_recovered` | `fall_recovered.csv` | 0–6 s standing still → beep: fall, F9 at impact, get up → by the third beep (12 s), standing still until the end | 12 |

```powershell
python -m ml_pipeline.data_collection.serial_collector --port COM19 --label fall_forward `
    --segment-plan dataset\segment_plans\fall_standing.csv --start-delay 5 --session-file <room>.json --form
```

`--start-delay` is a countdown before the handshake, so it is not part of the 20 s. Allow about 1–1.5 min per capture including getting up and resetting, which is about 1–1.5 h for the 60 falls of one room.

Why these times:

- **6 s before the fall.** The first ~1.6 s of each capture is lost: ~0.6 s to the clock switch (see [Known issues](#known-issues)) and 1 s to filter start-up. A window is positive only when the fall lies between 0.5 s after its start and 1 s before its end, so a 4 s window needs 3 s of signal before the fall. That makes ~4.6 s, plus margin for F9 timing. With only 1–2 s before the fall, the fall can land in the lost part and the capture is excluded, as happened to 4 of the academy_3 captures.
- **12–14 s after the fall.** Full positive windows need ~3.5 s after the fall, plus up to 3 s of marker alignment. The severity check needs at least 5 s of data after the alarm to say whether the person stayed still. In `fall_recovered`, the 8 s of standing after getting up show the recovery.

### State captures

- Split each state into **captures of 2–5 min** (`random`: 5–10 min). A capture is never split between training and test, so one long capture goes entirely to one side.
- Record each room in **at least 2 sessions, preferably on different days**. The channel changes with furniture, doors and temperature.
- `empty_room`: use `--start-delay 10` or more, so you are out of the room with the door closed before recording starts.

### Variation

Spread every label's repetitions over these **position zones**, relative to the line between the receiver and the emitter:

| Zone | Where |
|---|---|
| A | On the receiver–emitter line |
| B | Beside the line (about 1 m off it) |
| C | Far from the line (opposite side of the room or a corner) |

- Also vary the **direction** of the movement relative to the line.
- With more than one person, **split the repetitions between people**.
- Fall on a mat for safety, and move the mat between zones so the model does not learn "mat = fall".

### Session metadata

Use one `--session-file` per room. Fill in the fields per capture with `--form` or flags.

| Field | Rule |
|---|---|
| `room` | Same exact text in every capture of that room. Splits group on this value. |
| `person_id` | **Always fill it in** (e.g. `hugo`, `rodrigo`). With several people use `+`, e.g. `hugo+rodrigo`. `--split person` treats a combination as its own group. |
| `person_position` | Zone `A`, `B` or `C`, plus a short free-text detail if useful. |
| `esp32_position`, `router_position`, `esp32_router_distance` | Measured once per room setup. |
| `activity`, `notes` | Variant details, e.g. fall direction for `fall_from_chair`, or what happened in a `random` capture. |

Keys outside these fields are dropped by the collector.

## Falls (positive class)

| Label | Target per room | Distribution | academy_3: recorded / usable |
|---|---|---|---|
| `fall_forward` | 12 | 4 per zone, split between people | 12 / 9 |
| `fall_backward` | 12 | 4 per zone, split between people | 12 / 12 |
| `fall_side_left` | 8 | 3 / 3 / 2 over zones A / B / C | 0 / 0 |
| `fall_side_right` | 8 | 3 / 3 / 2 over zones A / B / C | 8 / 7 |
| `fall_from_chair` | 8 | 2 per direction: backward, forward, left, right | 8 / 8 |
| `fall_recovered` | 12 | 4 forward, 4 backward, 4 sideways; get up within ~5 s | 0 / 0 |
| **Total** | **60** | | **40 / 36** |

"Usable" is what `python -m ml_pipeline.training.dataset build` accepted on 2026-11-18. The 4 excluded captures have their marker inside the start of the capture that is lost to the clock switch.

`fall_from_chair` is kept lower than forward and backward falls. It still needs enough repetitions because it is the fall least like the others (it starts seated, falls from lower and generates less motion energy) and it resembles `sit_abrupt`.

## Other events (hard negatives)

Windows that contain these events are sampled 3× more often in training, so the model learns what is *not* a fall. They still need F9 markers.

| Label | Target per room (events) | Priority | Notes |
|---|---|---|---|
| `lie_down_fast` | 12 | High | Most similar to the end of a fall. On the floor, bed and sofa. |
| `sit_abrupt` | 12 | High | Confuses with `fall_from_chair`. Use the same chair. |
| `stumble_recovered` | 12 | High | Trip or lose balance, then recover without reaching the floor. |
| `crouch_kneel` | 10 | High | Fast drop to a low position. |
| `bend_pickup` | 8 | Normal | |
| `stand_up_fast` | 8 | Normal | From chair and from floor. |
| `drop_object` | 8 | Normal | Heavy objects (bag, books) from standing height. |
| `door_slam` | 8 | Normal | Only if there is a door in or next to the room. |
| `door_pass` | 8 | Normal | Walk through a doorway in or next to the room. |
| `jump_stomp_clap` | 8 | Normal | |
| **Total** | **94** | | About 35 captures at up to 3 events each. |

## Continuous states (false-alarm measurement)

These measure **false alarms per hour**. With zero false alarms in T hours of state data, the 95 % upper bound is about 3 / T per hour. About 3 h over 3 rooms is therefore enough to claim fewer than 1 false alarm per hour.

| Label | Minutes per room | Priority | Notes |
|---|---|---|---|
| `random` | 20–30 | High | See [The `random` label](#the-random-label). |
| `walking` | 8–10 | High | Vary paths: across the line, along it, at random. |
| `chores` | 8–10 | High | Sudden movements and bending. |
| `lying` | 5 | High | Bed, sofa and floor. Looks like the period after a fall. |
| `empty_room` | 8 | High | Channel baseline. Nobody in the room. |
| `vigorous` | 5 | Normal | Exercise, jumping. |
| `sedentary_activity` | 5 | Normal | Desk work, reading, phone. |
| `sitting` | 3–5 | Normal | |
| `standing` | 3 | Normal | |
| `empty_adjacent_activity` | 3–5 | Only if relevant | Room empty, movement in a neighbouring room. |
| `pet` | 3–5 | Only if relevant | See [The `pet` label](#the-pet-label). |
| `interference` | 3–5 | Only if relevant | Other Wi-Fi traffic or devices active. |
| **Total** | **about 70–90** | | |

If time is short, record `random`, `walking`, `chores`, `lying` and `empty_room` first.

## The `random` label

`random` is a continuous state: **normal, unscripted activity**, recorded as it happens. It is the closest thing in the dataset to real use, so it gives the most realistic false-alarm rate.

- **What it includes:** anything people normally do in the room: walking around, sitting down and getting up, using the phone, talking, tidying, picking things up, going in and out.
- **People:** one or more (1–3). People may enter and leave during the capture. Record `person_id` as all people present (e.g. `hugo+rodrigo`), and the head count and any comings and goings in `notes`.
- **No script:** do not plan or announce movements, and do not perform falls or the marked events on purpose. No F9 markers are needed; they are ignored for state captures.
- **Something fall-like happens by accident** (a real stumble, a dropped object): carry on and write it in `notes` with the approximate time. The capture still counts as a negative.
- **Capture length:** 5–10 min each, 20–30 min per room, spread over at least 2 sessions.

## The `pet` label

`pet` is a continuous state: **an animal (here, a cat) moving in the room**. It exists to measure false alarms caused by the animal alone, so keep it apart from `random`. If the pet only shows up by chance during a `random` capture, leave that capture as `random` and write it in `notes`.

- **Cat alone in the room** is the cleanest case. Use `--start-delay 10` or more, with the door closed before recording starts, as for `empty_room`.
- **Variety to cover:**
  - playing with a toy, running
  - jumping down from furniture (the most fall-like: impact plus a sudden movement)
  - walking on the receiver–emitter line (zone A) and off it (zones B and C)
  - sleeping or grooming, as the calm case
- **Keep the cat away from the boards.** A cat lying on the receiver or the emitter changes the antenna, so the capture measures that and not the cat's movement.
- **Capture length:** 3–5 min each, in at least 2 sessions per room.
- **Metadata:** same `room` text as the other captures of that room. Put what the cat did, and roughly when, in `notes` (e.g. `jump from sofa at ~40 s`). State captures ignore F9 markers, so `notes` is the only record of those moments.
- **`person_id`:** fill in whoever is in the room. If nobody is, use the same value in every such capture. `--split person` treats each distinct value as its own group, so a value used only for `pet` captures becomes a group with no falls.
- **No event label for the jumps.** If hard negatives with F9 markers are wanted later, that needs a new label in `labels.md`, which invalidates the training cache.

## Time estimate per room

| Block | Approximate time (including resets) |
|---|---|
| Falls (60 captures) | 1.5 h |
| Other events (about 35 captures) | 45 min |
| Continuous states, including `random` | 1.5–2 h |
| **Total** | **3.5–4 h** |

## Known issues

As of 2026-11-18:

- **Clock switch at the start of each capture.** The receiver timestamps the first ~63 frames with `esp_timer`, then switches to the Wi-Fi RX clock. The RX clock is not aligned to `esp_timer`, so the timestamps jump at the switch. Once the receiver has been up for more than ~71.6 min, the jump is about 2^32 µs. The trainer treats the jump as a gap and drops the first ~0.6 s.
- **The academy_3 fall captures use the old layout**: 8–10 s, with the fall 1–2 s after the start. The 36 usable ones stay in the dataset and count toward academy_3's targets. Each gives about 4 positive windows instead of about 10, and almost no data for the severity check. The remaining academy_3 falls and all other rooms use the [Fall timings](#fall-timings) above.
- **`person_id` is empty** in all academy_3 captures, so `--split person` cannot be used on them yet. The person names are only in `notes`.
