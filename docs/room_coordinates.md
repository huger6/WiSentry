# Room coordinates

How to measure a room and write its positions in `dataset/rooms.json`. The other fields are explained in [rooms.md](rooms.md).

You need a tape measure and about 15 minutes per room. All values are in **metres**, and `null` means "not measured yet".

## The three directions

Stand in the **main door** (the one you usually come in through), looking into the room.

| Name | Where it starts | Direction |
|---|---|---|
| `x` | The corner on your **left**, on the door's wall | To the right, along the door's wall |
| `y` | The same corner | Into the room, away from the door's wall |
| `height` | The floor | Up |

That corner is the point (0, 0). The room seen from above:

```
 y
 ^
 4.5 +-----------------------------+
     | E                           |
     |                             |
     | [sofa]                      |
     |                             |
     |                           R |
     |                             |
   0 +--[door]---------------------+---> x
     0                             5

 R = receiver    E = emitter    You come in from below.
```

**If a value would be negative** (the room also goes to the left of that corner, or behind the door's wall), move (0, 0) until the whole room fits. Keep the directions.

## How to write each thing

| What | How to measure it | Example |
|---|---|---|
| Room `size` | `[x, y]`: first the door's wall, then into the room | `[5, 4.5]` |
| Board | `x` and `y` of the board, and `height` up to its **antenna** | `"x": 4.8, "y": 0.9, "height": 0.6` |
| Furniture | Where it starts and ends in `x` and in `y`, and `height` up to its **top** | `"x": [0, 0.9], "y": [1.5, 3.5], "height": 0.8` |
| Fall area | Where it starts and ends in `x` and in `y` | `"x": [1.2, 3.2], "y": [1.8, 3.4]` |
| Round furniture | `x` and `y` of the square around it, and `"round": true` | `"x": [3.3, 3.9], "y": [3.2, 3.8], "round": true` |
| Turned furniture or fall area | Every corner, walking around it, in the place of `x` and `y` | `"corners": [[3, 1.6], [4.9, 2.1], [5, 1.5], [3.2, 0.9]]` |
| Door or window | Its two ends, as points `[x, y]` | `"from": [0.5, 0], "to": [1.3, 0]` |
| Room `outline` | Only if the room is not a rectangle: every corner, walking along the walls | see below |

In `[start, end]`, the smaller number always comes first.

A window on the far wall of this room has `y` = 4.5 at both ends: `"from": [0.5, 4.5], "to": [2, 4.5]`.

## A room that is not a rectangle

`size` is the smallest rectangle around the whole room. This room has the top right part missing:

```
 4.5 +---------------+
     |               |
   3 |               +------+
     |                      |
     |                      |
   0 +--[door]--------------+
     0              3.5     5
```

```json
"size": [5, 4.5],
"outline": [[0, 0], [5, 0], [5, 3], [3.5, 3], [3.5, 4.5], [0, 4.5]]
```

A wall that ends inside the room, such as a partition between a kitchen and a living area, is walked along both sides: the outline goes to its end and comes back. If this room also had a wall from (3.5, 3) down to (3.5, 1.5):

```json
"outline": [[0, 0], [5, 0], [5, 3], [3.5, 3], [3.5, 1.5], [3.5, 3], [3.5, 4.5], [0, 4.5]]
```

## Order of work

1. Find (0, 0) and measure the two sides of the room and the ceiling.
2. Measure the doors and windows.
3. Measure both boards. Do this for every setup of the room.
4. Measure the large furniture: sofa, table, wardrobe, fridge.
5. Measure the area where the falls were recorded.
6. Check the result:

```powershell
python -m ml_pipeline.rooms check --room room_hugo
python -m ml_pipeline.rooms draw --room room_hugo
```

## Common mistakes

| Mistake | How you notice |
|---|---|
| `x` and `y` swapped | The picture does not look like the room |
| (0, 0) in the wrong corner | The picture is mirrored |
| Centimetres instead of metres | `check` says the number is too large |
| Height measured up to the table, not the antenna | Nothing warns you |

Being wrong by 10 cm is fine.
