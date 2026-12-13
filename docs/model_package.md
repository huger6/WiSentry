# Model package format (`.wsm`, version 1)

A model package is one binary file that holds everything the receiver needs to run
one trained fall detector:

- which CSI bytes to read;
- how to filter them;
- the quantized network;
- how to turn its outputs into alarms.

The training side writes it from a saved run (`python -m ml_pipeline.training.export`).
The firmware parses it in `firmware/components/fall_inference/model_package.c`.

The receiver runs exactly one package at a time:

| Source | Where | How it gets there |
|---|---|---|
| Default | Embedded in the application image | Built in from `firmware/components/detector_app/model/default_model.wsm` |
| Uploaded | `model` flash partition (256 KB) | Provisioning over BLE or USB ([provisioning.md](provisioning.md)); later, downloaded from the backend |

- **Which one runs.** The uploaded package runs when one is stored and passes
  validation; otherwise the default runs.
- **Uploading.** A new upload replaces the stored package. While it is being written,
  and if it fails, the default runs.
- **Per-room models.** The app or the backend picks a better package for the room and
  uploads it. The receiver reports in every heartbeat which package it runs
  ([backend_api.md](backend_api.md)).
- **Cost.** Only the running package uses RAM (its working arena) and CPU. A package
  that is stored but not running is just bytes in flash.

## What the firmware does with a package

The firmware reproduces the training signal path in `ml_pipeline/training/dataset.py`
sample by sample, then the windowed network and the post-processing in
`ml_pipeline/training/evaluate.py`:

1. **Frame check.** Keep only CSI frames whose length equals `csi_len`.
2. **Amplitudes.** Subcarrier `k` has its imaginary part in byte `2k` and its real part
   in byte `2k + 1`, both signed. Its amplitude is `sqrt(I² + Q²)`. Only the `C`
   subcarriers listed in the package are used, in the listed order.
3. **Segments.** A sample starts a new segment when the time since the previous accepted
   sample is greater than `gap_us`, or when the clock goes backwards. A sample with the
   same timestamp as the previous one is dropped.
4. **Uniform grid.** Within a segment, amplitudes are interpolated linearly onto a grid
   that starts at the segment's first timestamp and steps by `sample_period_us`.
5. **Hampel filter.** A centred window of `2h + 1` samples, where `h` is the half
   window, with edge padding at the segment start. A sample is replaced by the window
   median when `|x − median| > sigmas · max(1.4826 · MAD, min_scale)`. On the device
   this delays the signal by `h` samples.
6. **Band-pass.** Causal second-order sections (direct form II transposed). The state
   starts at `zi · x₀`, where `x₀` is the segment's first Hampel output; this is
   `scipy.signal.sosfilt` with `zi = sosfilt_zi(sos) · x₀`.
7. **Trim.** The first `trim_samples` band-pass outputs of each segment are discarded
   (filter start-up).
8. **Network.** The front-end layers run on every sample. Every `hop_steps` front-end
   steps, once `window_steps` of them exist in the segment, the GRU head runs over the
   last `window_steps` steps from a zero state and produces one logit.
9. **Alarm.** An alarm fires when at least `votes_needed` of the last `votes_window`
   logits of the segment reach `threshold_logit`, and at least `refractory_ms` have
   passed since the previous alarm. The refractory period carries across segments, and a
   clock that goes backwards never ends it (as in `capture_alarms`).
10. **Severity.** After an alarm, the firmware measures motion energy for up to
    `severity_window_samples`. Motion energy is the mean across subcarriers of the
    variance over a trailing `energy_window_samples` window, restarted at the alarm
    sample. The verdict is:
    - `unknown` if the segment ends before `severity_min_samples`, or if there is no
      stillness threshold;
    - `no_recovery` if more than half of the energy values are at or below
      `stillness_threshold`;
    - `recovered` otherwise.
11. **Motion gate** (only when `gate_threshold` is a number). Before running the GRU,
    the firmware takes the largest motion energy (same definition, trailing window not
    restarted) over the window's last `window_steps · total_stride` samples. If it is
    below `gate_threshold`, the GRU does not run and the window counts as a vote
    against.

Windows are therefore the same ones `build_windows` produces: they start at the segment
start (after the trim) and step by `hop_steps · total_stride` samples. `total_stride` is
the product of the front-end strides.

### Known differences from the training path

