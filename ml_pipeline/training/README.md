# Fall-detection training

Host-side training and evaluation of the fall detector. The models are:

- `cnn_gru` (main model): a causal 1D-CNN followed by a GRU.
- `baseline`: gradient-boosted trees on hand-made window features.
- `cnn_tcn` (optional comparison): the same front end with a dilated temporal convolutional network instead of the GRU.

Every model uses the same cache, windows, splits and event-level evaluation, so results compare like for like.

## Quick start: train the model

> **One command trains the model:**
>
> ```powershell
> python -m ml_pipeline.training.train --model cnn_gru
> ```
>
> It builds or refreshes the dataset cache, runs cross-validation, trains the final model, saves it to `models/runs/<run_id>/` and writes the report to `docs/generated/training/<run_id>.md`.

**Recommended:** train the baseline first, then the network, and compare them in one table:

```powershell
python -m ml_pipeline.training.train --model baseline
python -m ml_pipeline.training.train --model cnn_gru
python -m ml_pipeline.training.evaluate summary      # docs/generated/training/summary.md
```

Before training you need:
- the training dependencies installed (see [Install](#install));
- captures in `dataset/raw/<label>/`, with falls marked with F9.

`python -m ml_pipeline.training.dataset build` is optional: it shows the dataset summary (captures per label, marker offsets, excluded captures) before you train.

## Install

Training needs PyTorch and scikit-learn on top of the capture requirements. PyTorch with CUDA comes from the PyTorch package index; PyPI only has CPU builds for Windows.

```powershell
python -m pip install torch --index-url https://download.pytorch.org/whl/cu130
python -m pip install -r ml_pipeline\requirements-training.txt
```

The tests for the network and the baseline skip themselves when these packages are missing.

## Commands

Run all commands from the project root.

```powershell
# 1. Build or refresh the cache: parses each CSV once, then reuses it
python -m ml_pipeline.training.dataset build [--band movement|wideband] [--normalization none|trailing_rms]

# 2. Baseline first, then the network, with the same split
python -m ml_pipeline.training.train --model baseline --split capture
python -m ml_pipeline.training.train --model cnn_gru --split capture [--seeds 0 1 2]

# Comparisons
python -m ml_pipeline.training.train --model cnn_gru --band wideband
python -m ml_pipeline.training.train --model cnn_gru --window-s 3
python -m ml_pipeline.training.train --model cnn_gru --normalization trailing_rms
python -m ml_pipeline.training.train --model cnn_tcn
python -m ml_pipeline.training.train --model cnn_gru --gate        # run the network only when motion is detected
python -m ml_pipeline.training.train --model cnn_gru --amp --time-stretch 0.1
python -m ml_pipeline.training.train --model cnn_gru --gain-sigma 0.7 [--noise-fraction 0.2]   # hide each window's overall level
python -m ml_pipeline.training.train --model cnn_gru --mining-every 0   # without hard-negative mining
python -m ml_pipeline.training.train --model cnn_gru --ema-epochs 0     # without the weight average
python -m ml_pipeline.training.train --model cnn_gru --seeds 0 1 2 --distill [--distill-weight 0.7]   # students of the seed ensemble

# Alarm threshold (default: the highest threshold reaching 95 % fall recall on validation)
python -m ml_pipeline.training.train --model cnn_gru --target-recall 0.9
python -m ml_pipeline.training.train --model cnn_gru --threshold 0.8   # fixed in every fold and in the final model

# Leave whole labels out of training and evaluation (recorded in the model card and the report)
python -m ml_pipeline.training.train --model cnn_gru --exclude-labels fall_recovered

# Generalization across rooms (needs at least 2 rooms in session metadata)
python -m ml_pipeline.training.train --model cnn_gru --split room

# Sanity check: train and test on the same captures; should reach about 100 %
python -m ml_pipeline.training.train --model cnn_gru --split self

# Room fine-tuning: retrain only the GRU and output layer on one room's captures
python -m ml_pipeline.training.train --init-from <run_id> --freeze-front --rooms kitchen

# Inspect results
python -m ml_pipeline.training.evaluate replay <run_id> dataset\raw\fall_forward\<capture>.csv
python -m ml_pipeline.training.evaluate summary
.\run_training_comparison.ps1 [-Rooms r1,r2] [-RoomSplit] [-DryRun] [-Seeds 0,1,2,3,4]   # the standard comparison runs one after another, then the summary (default rooms: room_hugo, academy_3, kitchen_mateus, room_rodrigo)
.\run_room_split.ps1 [-Rooms r1,r2] [-Seeds 0,1,2] [-Distill] [-DryRun]   # train on all rooms but one, test on that one, for each room
.\run_augmentation_comparison.ps1 [-Rooms r1,r2] [-Seeds 0,1,2] [-Repeats 2] [-DryRun]   # default augmentation vs wider gain vs wider gain + noise
python -m ml_pipeline.training.registry list
python -m ml_pipeline.training.registry promote <run_id> --name global_v1
```

## Export to the receiver

The receiver runs a quantized copy of a `cnn_gru` run, shipped as a model package
([format](../../docs/model_package.md)):

```powershell
python -m ml_pipeline.training.export build <run_id> [--evaluate] [--float-reference] [--threshold P] [--output PATH]
python -m ml_pipeline.training.export inspect models\runs\<run_id>\model.wsm
```

- **Catalog.** The package metadata also gets a `catalog` block: per training room, its captures and setups, a fingerprint of
  the capture list, and the cross-validation results on that room's captures at the package's threshold (from the run's
  report). The backend uses it to choose a model by the size of a room ([format](../../docs/model_package.md#metadata-2)).
  `python tools/publish_models.py` exports and publishes the newest training round (the runs of the newest training
  code), and `--remove-old` takes older rounds off the app.

- **Threshold.** The package uses the run's trained threshold unless `--threshold` replaces it. Pick the value from the run report's operating-point table. The metadata keeps both `threshold` (in the package) and `trained_threshold`.

- **What `build` does:**
  - folds the input normalization and the BatchNorm layers into the convolutions;
  - checks the folded network against PyTorch;
  - calibrates the int16 activation ranges on the run's training captures;
  - quantizes the weights to int8;
  - writes `<run>/model.wsm`.
- **Report.** The package metadata records the logit error of the integer network
  against the float one, and the share of windows where both take the same decision.
  `--evaluate` adds recall and false alarms per hour for both networks, measured on every
  capture with the final model.
- **Bit-exact reference.** `quantize.py` holds a numpy copy of the firmware's integer
  arithmetic. `tests/test_firmware_inference.py` checks it bit for bit against the C
  engine in `firmware/components/fall_inference/`. The same tests compare the C signal path,
  networks, alarms and severity with this package's Python code.
- **Not exportable:** baseline runs and `--normalization trailing_rms` runs.

## Outputs

| Path | Content |
|---|---|
| `dataset/cache/parsed/` | Raw amplitudes for all subcarriers, parsed once per CSV and reused across configurations (gitignored). |
| `dataset/cache/<config>-<mask>/` | Processed float16 signals plus `index.json` (gitignored). |
| `models/runs/<run_id>/` | `model.pt` (network) or `model.pkl` (baseline), plus `model_card.json`. Committed since 2026-12-03, except `comparison_logs/` and each run's `replay_cache/`. |
| `models/registry/<name>/` | Promoted runs. These are committed; selecting a model per room will later read from here. |
| `docs/generated/training/` | One `<run_id>.md` and `.json` report per run, plus `summary.md` and `replays/`. |

The model card records:
- the dataset, window, model, training and post-processing configurations
- the original indices of the subcarriers kept by the global mask
- the normalization statistics
- the threshold and the gate (stillness) threshold
- every training capture, with its SHA-1 and room
- the cross-validation results
- library versions and the git commit

## Data and labels

- **Labels** come from `dataset/labels.md`.
  - Names under `# Events` need F9 markers.
  - Names under `# Continuous states` label the whole capture.
  - Every `fall_*` event, **including `fall_recovered`**, counts as a fall. Stillness after a fall only raises the severity to `no_recovery`; it never suppresses an alarm.
- **Aligning markers:** F9 is meant to be pressed during the fall, but human timing can be late or early. The event time is the peak of motion energy in [marker − 2 s, marker + 3 s] (`DatasetConfig.marker_before_s` / `marker_after_s`). A press more than 2 s after the fall therefore misses its peak. Each dataset summary reports the spread of marker offsets; a negative offset means the press came before the detected peak.
- **Window labels** (4 s windows, 0.24 s hop):
  - Positive: the fall falls in [start + 0.5 s, end − 1 s].
  - Ignored: windows that contain the fall only partly, windows that end less than 1.5 s before it (`WindowConfig.ignore_before_fall_s`), and windows that start less than 1 s after it (`ignore_after_fall_s`). The event time is the impact peak, so the descent before it and the end of the fall after it may still be inside those windows. An alarm at the end of any of them detects the fall (see *Matching*).
  - Everything else is negative.
  - Negatives that contain a non-fall event, such as `sit_abrupt`, are drawn 3× more often in training.
- **Hard-negative mining (networks):** markers only exist for events, so a fall-like moment inside a continuous state (bending over a sofa during `walking`) is an ordinary negative, one window among thousands. Every 2 epochs (`--mining-every`, 0 disables it), the model scores the negatives of its training captures that contain no fall: continuous states and non-fall events, which cause most false alarms. The hardest 2 % with p(fall) ≥ 0.5 are then drawn 5× more often until the next pass (`TrainConfig.mining_*`). A pass takes about a second on the GPU. Fall captures are left out (`mining_fall_captures`) because their hardest negatives were always the first windows after the ignored zone, which still hold the end of the fall. Labels never change: a mined window is still a non-fall, so a fall with a missing or misaligned marker would be pushed down. The report lists the mined moments so these can be found.
- **Weight average (networks):** the model that is validated, used for mining and kept is an exponential moving average of the weights over about 2 epochs (`--ema-epochs`, 0 disables it; until that many steps have passed it is the plain mean of all steps). It smooths out where in the noisy training a run happens to stop, at no cost on the receiver: it is still one network with the same weights format.
- **Distillation (networks, `--distill`):** averaging the seed models of a fold (the seed ensemble) detects about 10 pp more falls at the same false-alarm rate than any one of them (2026-11-29), but the receiver runs one network. With `--distill`, each fold's seed models become teachers. One student per seed (seed + 1000, same architecture, its own validation split) is then trained with the target `(1 - w) × label + w × mean teacher probability`, where `w` is `--distill-weight` (default 0.7).
  - The teachers score the same augmented batch the student sees, so their target fits time-stretched windows too.
  - The final model is a student of teachers trained on every selected capture. Its model card's cross-validation results are the students' results.
  - The report adds a *Distilled students* section, the students' rows in the folds table, and a *(distilled)* row in `summary.md`.
  - Cost: about twice the cross-validation time, and N + 1 networks for the final model. The receiver still runs one network.
  - The student's validation captures were seen by the other teachers, so its early stopping is slightly optimistic. Its test captures were seen by no model.
- **Augmentation (networks):** every training batch gets fresh random variations; validation, test and replay use the original data (`augment.py`, `AugmentConfig`). Each window is scaled by a log-normal gain (sigma `--gain-sigma`, default 0.2) times a smaller one per subcarrier (sigma 0.15), gets Gaussian noise relative to its own RMS (`--noise-fraction`, default 0.05), loses up to 10 % of its subcarriers, and is optionally time-stretched (`--time-stretch`). A gain changes a window's overall level but not the contrast between a fall and the quiet part around it; added noise lowers that contrast, most in strong windows.
  - Why wider gain and noise exist (2026-12-05): fall strength depends on the exact board placement. Moving the room_hugo emitter by about 4 cm (0.7 wavelengths at 5.18 GHz) changed its falls from about 49× to about 4× their capture's median. With strong falls from one placement only, a model can learn "strong window = fall". `--gain-sigma 0.7` (about ¼× to 4×) hides the overall level, and a larger `--noise-fraction` makes strong falls look more like weak ones. `run_augmentation_comparison.ps1` compares both with the defaults. Neither can make a weak fall more visible: a fall barely above the noise stays so on the receiver.
- **Global subcarrier mask:** the intersection of the non-null subcarriers across all captures, so a given column means the same subcarrier everywhere. Processed CSVs from `preprocessing/` renumber subcarriers per capture; the training path does not use them.
- **All timestamp segments are kept** (preprocessing keeps only the longest). Each one is interpolated onto a uniform 100 Hz grid, filtered with the causal band-pass, and has its first second dropped (filter start-up).
- **Event recordings:** aim for about 20 s captures recorded with `--segment-plan`, for example 5 s standing, then the event marked with F9, then 10 s afterwards. Then every event has context on both sides. Captures shorter than one window are reported and not evaluated.

## Evaluation

- **Folds:**
  - `capture`: stratified k-fold over captures. Falls are spread evenly first; captures without falls (states, confounders) are then spread by duration, so every fold measures false alarms.
  - `room`: leave one room out.

  A capture never appears in both training and test. Random window splits would leak information between overlapping windows.
- **Threshold:** inside each fold, the threshold is the highest value that reaches `--target-recall` (default 95 %) event recall on held-out validation captures. `--threshold` fixes it instead.
  - With about 18 validation falls per fold, 95 % means all of them, so the hardest validation fall sets the threshold.
  - The network's p(fall) is a score, not a calibrated probability: batches hold 25 % falls and label smoothing caps targets at 0.975. The operating-point column *Alarms that were falls* shows what a threshold means in practice, for this dataset's mix of falls and activity.
- **Alarms:** an alarm needs 2 of 3 consecutive hops above the threshold, and is followed by a 10 s refractory period.
- **Matching:** an alarm detects a fall when it fires between 1.5 s before the event (`PostprocessConfig.match_before_s`, the descent) and 1 s after the last window that contains it. Any other alarm is a false alarm, and its refractory period can block a fall that follows it. Until 2026-11-28 the margin before the event was 0.5 s and those windows were negatives; until 2026-11-29 the windows starting just after the event were negatives too, and mining ran every 5 epochs over every capture. Runs without the weight average are from before 2026-11-29 too. Older runs are not comparable.
- **Metrics:**
  - fall recall per event, broken down by fall type
  - false alarms per hour on continuous-state captures
  - false alarms per hard-negative event type
  - detection latency
  - window PR-AUC and F1 (secondary)
  - severity counts
  - operating points: pooled fall recall, false alarms per hour, false alarms per non-fall event and the share of alarms that were falls, at fixed thresholds from 0.02 to 0.95, to choose a threshold without retraining
  - seed spread (runs with several `--seeds`): how much the models of one fold disagree, as the standard deviation across seeds of fall recall, false alarms per hour and window AP, averaged over folds. It measures how repeatable training is; the summary shows it for older reports too
  - seed ensemble (runs with several `--seeds`): the same table with each fold scored by the mean probability of its seed models, to measure whether running several networks together would help
  - distilled students (`--distill`): pooled results, seed spread and operating points of the students, each a single network like the seed models, to compare with both
  - operating points by room (runs over several rooms): the same tables split by the room of each test capture, to compare a general model with a single-room model on that room
  - the captures with the most false alarms, and when each alarm fired. Times are in seconds since the capture start, on the same axis as the visualization figures and `evaluate replay`. The movement that caused an alarm lies about 1–3.5 s before it, because an alarm fires at the end of its window. Every fold's list is in the JSON report (`false_alarms_by_capture`)
  - the hardest training negatives: the moments each fold model's last mining pass boosted, on the same time axis. In runs that also mined fall captures, a fall among them means a missing or misaligned marker. The JSON keeps each model's 100 strongest moments (`training.hard_negatives`)
- **False alarms per hour** count only continuous-state captures: unmatched alarms divided by their hours. With several seeds, each test capture is replayed once per seed; the report shows its real length and the sum.
- **Network reports also include:**
  - the parameter count
  - multiply-accumulates per window
  - CPU latency per hop
  - training throughput in windows per second

## Design notes

- **Exact streaming:** the front end uses unpadded causal convolutions (receptive field 15, stride 4, plus an 11-sample margin per window). Its features for any stride-aligned window equal a slice of the features computed once over the whole segment. Replay and validation therefore run the convolutions once per segment and only the GRU per hop (`models.stream_logits`). A test checks the result against a full forward pass for every window.
- **Data on the training device:** the whole cache sits on the device as one float16 tensor. Batches are gathered by indexing, with no DataLoader workers (which start slowly on Windows) and no copies from the host each epoch.
- **Size:** the default CnnGru has about 21.6k parameters (about 22 KB at int8) and costs about 2.7 M multiply-accumulates per 4 s window.
- **Motion gate (`--gate`):**
  - Its threshold keeps 99 % of the positive training windows (× 0.5 margin).
  - Reports show the share of time the network would run and any falls lost to the gate.
  - This is the host prototype of wake-on-motion.
- **Band presets:**
  - `movement` (0.5–20 Hz) matches `preprocessing/config.py`.
  - `wideband` (0.3–45 Hz) keeps faster fall dynamics: a body moving at 2–3 m/s modulates 5 GHz CSI amplitude well above 20 Hz.
  - Neither preset keeps breathing (about 0.1–0.5 Hz); breathing detection would need its own preset.
