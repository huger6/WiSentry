# Room descriptions

`dataset/rooms.json` says what each room looks like and where the two boards were. It serves two purposes: to understand why falls are stronger in some captures, and later to choose a model for a room that a caregiver describes in the app.

## Words

| Word | Meaning |
|---|---|
| Room | The space: size, walls, doors, furniture |
| Setup | One placement of the two boards in a room. Moving a board makes a new setup. |
| Receiver | The ESP32 that records |
| Emitter | The other ESP32, or the router in a real home |
| Fall area | The floor where the falls were recorded. In the app: where the person spends most time. |

## Coordinates

All values are in **metres**, and `null` means "not measured yet". [room_coordinates.md](room_coordinates.md) explains where (0, 0) is, how to measure, and how to write each position.

## Fields of a room

| Field | What to write |
|---|---|
| `kind` | `living_room`, `bedroom`, `kitchen`, `bathroom`, `hallway`, `office`, `classroom`, `other` |
| `size` | `[x, y]`: along the door's wall, then into the room |
| `outline` | Optional. The corners `[x, y]`, in order, when the room is not a rectangle |
| `ceiling` | Height of the ceiling |
| `walls` | `brick`, `concrete`, `plasterboard`, `wood`, `other` |
| `openings` | Doors and windows: `kind` (`door` or `window`), `from` and `to` |
| `furniture` | Mainly large pieces (sofa, table, wardrobe, fridge): `kind`, `x`, `y`, `height`, `material`. Use `[]` when there is none. `height` and `material` may be `null`. |
| `fall_area` | A rectangle: `x` and `y` |
| `setups` | One or more, by name |
| `note` | Optional free text |

`material` is `wood`, `metal`, `glass`, `fabric`, `stone`, `plastic` or `other`. Areas are written as `[from, to]` in each direction.

A piece of furniture or a fall area that is turned, or is not a rectangle, has `corners` in the place of `x` and `y`: its corners `[x, y]`, in order.

Something round, like a round table, has `"round": true`: it is the circle or ellipse inside its `x` and `y`.

Something that hangs from the ceiling, like a lamp, also has `bottom`: the height of its lowest part (`null` when it is not measured yet). Its `height` is its top.

The app only sends rectangles that stand on the floor, with every value filled in.

## Fields of a setup

| Field | What to write |
|---|---|
| `receiver`, `emitter` | `x`, `y`, `height`, `on`, and an optional `note` |
| `recorded_as` | Only for old captures: the texts they have in `esp32_position` and `router_position` |
| `note` | Optional free text |

`on` is what the board stands on: `floor`, `chair`, `table`, `shelf`, `cabinet`, `tv_stand`, `fridge`, `appliance`, `window_sill`, `wall`, `ceiling`, `other`.

## Example

```json
"example": {
  "kind": "living_room",
  "size": [5, 4.5],
  "ceiling": 2.6,
  "walls": "brick",
  "openings": [{"kind": "door", "from": [0.5, 0], "to": [1.3, 0]}],
  "furniture": [
    {"kind": "sofa", "x": [0, 0.9], "y": [1.5, 3.5], "height": 0.8, "material": "fabric"}
  ],
  "fall_area": {"x": [1.2, 3.2], "y": [1.8, 3.4]},
  "setups": {
    "main": {
      "receiver": {"x": 4.8, "y": 0.9, "height": 0.6, "on": "chair"},
      "emitter": {"x": 0.3, "y": 4.2, "height": 1.1, "on": "shelf"}
    }
  }
}
```

## Check and draw

```powershell
python -m ml_pipeline.rooms check                   # mistakes, what is missing, captures per setup
python -m ml_pipeline.rooms draw --room room_hugo   # pictures in docs/generated/figures/rooms
```

Always look at the picture after filling in a room: a swapped `x` and `y` is obvious there. Furniture that blocks the direct line between the boards is drawn in a darker color.

## Recording

Give the setup's name with the room:

```powershell
python -m ml_pipeline.data_collection.serial_collector --label fall_forward --room room_hugo --setup corner_hifi
```

The collector warns when the setup is not described, and records anyway.

## What is computed

`setup_profile` in `ml_pipeline/shared/rooms.py` computes these values:

| Value | Why |
|---|---|
| `link_m`, `link_fraction` | Distance between the boards, in metres and relative to the room's diagonal |
| `low_height_m`, `high_height_m` | Heights of the two boards. It does not matter which one is higher. |
| `fall_line_distance_m` | How far the falls are from the direct line. 0 when the line passes over them. |
| `fall_line_height_m` | Height of the direct line near the falls |
| `line_blocked`, `metal_on_line` | Whether furniture stands in the way. Unknown while a piece on the line has no height. |
| `room_area_m2`, `room_shape`, `ceiling_m` | The room itself |

## Choosing a model (planned)

1. **Done:** the app asks for the same things, with fewer fields, and the API keeps them ([backend_api.md](backend_api.md#room-description)). Rooms are always rectangles there.
2. **Not done:** each model says in which setups it was trained. Today a model package only has the names of the rooms.
3. **Not done:** the profile of the new room is compared with the profiles of the setups, and the app suggests the model of the closest one.
4. **Not done:** when nothing is close enough, the app suggests the general model, trained in every room.

Before step 3 is written, it has to be shown that similar profiles really mean a better model:

- With four rooms, that can only be checked roughly. More rooms or more setups per room are worth more than more fields.
- On the runs of 2026-12-01 the general model beat the kitchen-only model in the kitchen, so a per-room model is not always the better choice.
- The receiver can also measure how flat the signal is in an empty room. That needs no tape measure, so it should be compared with the geometry.
