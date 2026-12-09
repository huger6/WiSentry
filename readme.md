# LEI-SE-Project

Project for capturing, processing, and analyzing Wi-Fi CSI signals with an
ESP32-C5. The firmware collects CSI data and sends it over UART; the Python
tools capture, process, and visualize that data.

## Train the fall detector

> **One command trains the model** (from the project root, once captures are in
> `dataset/raw/<label>/`):
>
> ```powershell
> python -m ml_pipeline.training.train --model cnn_gru
> ```

To compare it with the feature baseline:

```powershell
python -m ml_pipeline.training.train --model baseline
python -m ml_pipeline.training.train --model cnn_gru
python -m ml_pipeline.training.evaluate summary
```

Setup, options and outputs are in the
[training README](./ml_pipeline/training/README.md#quick-start-train-the-model).

## Modules

- [ESP-IDF firmware](./firmware/README.md): one ESP-IDF project per firmware,
  with the shared receiver code in `firmware/components`:
  - [collector](./firmware/collector/README.md): capture-only receiver (CSI over
    USB, no model);
  - [detector](./firmware/detector/README.md): receiver with the on-device fall
    detector and alerts to the backend, also used to record datasets;
  - [detector_ble](./firmware/detector_ble/README.md): the detector, plus setup and
    model or firmware installation from a phone or a PC, over Bluetooth or USB;
  - [emitter](./firmware/emitter/README.md): SoftAP that answers the receiver's
    pings, for two-board captures.
- [Machine learning pipeline](./ml_pipeline/README.md): labeled capture and
  CSI file preprocessing.
- [Fall-detection training](./ml_pipeline/training/README.md): baseline and
  CnnGru models with grouped cross-validation and event-level metrics.
- [Heatmaps](./docs/heatmap/README.md): image generation for visual capture
  inspection.
- [Dataset](./dataset/README.md): organization of raw and processed data.
- [Diagrams](./docs/diagrams/README.md): PlantUML activity diagrams, decision
  trees and the session state machine for the main flows.

## Overall workflow

   1. Build and flash the [emitter firmware](./firmware/emitter/README.md) to one ESP32-C5.
   2. Build and flash the [detector firmware](./firmware/detector/README.md) to the other ESP32-C5.
   3. Capture data with the [collector](./ml_pipeline/README.md).
   4. Store captures in `dataset/raw/<label>/`.
   5. Run [preprocessing](./ml_pipeline/README.md).
   6. Inspect results in `dataset/processed/` and reports in
   `docs/generated/processed/`.
   7. Use the [heatmap tools](./docs/heatmap/README.md) for visual inspection.

## Python environment setup

From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r ml_pipeline\requirements.txt
```

See each module's README for specific instructions.
