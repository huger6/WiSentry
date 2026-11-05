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
- `--firmware-config PATH`: firmware `sdkconfig` to read declared values from;
  defaults to `firmware/sdkconfig` in this project. Firmware settings are no
  longer duplicated as capture command options.
- `--session-file FILE.json`: load room, position, distance, person, and activity
  context from JSON. Direct context options override the corresponding file
  values.
- `--subcarrier-mask`: optional mask identifier/description stored in metadata.
- `--start-delay SECONDS`: beep during a countdown before capture begins.
- `--duration SECONDS`: stop automatically and close output files.
- `--notes TEXT`, `--room`, `--esp32-position`, `--router-position`,
  `--esp32-router-distance`, `--person-id`, `--person-position`, and
  `--activity`: session context stored in metadata. Use `--form` to enter these
  fields interactively before the countdown.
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
Metadata includes session fields, declared firmware configuration, measured CSI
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
