# Data Pipeline

The `ml_pipeline` module provides Python tools for capturing CSI data over
UART and converting it into a representation suitable for preprocessing.

Detailed documentation:

- [Data collection](./data_collection/README.md)
- [Preprocessing](./preprocessing/README.md)
- Visualization: generate all six plots for one capture or every processed capture.
- [Training](./training/README.md): fall-detection models (feature baseline,
  CnnGru, optional CnnTcn) with grouped cross-validation and event-level metrics.
  Training dependencies are in `requirements-training.txt`.

## Dependencies

From the project root:

```powershell
python -m pip install -r ml_pipeline\requirements.txt
```

The main dependencies are NumPy, SciPy, Matplotlib, and PySerial.

## Capture data

With the firmware running, start the collector from the project root:

```powershell
python -m ml_pipeline.data_collection.serial_collector `
  --port COM19 `
  --label empty_room
```

By default, the collector creates a file at
`dataset/raw/<label>/test<generation>_<timestamp>.csv`. Its companion
`.stats.csv`, `.log`, and `.meta.json` files are placed in
`dataset/raw/<label>/logs/<test-generation-and-timestamp>/`. A custom CSV
destination can also be specified:

```powershell
python -m ml_pipeline.data_collection.serial_collector `
  --port COM19 `
  --label fall `
  --output dataset\raw\fall\trial_01.csv
```

The `--port`, `--label`, and `--output` arguments are optional.
Stop the capture with `Ctrl+C`. The generation counter is stored in
`generation.txt`.

## Preprocess captures

```powershell
python -m ml_pipeline.preprocessing.pipeline
```

Existing processed CSVs are skipped by default. Use `--regenerate y` to rebuild
them.

The pipeline reads all CSV files under `dataset/raw/`, preserves label
directories, and writes the results to `dataset/processed/`. Each run creates
a report in `docs/generated/processed/`.

To use different directories:

```powershell
python -m ml_pipeline.preprocessing.pipeline `
  --input dataset\raw `
  --output dataset\processed `
  --report-dir docs\generated\processed
```

## Visualize captures

Generate all six figures for one raw or processed CSV:

```powershell
python -m ml_pipeline.visualization.generate dataset\processed\empty_room\test1.csv
```

Passing a raw CSV is also supported when its processed counterpart exists:

```powershell
python -m ml_pipeline.visualization.generate dataset\raw\empty_room\test1.csv
```

Omit the path to generate figures for every CSV under `dataset/processed/`:

```powershell
python -m ml_pipeline.visualization.generate
```

Existing images are skipped by default. Use `--regenerate y` to rebuild them.
The `--regenerate` option accepts `y` or `n` in both commands and defaults to
`n`. The capture and pipeline state inventory is maintained in English in
`dataset/status.md`.

`time_series` and `csi_overview` select five subcarriers spread across the
valid band by default. Use `--subcarriers variance` to select the most variable
channels, or pass capture SC IDs such as `--subcarriers 3,40,51`. `--count`
changes the number selected by `auto` or `variance`. Processed CSVs currently
renumber the retained (non-null) columns from zero, so these IDs refer to those
retained columns rather than the original CSI bin numbers. Use
`--subcarriers variance --count 4` to reproduce the former four-channel
variance selection.

Figures are written to `docs/generated/figures/<plot>/<label>/`. Use
`--output-dir` to choose a different figure root.

Processing converts interleaved IQ values to amplitude, removes null
subcarriers, applies the Hampel outlier filter, and applies a Butterworth
band-pass filter. The parameter configuration is in `preprocessing/config.py`.

## Structure

```text
ml_pipeline/
├── data_collection/serial_collector.py
├── preprocessing/
│   ├── conversion.py
│   ├── config.py
│   ├── filters.py
│   └── pipeline.py
├── shared/                  # reader, robust stats, vectorized signal helpers
├── training/                # dataset cache, baseline, CnnGru, evaluation, registry
├── visualization/
├── requirements.txt
└── requirements-training.txt
```

## Train models

```powershell
python -m ml_pipeline.training.dataset build
python -m ml_pipeline.training.train --model baseline --split capture
python -m ml_pipeline.training.train --model cnn_gru --split capture
```

See the [training README](./training/README.md) for comparisons, room
fine-tuning, replay plots and the model registry.