| Difference | Effect |
|---|---|
| Float32 signal processing (training uses float64, then caches float16) | Relative differences of about 1e-5 before quantization. |
| Network quantization (int8 weights, int16 activations) | Measured by the exporter and reported in the package metadata. |
| Hampel at the segment end: the device never sees the right-edge padding. | Only windows ending in the last `h` samples of a segment differ; online, those windows are never evaluated. |
| Gap threshold uses the nominal period: training uses 5 × the capture's median interval. | Identical while the ping interval is 10 ms. |
| Severity uses a majority count instead of `np.median`. | Differs only when exactly half of the values are at or below the threshold. |

## Binary layout

All integers are little-endian and all floats are IEEE 754 binary32. Every section and
every tensor starts at a multiple of 4 bytes, and the firmware places packages at 4-byte
aligned addresses: the embedded default through an aligned `.incbin`, the `model`
partition through a memory map. The parser rejects a misaligned buffer. It still reads
fields with byte copies, so no access depends on the C compiler's aliasing rules.

```
+--------------------+  offset 0
| File header (32 B) |
+--------------------+  offset 32
| Section 1          |  section header (8 B) + payload + zero padding to a multiple of 4
| Section 2          |
| ...                |
+--------------------+  offset total_size − 32
| SHA-256 (32 B)     |  over bytes [0, total_size − 32)
+--------------------+  offset total_size
```

### File header

| Offset | Type | Field | Value |
|---:|---|---|---|
| 0 | char[4] | `magic` | `WSMP` |
| 4 | u16 | `format_version` | `1` |
| 6 | u16 | `header_size` | `32` |
| 8 | u32 | `total_size` | Size of the whole file, including the SHA-256 trailer |
| 12 | u16 | `section_count` | Number of sections |
| 14 | u16 | `flags` | `0` |
| 16 | u8[16] | reserved | `0` |

### Section header

| Offset | Type | Field |
|---:|---|---|
| 0 | u16 | `type` |
| 2 | u16 | `flags` (`0`) |
| 4 | u32 | `length`: payload bytes, not counting the padding |

The payload starts right after the section header. It is followed by zero padding up to
the next multiple of 4, so every section header starts at an offset that is a multiple
of 4.

| Type | Name | Required |
|---:|---|---|
| 1 | `IDENTITY` | yes |
| 2 | `METADATA` | no |
| 3 | `INPUT` | yes |
| 4 | `FILTER` | yes |
| 5 | `NETWORK` | yes |
| 6 | `POSTPROCESS` | yes |
| 7 | `NETWORK_F32` | no |

Each known type appears at most once. The firmware skips unknown types, so a newer
exporter can add optional sections without breaking older firmware.

### `IDENTITY` (1)

| Offset | Type | Field |
|---:|---|---|
| 0 | u8 | `id_len` (1–47) |
| 1 | char[`id_len`] | `model_id`, ASCII `[A-Za-z0-9._-]` |

The receiver reports `model_id`, plus the first 8 bytes of the SHA-256 trailer in hex,
as its model identity. The character set needs no escaping in JSON or in logs.

### `METADATA` (2)

A UTF-8 JSON object, ignored by the firmware. The exporter writes:

- `run_id`, `arch`, `created`, `exporter_version`;
- `rooms`, `split`, `dataset_key`, `git`;
- `threshold` (the one in `POSTPROCESS`) and `trained_threshold` (the run's, which
  `export build --threshold` can replace), and a summary of the cross-validation metrics;
- the quantization report (calibration ranges, logit error against the float model);
- `catalog` (since 2026-12-12): what the backend needs to choose the model for a room.

The app or the backend can read it to choose a model for a room without knowing the
rest of the format.

