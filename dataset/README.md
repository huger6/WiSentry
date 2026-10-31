# Dataset

This directory contains the CSI data used by the project.

## Structure

```text
dataset/
├── raw/
│   └── <label>/*.csv
└── processed/
    └── <label>/*.csv
```

`raw/` contains captures received directly from the ESP32, organized by label.
`processed/` contains the same trials after IQ conversion, null subcarrier
removal, and filter application.

## Usage flow

Captures are created by the collector documented in the
[ml_pipeline README](../ml_pipeline/README.md). The preprocessing pipeline
reads `dataset/raw/` and writes to `dataset/processed/`, preserving labels and
file names.

Do not edit processed CSV files manually. To regenerate them, run the pipeline
again after updating the raw data or configuration.
