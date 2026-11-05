# CSI Preprocessing

The pipeline transforms CSV captures into amplitude matrices ready for
analysis. It processes raw CSI capture CSV files found under `dataset/raw/`,
preserves label directories, and writes the results to `dataset/processed/`.
Collector companion files such as `.stats.csv` and `.events.csv` are ignored.

## Run

From the project root:

```powershell
python -m ml_pipeline.preprocessing.pipeline
```

Custom directories:

```powershell
python -m ml_pipeline.preprocessing.pipeline `
  --input dataset\raw `
  --output dataset\processed `
  --report-dir docs\generated\processed
```

Each run generates a Markdown report in `--report-dir`.
By default, captures that already have a processed CSV are skipped. Pass
`--regenerate y` to replace existing processed files; `--regenerate n` is the
default. The English inventory at `dataset/status.md` records collected
captures and whether preprocessing and visualization outputs exist. The shared
updater is in `ml_pipeline/dataset_status.py` and also runs after collection
and visualization.

## Check anomalous rows

Use `check_csv.py` to count malformed or inconsistent CSI rows without
changing the input file:

```powershell
python ml_pipeline\preprocessing\check_csv.py `
  dataset\raw\empty_room\test2_20261031_002528_026039.csv
```

The checker reports the dominant IQ width, the number of anomalous records,
their physical line numbers and CSI record numbers, and the reason for each
anomaly. To remove those records, pass the
explicit `--remove-anomalies` option:

```powershell
python ml_pipeline\preprocessing\check_csv.py `
  dataset\raw\empty_room\test2_20261031_002528_026039.csv `
  --remove-anomalies
```

Removal is not enabled by default. When enabled, the CSV is rewritten
atomically and only anomalous CSI records are removed from the original path,
including when multiple records share the same physical CSV line.

## Stages

1. Read CSI records and separate metadata from IQ values.
2. Convert interleaved IQ values to amplitude.
3. Remove fully null subcarriers.
4. Apply the Hampel filter when configured.
5. Apply the Butterworth band-pass filter.
6. Write processed values while preserving timestamps and channels.

If a capture contains packets with inconsistent numbers of IQ values, the
pipeline uses the dominant packet width and skips the inconsistent packets.
The skipped count is recorded in the generated report. If there is no unique
dominant width, processing stops with an explicit error because the signal
shape is ambiguous.

Sampling, band, filter, and PCA parameters are defined in `config.py`. PCA is
only applied when a projector fitted on training data is provided; the current
CLI execution does not fit that projector.

## Sampling timestamps

The firmware adds the ESP32 monotonic timestamp in microseconds to each CSI
record. `sampling.py` estimates the packet frequency as the inverse median
positive interval, reports interval jitter and long gaps, and the preprocessing
pipeline uses that per-capture frequency for the Butterworth filter. Long gaps
are intervals above 1.5 times the median by default.

Inspect the sampling estimate for one capture with:

```powershell
python -m ml_pipeline.preprocessing.sampling `
  dataset\raw\empty_room\test2_20261031_002528_026039.csv
```

Older CSV captures with ISO timestamps remain readable and are reported as
using the legacy host receive clock; new firmware captures use the ESP32 clock.
