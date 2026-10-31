# LEI-SE-Project

Project for capturing, processing, and analyzing Wi-Fi CSI signals with an
ESP32-C5. The firmware collects CSI data and sends it over UART; the Python
tools capture, process, and visualize that data.

## Modules

- [ESP-IDF firmware](./firmware/README.md): C application for the ESP32-C5,
  CSI capture, and UART telemetry.
- [Machine learning pipeline](./ml_pipeline/README.md): labeled capture and
  CSI file preprocessing.
- [Heatmaps](./docs/heatmap/README.md): image generation for visual capture
  inspection.
- [Dataset](./dataset/README.md): organization of raw and processed data.

## Overall workflow

1. Build and flash the [firmware](./firmware/README.md) to the board.
2. Capture data with the [collector](./ml_pipeline/README.md).
3. Store captures in `dataset/raw/<label>/`.
4. Run [preprocessing](./ml_pipeline/README.md).
5. Inspect results in `dataset/processed/` and reports in
   `docs/generated/processed/`.
6. Use the [heatmap tools](./docs/heatmap/README.md) for visual inspection.

## Python environment setup

From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r ml_pipeline\requirements.txt
```

See each module's README for specific instructions.
