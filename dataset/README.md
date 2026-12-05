# Dataset

This directory contains the CSI data used by the project.

## Structure

```text
dataset/
├── raw/
│   └── <label>/*.csv
├── archive/
│   └── <batch>/<label>/*.csv
└── processed/
    └── <label>/*.csv
```

`raw/` contains captures received directly from the ESP32, organized by label.
`archive/` keeps captures that are out of use but not deleted, with the same
layout as `raw/`. Every tool reads only `raw/`, so archived captures are left
out of training, preprocessing, visualization and the status inventory. Each
batch has a README that says why it was archived; to use a capture again, move
it back to `raw/<label>/`.
A capture whose files end in `.bak` inside `raw/` is set aside: no tool reads
it. `unusable_captures_2026-12-05.md` lists those captures and why; removing the
suffix brings a capture back. `shift_markers` also leaves `.events.csv.bak`
backups next to captures that are still in use.
`processed/` contains the same trials after IQ conversion, null subcarrier
removal, and filter application.

The [dataset status inventory](./status.md) is maintained in English. It lists
every collected capture and shows whether it has been preprocessed and
visualized.

The inventory is rebuilt automatically when the collector finishes a capture,
when preprocessing runs, and after visualization runs. The shared update logic
lives in `ml_pipeline/dataset_status.py`; the Markdown file reflects the files
currently present in the raw, processed, and figures directories.

## Usage flow

Captures are created by the collector documented in the
[ml_pipeline README](../ml_pipeline/README.md). The preprocessing pipeline
reads `dataset/raw/` and writes to `dataset/processed/`, preserving labels and
file names.

Do not edit processed CSV files manually. To regenerate them, run the pipeline
again after updating the raw data or configuration.
