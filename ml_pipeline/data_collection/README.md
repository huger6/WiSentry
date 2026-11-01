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
- `--label`: trial directory name; defaults to `empty_room`.
- `--output`: explicit CSV path; generated automatically when omitted.
- `--transport`: transport recorded in metadata (`usb_serial_jtag` by default).
- `--subcarrier-mask`: optional mask identifier/description stored in metadata.

For USB Serial/JTAG, no baud rate is required. DTR and RTS are set false
before the port is opened. The capture process holds COM19 while running, so
stop it before invoking `idf.py flash`.

Without `--output`, the file is created at
`dataset/raw/<label>/test<generation>_<timestamp>.csv`. The counter is updated
in `generation.txt`.

## Format

Each stored record starts with:

```text
CSI,timestamp,channel,...
```

The values are the interleaved signed 8-bit IQ bytes received from the board;
the subsequent preprocessing step converts them to amplitudes. This CSV layout
remains `CSI,timestamp,channel,...`. Companion files use the same basename:
`.stats.csv` contains STAT fields, `.log` contains decoded LOG text, and
`.meta.json` records protocol/transport/configuration and disconnect gaps.
Live status reports frame rate, effective CSI sampling rate, CRC errors,
resynchronizations, sequence gaps, device loss counters, and the unexplained
sequence-gap remainder. `tx_drops` is the firmware's aggregate transmit-drop
counter and can include dropped STAT/LOG frames as well as CSI.