`catalog` holds `version` (1), `trained` (the run's start), `code` (git commit of the training
code), `split`, `distilled`, `seeds`,
`threshold`, `captures`, `fall_captures`, `cv` (cross-validation in all rooms at `threshold`:
`fall_events`, `fall_detected`, `fall_recall`, `state_hours`, `false_alarms_per_hour`; the
students' results for a distilled run) and `rooms`. Each room has `captures`, `fall_captures`,
`setups` (captures per setup of `dataset/rooms.json`, `unknown` when a capture's metadata is
gone), `data` (SHA-256 of the sorted `stem:sha1` list of its training captures) and `cv` (the
same results on that room's captures). Results are null when the report has no operating
point at `threshold`. `tools/publish_models.py` computes the same block for packages exported
before it existed.

### `INPUT` (3)

| Offset | Type | Field | Default export |
|---:|---|---|---|
| 0 | u16 | `csi_len`: raw CSI bytes per frame, even, ≤ 1008 | 106 |
| 2 | u16 | `channels` `C`: subcarriers used (1–64) | 52 |
| 4 | u8 | `wifi_band`: 0 any, 1 = 2.4 GHz, 2 = 5 GHz | 2 |
| 5 | u8 | `wifi_channel`: 0 = not checked | 36 |
| 6 | u8 | `bandwidth_mhz`: 0 = not checked | 20 |
| 7 | u8 | reserved | 0 |
| 8 | u32 | `sample_period_us` | 10000 |
| 12 | u32 | `gap_us` | 50000 |
| 16 | u16 | `trim_samples` | 100 |
| 18 | u16 | reserved | 0 |
| 20 | u16[`C`] | `subcarrier`: amplitude indices, each `< csi_len / 2`; from the model card's `subcarriers` | |

The receiver restricts its Wi-Fi band to `wifi_band` before connecting. A dual-band
router then cannot move it to a band the model was never trained on. A different
`wifi_channel` or `bandwidth_mhz` only raises a warning flag in the heartbeat.

### `FILTER` (4)

| Offset | Type | Field | Default export |
|---:|---|---|---|
| 0 | u8 | `hampel_half_window` `h` (0 = off, ≤ 7) | 3 |
| 1 | u8 | `sos_sections` `S` (1–8) | 4 |
| 2 | u16 | reserved | 0 |
| 4 | f32 | `hampel_sigmas` | 3.0 |
| 8 | f32 | `hampel_min_scale` | 1.0 |
| 12 | f32[`S`][6] | `sos`: rows `b0 b1 b2 a0 a1 a2`, with `a0 = 1` | `butter(4, [0.5, 20], fs=100)` |
| 12 + 24`S` | f32[`S`][2] | `zi`: `sosfilt_zi(sos)` | |

### `NETWORK` (5)

Fixed part:

| Offset | Type | Field | Default export |
|---:|---|---|---|
| 0 | u8 | `arch`: 1 = `cnn_gru` | 1 |
| 1 | u8 | `layer_count` `L`: front-end layers, including the 1×1 mix layer (1–4) | 3 |
| 2 | u8 | `gate_frac_bits`: must be 12 in version 1 | 12 |
| 3 | u8 | reserved | 0 |
| 4 | u16 | `gru_hidden` `H` (1–64) | 48 |
| 6 | u16 | `window_steps` `T` (1–128) | 100 |
| 8 | u16 | `hop_steps` (≥ 1) | 6 |
| 10 | u16 | reserved | 0 |
| 12 | f32 | `input_scale`: network input = `q · input_scale` | calibrated |
| 16 | `L` × 8 B | layer descriptors | |

Layer descriptor:

| Offset | Type | Field |
|---:|---|---|
| 0 | u16 | `out_channels` (1–64) |
| 2 | u8 | `kernel` (1–15) |
| 3 | u8 | `stride` (1–4) |
| 4 | u8 | `activation`: 0 none, 1 ReLU |
| 5 | u8[3] | reserved |

The tensors follow the descriptors, in the order below. Each tensor starts at a
multiple of 4 counted from the start of the section payload; int8 and u8 arrays are
zero-padded. The dimensions fix every size, so the parser computes all offsets and
rejects a section whose length does not match.

For each front-end layer `ℓ` (input channels `in` = `C` for layer 0, otherwise the
previous layer's `out_channels`):

| Tensor | Type | Shape |
|---|---|---|
| `weight` | int8 | `[out][kernel][in]`: PyTorch's `Conv1d` weight transposed, so each output is one contiguous dot product with the layer's last `kernel` inputs |
| `bias` | int32 | `[out]`, in accumulator units |
| `multiplier` | int32 | `[out]` |
| `shift` | u8 | `[out]` |
| `output_scale` | f32 | scalar: layer output = `q · output_scale` |

Then the GRU, with input size `I` = the last front-end layer's `out_channels`, and rows
in PyTorch order (reset `r`, update `z`, new `n`):

| Tensor | Type | Shape |
|---|---|---|
| `w_ih` | int8 | `[3H][I]` |
| `b_ih` | int32 | `[3H]` |
| `m_ih` | int32 | `[3H]` |
| `s_ih` | u8 | `[3H]` |
| `w_hh` | int8 | `[3H][H]` |
| `b_hh` | int32 | `[3H]` |
| `m_hh` | int32 | `[3H]` |
| `s_hh` | u8 | `[3H]` |

Then the output layer:

| Tensor | Type | Shape |
|---|---|---|
| `w_out` | int8 | `[H]` |
| `w_out_scale` | f32 | scalar |
| `out_bias` | f32 | scalar |

### `NETWORK_F32` (7, optional)

The same network in float32, with the normalization and BatchNorm folded in exactly as
for `NETWORK`. The firmware's float engine runs it, for two purposes:
- the host tests use it to check the signal path and the streaming without quantization
  noise;
- on the receiver, it measures what float inference costs on a chip without an FPU.

Production packages leave it out. It adds about 4 bytes per weight; the exporter writes
it with `--float-reference`.

The section reuses `NETWORK`'s dimensions and holds only f32 arrays, in this order:

| Tensor | Shape |
|---|---|
| For each front-end layer: `weight` | `[out][kernel][in]` |
| For each front-end layer: `bias` | `[out]` |
| `w_ih`, `b_ih` | `[3H][I]`, `[3H]` |
| `w_hh`, `b_hh` | `[3H][H]`, `[3H]` |
| `w_out`, `out_bias` | `[H]`, scalar |

Float engine: `sigmoid(x) = 1 / (1 + e^−x)`, `tanh`, and PyTorch's GRU update
`h = (1 − z) · n + z · h`.

### `POSTPROCESS` (6)

| Offset | Type | Field | Source in the model card |
|---:|---|---|---|
| 0 | f32 | `threshold_probability` | `threshold` |
| 4 | f32 | `threshold_logit` | `log(p / (1 − p))` |
| 8 | u8 | `votes_needed` | `postprocess.votes_needed` |
| 9 | u8 | `votes_window` (≤ 8) | `postprocess.votes_window` |
| 10 | u16 | reserved | |
| 12 | u32 | `refractory_ms` | `postprocess.refractory_s` |
| 16 | f32 | `gate_threshold` (NaN = gate off) | `gate_threshold` |
| 20 | f32 | `stillness_threshold` (NaN = severity always `unknown`) | `stillness_threshold` |
| 24 | u16 | `energy_window_samples` | `postprocess.gate_window_s` × fs |
| 26 | u16 | `severity_window_samples` | `postprocess.severity_window_s` × fs |
| 28 | u16 | `severity_min_samples` | `postprocess.severity_min_s` × fs |
| 30 | u16 | reserved | |

Energy thresholds are in the units of the filtered signal, the same as
`trailing_variance` over `CaptureData.signal`.

## Quantized arithmetic

These formulas define the network output. The firmware implements them, and the host
tests compile the same C code.

**Symbols**
- A real value `r` is stored as `q` with `r = q · scale` (symmetric, no zero point).
- `sat16(v)` clamps to [−32768, 32767].

**Requantization**
```
requant(acc, m, s) = (acc · m + 2^(s − 1)) >> s     # 64-bit product, arithmetic shift
```
- `s` is in [1, 62].
- The real multiplier is `m · 2^-s`, with `m` in [2^30, 2^31) (or `m = 0` for an all-zero row).

**Network input.** `q = sat16(floor(x / input_scale + 0.5))`, where `x` is the band-pass
output.

**Front-end layer.**
```
acc[o] = bias[o] + Σⱼ Σᵢ weight[o][j][i] · in[t·stride + j][i]    # int32
out[o] = sat16(requant(acc[o], multiplier[o], shift[o]))
```
With ReLU, `out[o] = max(0, out[o])`. The exporter checks every row's worst case,
`|bias| + Σ|weight| · 32768`, so no accumulator can leave int32.

The layer emits an output after its `n`-th input of the segment when `n ≥ kernel` and
`(n − kernel) mod stride = 0`. The output uses the last `kernel` inputs in time order.
This is the unpadded causal convolution of `models.FrontEnd`, so outputs never depend on
the window position (exact streaming).

**GRU.** One window runs `T` steps over the last `T` front-end outputs (the `x` values,
in the last front-end layer's scale), oldest first, starting from `h = 0`. `h` is stored
in Q15. Gate pre-activations are in Q12 (`gate_frac_bits`).
```
gi = requant(b_ih + w_ih · x, m_ih, s_ih)              # Q12, per row
gh = requant(b_hh + w_hh · h, m_hh, s_hh)              # Q12, per row
r  = sigmoid(gi_r + gh_r)                              # Q15
z  = sigmoid(gi_z + gh_z)                              # Q15
n  = tanh(gi_n + ((r · gh_n) >> 15))                   # Q15, 64-bit product
h  = clamp(n + ((z · (h − n)) >> 15), −32767, 32767)   # Q15
```
`requant` saturates to int32, and the sums above are 64-bit, so no step can wrap around.

**Activations.** A fixed 513-entry table:
```
T[i] = round(32767 · tanh((i − 256) / 32))     # i = 0..512, inputs −8..8

tanh(x):    u = clamp(x, −32768, 32767) + 32768
            i = u >> 7,  f = u & 127
            return T[i] + (((T[i+1] − T[i]) · f + 64) >> 7)

sigmoid(x): (32768 + tanh(x >> 1)) >> 1        # Q15, in [0, 32767]
```
The table is a constant in the C source. Host and device therefore produce identical
results, without depending on either platform's `tanhf`.

**Output.**
```
logit = (Σⱼ w_out[j] · h[j]) · w_out_scale / 32768 + out_bias    # float32
```
A window votes for a fall when `logit ≥ threshold_logit`. Comparing logits avoids an
`exp` per window. The probability `1 / (1 + e^−logit)` is computed only for reports.

### How the exporter quantizes

- **Folding.** The input normalization (`FrontEnd.mean` and `FrontEnd.std`) is folded into
  layer 0. Each `BatchNorm1d` is folded into the convolution before it.
- **Weights.** Symmetric int8, one scale per output row: `scale = max|row| / 127`. The
  output layer uses one scale for the whole vector.
- **Activations.**
  - `input_scale` and every `output_scale` come from calibration: the largest absolute
    activation over the run's training windows, times a 1.25 headroom, divided by 32767.
  - Int16 leaves enough resolution even with this headroom.
- **Multipliers.**
  - Each real multiplier `M` (for example `input_scale · weight_scale[o] / output_scale`)
    becomes `m = round(M · 2^(30 − e))`, `s = 30 − e`, with `e = floor(log2 M)`.
  - If the rounding gives `m = 2^31`, the exporter halves `m` and adds 1 to `e`.
  - Values of `M` outside (2^-32, 2^29] are rejected.
- **Report.** The exporter compares the quantized logits with the float model on the
  calibration windows and stores the error statistics in `METADATA`. With `--evaluate`, it
  also stores the event-level recall and false alarms of both networks.
- **Reference implementation.** `ml_pipeline/training/quantize.py` holds the folding, the
  quantization, and a numpy version of this arithmetic. The tests check that numpy version
  bit for bit against the C engine.

### Exporter commands

```powershell
python -m ml_pipeline.training.export build <run> [--output PATH] [--model-id ID] [--float-reference] [--evaluate]
python -m ml_pipeline.training.export inspect <package.wsm>
```

`<run>` is a run directory, a run id under `models/runs`, or a name under `models/registry`.
The package goes to `<run>/model.wsm` unless `--output` is given. To change the model
embedded in the firmware, write it to `firmware/components/detector_app/model/default_model.wsm`.

## Validation rules

The model store checks, in this order:

1. The size is between 32 + 32 bytes and the `model` partition size (256 KB), and equals
   `total_size`.
2. The SHA-256 trailer matches. For packages received over provisioning, it must also
   match the hash announced in `UPLOAD_BEGIN`.
3. `magic`, `format_version == 1` and `header_size == 32`.
4. Sections:
   - every section lies inside the file;
   - required sections are present exactly once;
   - each payload has exactly the size its dimensions imply.
5. Limits:
   - the limits in the tables above, `gate_frac_bits == 12`, and every shift in [1, 62];
   - `1 ≤ votes_needed ≤ votes_window ≤ 8`, `energy_window_samples ≥ 1`;
   - `layer_count` and every descriptor within range.
6. The working memory the network needs (front-end rings, feature ring, GRU state) fits
   the firmware's static inference arena. The firmware also computes the arena size at
   load time.

At run time, a CSI length different from `csi_len` means the frame is ignored. If no
frame has the right length for a while, the heartbeat reports `model_incompatible`.

## Versioning

- **Optional sections** can be added without changing `format_version`.
- **Any change to an existing section's layout** or to the arithmetic above requires a
  new `format_version`. The firmware rejects versions it does not know.
- **A new network architecture** gets a new `arch` value. Firmware without it rejects the
  package and keeps running its current model.
