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
| Capture length | 20 s (`fall_recovered`: 30 s) | 30–60 s |

- Press F9 **at impact**, not before the movement starts (on macOS: Enter in the collector's terminal). The trainer aligns each marker to the motion-energy peak in [marker − 2 s, marker + 3 s].
- Events closer than 15 s get merged by the 10 s alarm refractory period and by marker alignment.

### Fall timings

Set the capture length with `--duration`: **20 s** for every fall, **30 s** for `fall_recovered`. The collector beeps when recording starts, at the end of the `--start-delay` countdown, and each time F9 is pressed. Count the seconds from the start beep.

| Label | Length | Timeline | Captures per room |
|---|---|---|---|
| `fall_forward` | 20 s | 0–6 s standing still → fall, F9 at impact → lie still until the end | 12 |
| `fall_backward` | 20 s | same as above | 12 |
| `fall_side_left` | 20 s | same as above | 8 |
| `fall_side_right` | 20 s | same as above | 8 |
| `fall_recovered` | 30 s | 0–6 s standing still → fall, F9 at impact → lie still for ~15 s (count from the F9 beep) → get up → stand still until the end | 12 |

```powershell
python -m ml_pipeline.data_collection.serial_collector --port COM19 --label fall_forward `
    --duration 20 --start-delay 5 --session-file <room>.json --form
```

`--start-delay` is a countdown before the handshake, so it is not part of the 20 s. Allow about 1–1.5 min per capture including getting up and resetting, which is about 1–1.3 h for the 52 falls of one room.

Earlier versions of this file used segment plans in `dataset/segment_plans/`, but those files never reached the repository.

Why these times:

- **6 s before the fall.** The first 1 s of each capture is lost to filter start-up; captures from before 2026-11-19 also lost ~0.6 s to a clock switch (see [Known issues](#known-issues)). A window is positive only when the fall lies between 0.5 s after its start and 1 s before its end, so a 4 s window needs 3 s of signal before the fall. That makes ~4 s, plus margin for F9 timing. With only 1–2 s before the fall, the fall can land in the lost part and the capture is excluded, as happened to 4 of the academy_3 captures.
- **12–14 s after the fall.** Full positive windows need ~3.5 s after the fall, plus up to 3 s of marker alignment. The severity check needs at least 5 s of data after the alarm to say whether the person stayed still. In `fall_recovered`, getting up at ~22 s leaves about 5 s of standing at the end, which shows the recovery.

### State captures

- Split each state into **captures of 2–5 min** (`random`: 5–10 min). A capture is never split between training and test, so one long capture goes entirely to one side.
- Record each room in **at least 2 sessions, preferably on different days**. The channel changes with furniture, doors and temperature.
- `empty_room`: use `--start-delay 10` or more, so you are out of the room with the door closed before recording starts.

### Variation

All repetitions are recorded in **the same spot of the room**; there are no position zones.

- Vary the **direction** of the movement relative to the line between the receiver and the emitter.
- With more than one person, **split the repetitions between people**.
- Fall on a mat for safety, and leave it in place during the room's other captures too, so the model does not learn "mat = fall".

### Board placement

Board placement decides how strongly a fall shows up in the CSI.
- **Measured strength.** In room_hugo, and in kitchen_mateus with the emitter on top of the fridge, falls reached only 4–5× their capture's median, about as much as walking. In academy_3 they reached about 30×, and in kitchen_mateus with the emitter on a chair about 12×.
- **What worked.** Both boards on tables or chairs, away from large metal objects (fridge, hi-fi), with open floor between them.
- **Check a new setup before the batch.** Run `python -m ml_pipeline.training.check_recording` after each of the first 2–3 falls (it checks the latest capture in about a second), or look at them in the `motion_energy` plot (`python -m ml_pipeline.visualization.generate <capture.csv>`). The fall should stand clearly above the rest of the capture, about 10× or more.
- **A few centimetres matter.** In room_hugo on 2026-12-05, moving the emitter about 4 cm turned falls of about 60× (RSSI −53 dBm) into about 4× (RSSI −48 dBm). Keep checking during the session, and treat a change in RSSI of more than about 2 dB as a moved board.

### Session metadata

Use one `--session-file` per room. Fill in the fields per capture with `--form` or flags.

| Field | Rule |
|---|---|
| `room` | Same exact text in every capture of that room. Splits group on this value. |
| `setup` | Where the two boards are: one of the room's setups in `rooms.json` ([docs/rooms.md](../docs/rooms.md)). Moving a board is a new setup. |
| `person_position` | Optional short free text, if the spot differs from the usual one. |
| `esp32_position`, `router_position`, `esp32_router_distance` | Free text from before `setup` existed. Not needed when `setup` is given. |
| `activity`, `notes` | Variant details, e.g. fall direction for `fall_recovered`, or what happened in a `random` capture. Also write who took part in `notes` (e.g. `hugo`, `hugo+rodrigo`): it is kept for the project statistics only, and training never reads it. |

Keys outside these fields are dropped by the collector.

## Falls (positive class)

| Label | Target per room | Distribution |
|---|---|---|
| `fall_forward` | 12 | Split between people |
| `fall_backward` | 12 | Split between people |
| `fall_side_left` | 8 | |
| `fall_side_right` | 8 | |
| `fall_recovered` | 12 | 4 forward, 4 backward, 4 sideways; get up after ~15 s on the floor |
| **Total** | **52** | |

Falls from a chair are out of scope since 2026-12-01: there is no label for them, and their captures were deleted.

## Other events (hard negatives)

Windows that contain these events are sampled 3× more often in training, so the model learns what is *not* a fall. They still need F9 markers.

| Label | Target per room (events) | Priority | Notes |
|---|---|---|---|
| `lie_down_fast` | 12 | High | Most similar to the end of a fall. On the floor, bed and sofa. |
| `sit_abrupt` | 12 | High | Sit down hard on a chair or sofa. |
| `stumble_recovered` | 12 | High | Trip or lose balance, then recover without reaching the floor. |
| `crouch_kneel` | 10 | High | Fast drop to a low position. |
| `bend_pickup` | 8 | Normal | |
| `stand_up_fast` | 8 | Normal | From chair and from floor. |
| `drop_object` | 8 | Normal | Heavy objects (bag, books) from standing height. |
| `door_slam` | 7 | Normal | Only if there is a door in or next to the room. |
| `door_pass` | 8 | Normal | Walk through a doorway in or next to the room. |
| `jump_stomp_clap` | 8 | Normal | |
| **Total** | **93** | | About 35 captures at up to 3 events each. |

## Continuous states (false-alarm measurement)

These measure **false alarms per hour**. With zero false alarms in T hours of state data, the 95 % upper bound is about 3 / T per hour. About 3 h over 3 rooms is therefore enough to claim fewer than 1 false alarm per hour.

| Label | Minutes per room | Priority | Notes |
|---|---|---|---|
| `random` | 32 | High | See [The `random` label](#the-random-label). |
| `walking` | 10 | High | Vary paths: across the line, along it, at random. |
| `chores` | 5 | High | Sudden movements and bending. |
| `lying` | 5 | High | Bed, sofa and floor. Looks like the period after a fall. |
| `empty_room` | 8 | High | Channel baseline. Nobody in the room. |
| `vigorous` | 1 | Normal | Exercise, jumping. |
| `sedentary_activity` | 5 | Normal | Desk work, reading, phone. |
| `sitting` | 5 | Normal | |
| `standing` | 3 | Normal | |
| `empty_adjacent_activity` | 3 | Only if relevant | Room empty, movement in a neighbouring room. |
| `pet` | 6 | Only if relevant | See [The `pet` label](#the-pet-label). |
| **Total** | **83** | | |

If time is short, record `random`, `walking`, `chores`, `lying` and `empty_room` first.

## The `random` label

`random` is a continuous state: **normal, unscripted activity**, recorded as it happens. It is the closest thing in the dataset to real use, so it gives the most realistic false-alarm rate.

- **What it includes:** anything people normally do in the room: walking around, sitting down and getting up, using the phone, talking, tidying, picking things up, going in and out.
- **People:** one or more (1–3). People may enter and leave during the capture. Write in `notes` everyone present (e.g. `hugo+rodrigo`), the head count and any comings and goings.
- **No script:** do not plan or announce movements, and do not perform falls or the marked events on purpose. No F9 markers are needed; they are ignored for state captures.
- **Something fall-like happens by accident** (a real stumble, a dropped object): carry on and write it in `notes` with the approximate time. The capture still counts as a negative.
- **Capture length:** 5–10 min each, 32 min per room, spread over at least 2 sessions.

## The `pet` label

`pet` is a continuous state: **an animal (here, a cat) moving in the room**. It exists to measure false alarms caused by the animal alone, so keep it apart from `random`. If the pet only shows up by chance during a `random` capture, leave that capture as `random` and write it in `notes`.

- **Cat alone in the room** is the cleanest case. Use `--start-delay 10` or more, with the door closed before recording starts, as for `empty_room`.
- **Variety to cover:**
  - playing with a toy, running
  - jumping down from furniture (the most fall-like: impact plus a sudden movement)
  - walking on the receiver–emitter line and off it
  - sleeping or grooming, as the calm case
- **Keep the cat away from the boards.** A cat lying on the receiver or the emitter changes the antenna, so the capture measures that and not the cat's movement.
- **Capture length:** 3–5 min each, in at least 2 sessions per room.
- **Metadata:** same `room` text as the other captures of that room. Put what the cat did, and roughly when, in `notes` (e.g. `jump from sofa at ~40 s`). State captures ignore F9 markers, so `notes` is the only record of those moments.
- **No event label for the jumps.** If hard negatives with F9 markers are wanted later, that needs a new label in `labels.md`, which invalidates the training cache.

## Time estimate per room

| Block | Approximate time (including resets) |
|---|---|
| Falls (52 captures) | 1.25 h |
| Other events (about 35 captures) | 45 min |
| Continuous states, including `random` | 1.5–2 h |
| **Total** | **3.5–4 h** |

## Known issues

- **Clock switch at the start of each capture (fixed on 2026-11-19, commit `056986c`).** Older firmware timestamped the first ~63 frames with `esp_timer` and then switched to the unaligned Wi-Fi RX clock, so the timestamps jumped and the trainer dropped the first ~0.6 s. Captures recorded since then lose only the 1 s filter start-up.
- **The academy_3 falls of 2026-11-18 use the old layout**: 8–10 s, with the fall 1–2 s after the start.
  - The 19 that remain stay in the dataset and count toward academy_3's targets.
  - Most give fewer positive windows than a 20 s capture, which gives about 10, and almost no data for the severity check.
  - Every later fall capture uses the [Fall timings](#fall-timings) above.
- **The room_rodrigo event captures of 2026-12-10 (test956–962) got their markers afterwards.** F9 did not register while they were recorded, as in the archived room_rodrigo captures of 2026-12-08, so none of the 7 had a marker. Each marker was then placed on the capture's largest motion-energy peak, as `check_recording` computes it, so it sits on the peak (lag 0 s) instead of where a person pressed F9.
  - test956 `fall_forward` at 7.1 s (18× the capture median), test957 `stumble_recovered` at 11.9 s (26×), and the `drop_object` captures test961 at 10.1 s (6.5×) and test962 at 7.4 s (3.8×) each have one clear peak.
  - In the `drop_object` captures test958 (3.5 s), test959 (9.8 s) and test960 (7.0 s) the largest peak is 1.9–2.6×, no stronger than in an empty room, so these markers may not be on the drop.
  - The events are weaker than in the same placement on 2026-12-01 (falls there: median 96×), and the RSSI stayed at the empty room's −50 dBm instead of dropping to about −60 as in those falls, so the person was probably off the line between the boards.
