# Data Collection

`serial_collector.py` reads binary CSI/STAT/LOG frames from the USB Serial/JTAG
stream and writes each valid CSI packet to a CSV file. It uses a dedicated serial
reader thread, a large OS RX buffer when supported, and a separate disk writer.
The decoder resynchronizes after corrupt or dropped bytes. Capture continues
until interrupted with `Ctrl+C`; if the serial port disappears, it records the
gap in metadata and reconnects without truncating the output files.

## Usage

Run from the project root:

```powershell
python -m ml_pipeline.data_collection.serial_collector `
  --port COM19 `
  --label empty_room
```

Options:

- `--port`: ESP32 COM port; defaults to `COM19`.
- `--label`: required trial directory name.
- `--output`: explicit CSV path; generated automatically when omitted.
- `--raw-dump FILE`: optional binary file containing every byte read from the
  serial port. It is disabled by default and uses only the path you provide;
  it does not default to `dataset/`.
- `--firmware-config PATH`: firmware `sdkconfig` to read declared values from.
  By default the collector starts with `firmware/collector/sdkconfig`. After
  START_ACK it switches to the sdkconfig of the project named in the receiver's
  firmware ID (`wisentry_<project>/<version>`), prints that ID, and warns when
  the receiver does not run `firmware/collector`, the firmware for datasets.
  Firmware settings are no longer duplicated as capture command options.
- `--session-file FILE.json`: load room, positions, distance, and activity
  context from JSON. Direct context options override the corresponding file
  values.
- `--subcarrier-mask`: optional mask identifier/description stored in metadata.
- `--start-delay SECONDS`: beep during a countdown before capture begins.
- `--duration SECONDS`: stop automatically and close output files.
- `--notes TEXT`, `--room`, `--setup`, `--esp32-position`, `--router-position`,
  `--esp32-router-distance`, `--person-position`, and
  `--activity`: session context stored in metadata. Use `--form` to enter these
  fields interactively before the countdown. `--setup` names the board placement in
  `dataset/rooms.json` ([docs/rooms.md](../../docs/rooms.md)); the collector warns when the
  placement is not described there, and records anyway.
- `--hotkey KEY`: global function key that writes an event marker (default `F9`).
- `--segment-plan FILE.csv`: sequential named segments from a CSV with
  `name,duration` columns (duration in seconds). Transitions beep and are
  recorded. Without `--duration`, total segment duration sets auto-stop.

For USB Serial/JTAG, no baud rate is required. DTR and RTS are set false
before the port is opened. The capture process holds COM19 while running, so
stop it before invoking `idf.py flash`.

Without `--output`, the CSI file is created at
`dataset/raw/<label>/test<generation>_<timestamp>.csv`. Companion files are
created in the dedicated
`dataset/raw/<label>/logs/test<generation>_<timestamp>/` folder. This folder
contains the `.stats.csv`, `.log`, and `.meta.json` files for the capture. The
counter is updated in `generation.txt`. An adjacent `<capture>.events.csv`
stores host time, the latest CSI device timestamp, and markers/segment changes.
To correct badly timed F9 markers afterwards, run
`python -m ml_pipeline.data_collection.shift_markers <test number> <seconds> [--dry-run]`
(for example `14 -1`). It shifts `device_timestamp_us` and `host_time` of the
`marker` rows, refuses shifts that leave the capture, and keeps the first
`.events.csv.bak` backup.
Metadata includes session fields, the count and last decoded STATUS payload,
declared firmware configuration, measured CSI
sampling rate, STAT-derived ping replies per second, dominant observed CSI
length, and start/end channel and RSSI summaries. A warning is recorded and
printed when comparable declared and measured values differ by over 5%.
Existing capture names are never overwritten; a numeric suffix is used if needed.

## Remove recent capture generations

From the project root, remove the latest capture generation and its processed
files, figures, and preprocessing reports that reference it:

```powershell
.\clear_generation.ps1
```

Pass a number to remove that many generations, starting with the latest. Use
`-WhatIf` to preview the files that would be removed:

```powershell
.\clear_generation.ps1 3 -WhatIf
```

The collector counter in `generation.txt` is reset to the newest generation
that remains.

## Format

Each stored record starts with:

```text
CSI,timestamp,channel,...
```

The values are the interleaved signed 8-bit IQ bytes received from the board;
the subsequent preprocessing step converts them to amplitudes. This CSV layout
remains `CSI,timestamp,channel,...`. Companion files use the same basename:
`.stats.csv` contains STAT fields, `.log` contains decoded LOG text, and
`.meta.json` records the declared firmware configuration and disconnect gaps.
Live status reports frame rate, effective CSI sampling rate, CRC errors,
resynchronizations, sequence gaps, device loss counters, and the unexplained
sequence-gap remainder. `tx_drops` is the firmware's aggregate transmit-drop
counter and can include dropped STAT/LOG frames as well as CSI.

The frame analyzer reports both `rx - ping_ok` (all driver callbacks before
filters) and `queued - ping_ok` (post-filter CSI frames). With the default
beacon filter, the first may remain near 0.9 frames/s while the second should
be near zero. The analyzer also reports `type_rejected` from new `csi_diag A`
lines; older logs without that counter are shown as unavailable.

## Analyze periodic CSI frames

The read-only analyzer selects the longest timestamp segment and detects
packet-level robust-z outliers. It can also summarize the companion STAT and
LOG files:

```powershell
python -m ml_pipeline.data_collection.analyze_frames `
  dataset\raw\empty_room\test1_20261105_155442_111950.csv `
  --log dataset\raw\empty_room\logs\test1_20261105_155442_111950\test1_20261105_155442_111950.log
```

Pass `--stats <capture-stem>.stats.csv` when that companion file is available.
The outlier detector is intended for static-room captures; movement and
changing multipath reduce its reliability. The command reads inputs and prints
results without creating output files.
