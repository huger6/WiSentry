# Data Collection

`serial_collector.py` reads CSI lines sent by the firmware over UART and
writes each valid packet to a CSV file. Capture continues until interrupted
with `Ctrl+C`; if the serial port disappears, the collector waits and retries
the connection.

## Usage

Run from the project root:

```powershell
python ml_pipeline\data_collection\serial_collector.py `
  --port COM19 `
  --baud-rate 921600 `
  --label empty_room
```

Options:

- `--port`: ESP32 COM port; defaults to `COM19`.
- `--baud-rate`: UART speed; defaults to `921600`.
- `--label`: trial directory name; defaults to `empty_room`.
- `--output`: explicit CSV path; generated automatically when omitted.

Without `--output`, the file is created at
`dataset/raw/<label>/test<generation>_<timestamp>.csv`. The counter is updated
in `generation.txt`.

## Format

Each stored record starts with:

```text
CSI,timestamp,channel,...
```

The following values are the interleaved IQ values received from the board.
The subsequent preprocessing step converts them to amplitudes.
