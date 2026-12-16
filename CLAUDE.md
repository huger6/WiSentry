# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project goals and status

WiSentry is a research project: **fall detection from Wi-Fi CSI (Channel State Information) captured by an ESP32-C5**. The aim is to study the problem and reach a model that performs at least reasonably well, not to ship a polished product. Reproducible datasets, documented findings and measured trade-offs matter as much as the final accuracy.

| Goal | Priority | Status |
|---|---|---|
| Fall detection from CSI | Primary | Capture, protocol, preprocessing and visualization are done. The training stack in `ml_pipeline/training/` (feature baseline, CnnGru, optional CnnTcn, event-level evaluation, model registry) is implemented and has been trained on the current captures. On 2026-11-28 the fall markers were corrected and 16 unlearnable fall captures were deleted (`dataset/rerecord_falls_2026-11-28.md`), leaving two rooms and 98 falls (49 per room). On 2026-12-01 falls from a chair went out of scope: their captures were deleted, together with every training run and report up to then, so the results below come from deleted runs and must be measured again on the new dataset. `--split self` reaches 100 % with no false alarms, so the pipeline has no gross bug. In cross-validation, `cnn_gru --time-stretch 0.2` reaches 64 % event recall at 29 false alarms per hour (threshold 0.8); the baseline reaches 63 % at 26 (threshold 0.7). Seeds disagree widely at a fixed threshold. Averaging the three seed models (the reports' seed ensemble) gives 76 % at 30 or 72 % at 20 (thresholds 0.5 / 0.6), but the receiver still runs a single network. `cnn_gru` still overfits (training loss near the label-smoothing floor within 10–20 epochs), and the `wideband` band was worse. About a quarter of the missed falls are blocked by an earlier alarm. Half of those fire within 1.5 s before the aligned peak, probably on the fall itself but outside the 0.5 s match margin. The other half fire on the getting-into-position movement at the start of the capture. Since then the match margin is 1.5 s, and windows ending less than 1.5 s before a fall are ignored instead of counted as negatives. Retrained on 2026-11-29 without mining, a single `cnn_gru` reaches 73 % at 32 false alarms per hour (threshold 0.8) and the baseline 71 % at 28 (threshold 0.7). Window AP did not change, so most of the gain comes from counting alarms during the descent. Hard-negative mining (`--mining-every`, every 5 epochs) is meant for fall-like moments inside continuous states, such as bending to pet the cat while walking. At the same false-alarm rate it lowered single-model recall by about 6 pp overall and 12 pp in room_hugo. Its most consistently mined windows start right at the impact, 4.0–4.3 s after the event: they hold the end of the fall but are labelled negative, and were drawn 5× more often. Most models also stop at epoch 5–6, so the first pass came late. GPU training is not deterministic: two runs of one configuration differ by up to 50 pp in a single fold, so single-run differences under about 6 pp are noise. Since 2026-11-29, windows starting less than 1 s after a fall are ignored too, and mining runs every 2 epochs. `run_training_comparison.ps1` runs the standard comparison runs one after another. In its first run (2026-11-29, runs 123741–151437), mining and no mining were within run-to-run noise: two identical general `cnn_gru` runs with mining gave 66 % at 19 and at 28 false alarms per hour (threshold 0.8), against 68 % at 26 without. The windows mined in fall captures moved from +4 s to +5 s after the impact, the first negative window after the ignored zone, and were still about half of all mined moments. In room_hugo the general model then beat the room_hugo-only model (64 % at 13 against 52 % at 14, threshold 0.9); in academy_3 the academy-only model still had half the false alarms at the same recall. Since then, mining scores only captures without a fall (continuous states and non-fall events, which give most false alarms), and validation, mining and the saved model use a moving average of the weights over 2 epochs (`--ema-epochs`), to reduce the run-to-run noise without running more networks on the receiver. Reports show the seed spread: how much models of one fold disagree. In the second script run (2026-11-29, runs 172742–183803), the weight average cut the false-alarm seed spread 2–3× (general model 11 → 4–5 per hour) and raised window AP by about 0.05 (general 0.50 → 0.56; same configuration with and without it). Single-model recall at up to 20 false alarms per hour rose from 61–66 % to 67–70 %, but the recall spread stayed near 0.08, which is about 1.6 falls in a 20-fall fold. Averaged models give lower probabilities, so the 0.8 threshold now sits at 13–19 false alarms per hour. Mining on fall-free captures now picks random, walking and chores moments; it acts mostly in epochs 2–10, and its effect is within noise. The seed ensemble reaches 79 % at up to 20 false alarms per hour (threshold 0.5), about 10 pp above a single model. To bring that to the receiver's single network, `train --distill` trains one student per seed and fold on the mean probability of the fold's seed models, computed on the same augmented batch. The final model is then a student. In its first run (2026-11-29, run 233947, 57 min), the students took about 70 % of the ensemble's window-AP gain (teachers 0.57, students 0.61, ensemble 0.63) and halved the seed spread. Event recall at a given false-alarm rate barely moved: 71 % against 70 % for the teachers at up to 20 per hour, while the ensemble reached 79 %. In academy_3 the students match the ensemble; the remaining gap is in room_hugo. The students copy the ensemble's lower probabilities, so their useful thresholds are 0.5–0.6. The run also exposed a schedule problem. The OneCycle learning rate peaks at 30 % of `--epochs` (epoch 18 of 60), but the teachers peak at epoch ~10 while it is still rising, then lose 0.11 validation AP within 10 epochs, so they never reach the low-rate phase. Students train longer (best epoch 31 on average), but only 3 of 15 reached epoch 60, so the mean validation curve mixed different models at each epoch. In the 2026-12-03 distilled run, the 4 students (of 15) that reached epoch 60 did improve (0.80 at epoch 20, 0.86 at 60), but about half of the rise in the mean came from the other models having stopped. In academy_3 the general model now matches the academy-only model (68 % at 9 against 65 % at 10 false alarms per hour, threshold 0.8). In room_hugo random and walking still give about 60 % of the false alarms. The earlier per-room runs, on the same test captures: in room_hugo the general model ties a room_hugo-only model (67 % at 23 against 69 % at 23, threshold 0.8), and its ensemble does better (78 % at 18 against 74 % at 26, threshold 0.6). In academy_3 the academy-only model wins (65 % at 18 against 62 % at 36), because the general model learns room_hugo's walking-like falls and then fires on academy_3 walking (46 against 4 false alarms per hour). Walking in room_hugo gives about 100 false alarms per hour with either model. Across rooms (`--split room`) it does not generalize (2 % recall). On 2026-12-01 two script runs (2 rooms, then 4) again put mining within run-to-run noise, at the same training time. Mining stays the default, but since 2026-12-02 the script runs each configuration once, with mining; the runs without it were dropped to save time. The first 4-room results on the corrected and extended dataset are from 2026-12-03 (commit 58a3a81, 656 captures, 219 falls, 4.6 h of states; recall interpolated at 10 false alarms per hour): general `cnn_gru` 69–71 % in two identical runs, its seed ensemble 79 %, students 73 % (67–78 % by seed, so the gain over single models is unproven), baseline 41 %. By room, general / students / own-room model: room_hugo 59–61 / 69 / 60, academy_3 70–71 / 67 / 71, kitchen_mateus 61–65 / 67 / 33, room_rodrigo 84–85 / 82 / 77. room_hugo's data did not change since 2026-12-01, where the general model had 46 % and the own-room one 59 %, so the other rooms' data helped it. About half of the false alarms at threshold 0.8 now come from short non-fall events. With more data the single models peak at epoch ~16 and lose 0.05 validation AP in 10 epochs (0.11 before). Cross-room was not measured again. The on-device engine is pure C in `firmware/components/fall_inference/`: streaming signal path, int8/int16 CnnGru, alarms and severity. It reads model packages written by `training/export.py` (`docs/model_package.md`) and is parity-tested on the host against the training code. The `firmware/detector` and `firmware/detector_ble` projects run it on the receiver, with alerts to the backend. Since 2026-12-04 their built-in model is the 4-room student of run 211423 at threshold 0.6 (72 % at 9.5 false alarms per hour in cross-validation; integer and float decisions agree on 100 % of windows). |
| Two-board test setup | Infrastructure | Done. A second ESP32-C5 (`firmware/emitter`) acts as a SoftAP that stands in for a real router/AP. |
| Wake-on-motion | Secondary | Not implemented. The receiver currently pings and captures all the time at about 100 Hz. |
| Power efficiency | Secondary | Not implemented. |
| Mobile app to provision the receiver (send the AP's SSID and password) | Secondary | Implemented on 2026-12-02, not yet run on a board. `firmware/detector_ble` is the detector plus setup over BLE (ESP-IDF protocomm, Security 1 with a per-device label code) and USB: configuration, model and whole-firmware installation (`docs/provisioning.md`). The app (`mobile/lib/screens/setup/`, a step-by-step wizard since 2026-12-04) and `tools/provision.py` are its clients. Images are not signed. The app also registers the receiver in the API, proving the label code, and installs models published there (`docs/backend_api.md`; firmwares only through `tools/provision.py` since 2026-12-05; implemented on 2026-12-02, not yet run end to end). Updates without a phone are only planned (`docs/backend_setup_plan.md`). The board checks are in `docs/firmware-validation.md`. |
| Room-aware dynamic models | Secondary (new idea) | Started; the choice by room size works since 2026-12-12. The user would describe the room in the app (2D plan, where the boards are and their heights), and the system would pick a model trained in similar setups. The room format, its checks and the link geometry exist since 2026-12-03 (`dataset/rooms.json`, [docs/rooms.md](docs/rooms.md)); so do the app screen and its API (2026-12-03, never run on a phone). Since 2026-12-12 every package carries a `catalog` block (training rooms, setups, a fingerprint of each room's captures, and the cross-validation results in each room at its threshold), the database keeps the training rooms and these details (`training_rooms`, `model_details`, `model_rooms`, script `009`), and `POST /v1/models/recommendation` picks, among the current models (trained on the newest captures and with the newest training code, i.e. the git commit, of each of their rooms), the one that did best in the training room whose sides are within 25 % of the room's, or the model trained in most rooms when none is; the app's setup shows it in the model step, and the caregiver installs it there (receivers cannot fetch models by themselves). `tools/publish_models.py` publishes the newest training round (9 `cnn_gru` models of commit 5e95c57 on 2026-12-12; older rounds were removed with `--remove-old`; baselines cannot run on the receiver). Whole setup profiles (link length, heights) are stored but not used in the choice yet. Also in place: model cards record each run's training rooms, `models/registry/` holds promoted models, `train --split room` measures how well models generalize across rooms, and `--init-from <run> --freeze-front --rooms R` fine-tunes a model for one room. |
| Breathing detection after a fall | Optional, only if time allows | Not implemented. Breathing (~0.1–0.5 Hz) falls mostly below the current 0.5 Hz high-pass in `preprocessing/config.py`, so it will need its own band preset. |

### Room metadata today

`dataset/rooms.json` describes each room: size, outline, ceiling, openings, furniture, where people fall, and its **setups**. A setup is one placement of the two boards, with position, height and surface. The format is in [docs/rooms.md](docs/rooms.md) and the coordinates in [docs/room_coordinates.md](docs/room_coordinates.md); `ml_pipeline/shared/rooms.py` checks it and computes the link geometry. `null` means not measured yet, and most values still are.

- A capture's `room` and `setup` session fields name its setup. Captures from before `setup` existed (2026-12-03) are found by their `esp32_position` and `router_position` texts, listed in `recorded_as`.
- `python -m ml_pipeline.rooms check` lists what is missing and captures without a setup; `draw` draws each setup to `docs/generated/figures/rooms/`.
- Training does not read `rooms.json` yet. Choosing a model from it is planned (docs/rooms.md).
- The app measures the room with the camera (ARCore, `MeasureActivity.kt` and `mobile/lib/services/room_scan.dart`) or by hand. Its screen (`mobile/lib/screens/room_page.dart`) sends the same format, with one setup, to `PUT /v1/caregivers/me/devices/{device_id}/room`. The API checks it with `parse_description`, so `backend/` imports `ml_pipeline.shared.rooms`. The options are repeated in `mobile/lib/models/room_description.dart`, and `docs/room_description_example.json` is checked by the Python and the Dart tests: change them together.

The session fields are `room`, `setup`, `esp32_position`, `router_position`, `esp32_router_distance`, `person_position`, `activity` and `notes`. These come from `SESSION_FIELDS` in `serial_collector.py` and are written to `.meta.json`. Who took part is written only in `notes`, for the project statistics: there is no `person_id` field and no split by person.

`_session_context()` drops every `--session-file` key that is not in `SESSION_FIELDS`; extra JSON keys are silently lost.

`.meta.json` files under `dataset/raw/` are tracked in git, through a `.gitignore` exception. The room split reads `room` from them.

## Hardware topology

```
[Emitter ESP32-C5]  SoftAP, 5 GHz only, ch 36 by default
        ^  ICMP echo requests every PING_INTERVAL_MS (10 ms)
        |  echo replies = QoS data frames -> CSI at about 100 Hz
[Receiver ESP32-C5] firmware/detector (datasets + on-device model), firmware/collector (capture only), firmware/detector_ble (setup over BLE/USB), firmware/detector_offline (frozen copy of the 2026-12-02 detector)
        --USB Serial/JTAG, binary protocol v2-->  host PC (Python collector)
```

- **Datasets are recorded with `firmware/detector`, on purpose** (USB collector on, `WISENTRY_USB_COLLECTOR`). Every capture since 2026-11-26 (kitchen_mateus, room_rodrigo, the newer academy_3) has a `wisentry_detector` `firmware_id`. The CSI path is the same `csi_receiver` code as in `firmware/collector`, and the detector's ALARM/SEVERITY and statistics lines end up in the capture's `.log`. `firmware/collector` (capture only, no model) still works for recording.
- Flash and start the emitter before the receiver. The receiver joins the emitter's SSID and channel automatically, so both must use the same SSID and password.
- **Emitter router mode** (`EMITTER_UPLINK_ENABLE`): the emitter also joins a 5 GHz upstream network and forwards the receiver's traffic through NAPT, so alerts reach the backend. Its SoftAP then follows the upstream channel (one radio). On in the tracked `sdkconfig` since 2026-12-03. Without its upstream network the emitter keeps scanning, so its SoftAP is almost never on its channel: the CSI rate drops to about 25 Hz (archived room_rodrigo captures of 2026-12-08) or the receiver does not join at all. Confirmed on 2026-12-10 from the emitter's log (`Upstream WiSentry-Net lost (reason 201); retrying` every 10 s, each attempt scanning all 5 GHz channels): record with `firmware/emitter_offline` unless the upstream network is in range. The emitter's console is UART0 only; to see its log over USB, build with `CONFIG_ESP_CONSOLE_SECONDARY_USB_SERIAL_JTAG=y`. `firmware/emitter_offline` (since 2026-12-09) is a frozen copy of the emitter of commit `5952499`, with router mode off: SoftAP only.
- **Backend.** The API is specified in `docs/backend_api.md`, and a colleague implements it on another branch, so changes to that contract must be agreed with them. `tools/mock_backend.py` implements the device-facing part for tests.
- The collector holds the COM port (default `COM19`). Stop it before running `idf.py flash`.
- The receiver's firmware ID is `<project>/<version>`, for example `wisentry_collector/7551e61-dirty`. The project name is always `wisentry_<folder>`, checked by `tests/test_firmware_layout.py`.
  - The collector prints the ID at START_ACK, stores it as `firmware_id` in `.meta.json`. It no longer warns about the project (removed 2026-12-05).
  - It reads the declared values (ping interval, timeouts and so on) from `firmware/detector/sdkconfig` (`DATASET_FIRMWARE`). After START_ACK it switches to the sdkconfig of the project named in the ID; `--firmware-config` overrides both.
  - That tracked sdkconfig must match what is flashed, or the declared-vs-measured warnings in the metadata are wrong.
  - Captures from before 2026-11-26 carry only the version in `firmware_id`.

## Commands

All commands are PowerShell, run from the repository root unless noted otherwise. The Python venv is `.venv` (Python 3.14). There is no linter or formatter configuration.

```powershell
# Python setup (pytest is used for the tests but is not listed in requirements.txt)
python -m venv .venv; .\.venv\Scripts\Activate.ps1
python -m pip install -r ml_pipeline\requirements.txt pytest

# Training dependencies (torch with CUDA comes from the PyTorch package index)
python -m pip install torch --index-url https://download.pytorch.org/whl/cu130
python -m pip install -r ml_pipeline\requirements-training.txt

# Tests (run from the repo root: they import ml_pipeline.* and read protocol_spec.json and the firmware sources)
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pytest tests/test_protocol.py
.\.venv\Scripts\python.exe -m pytest tests/test_protocol.py::test_decoder_resynchronizes_after_corruption
```

Some tests skip themselves:
- The C tests compile pure-C firmware modules into a shared library and call them with ctypes:
  - the 5 in `tests/test_protocol.py` build `protocol_codec.c` and `session_fsm.c`;
  - those in `tests/test_firmware_inference.py` build `firmware/components/fall_inference/` together with `tests/c/inference_harness.c`;
  - those in `tests/test_uplink.py` build `firmware/components/detector_app/uplink/` and `config_rules.c`, and also exercise `tools/mock_backend.py`;
  - those in `tests/test_provisioning.py` build `firmware/components/provisioning/` together with `tests/c/provisioning_harness.c`, and drive it with the client of `tools/provision.py`;
  - those in `tests/test_firmware_lora_payload.py` build `firmware/components/lora_comms/lora_payload.c`.

  `tests/c_build.py` picks the compiler: `WISENTRY_C_COMPILER`, then `clang`, `gcc` or `mingw32-gcc` on PATH, then MSVC found through vswhere (the Visual Studio Build Tools on this machine). The tests skip only when none of these exists.
- `tests/test_training_models.py` needs `torch` and `tests/test_training_baseline.py` needs `sklearn`. Each skips when its package is missing.
- `tests/conftest.py` provides synthetic in-memory datasets (`small_dataset`, `make_dataset`) for the training tests.

### Firmware

**AI agents (Claude Code or any other) must not compile the firmware or run any ESP-IDF command** (`idf.py` in any form: build, flash, monitor, menuconfig, set-target, clean, fullclean, and so on). The user builds and flashes the firmware. After editing firmware code, stop and ask the user to build, flash and test it. Then work from the output or logs they report back. Running the Python test suite is still allowed, even though its C tests compile firmware sources (`protocol_codec.c`, `session_fsm.c`, `firmware/components/fall_inference/`, `firmware/components/provisioning/`, `firmware/components/detector_app/uplink/`) with a host compiler, because that does not touch ESP-IDF. The commands below are listed for reference only.

ESP-IDF v6.1 is installed at `C:\esp\v6.1\esp-idf`, as configured in `.vscode/settings.json`. The ESP-IDF environment must be active for `idf.py`.

```powershell
cd firmware\collector  # or firmware\detector, firmware\detector_ble, firmware\emitter: one ESP-IDF project each
# never idf.py set-target: the sdkconfig already targets esp32c5, and set-target rebuilds it from sdkconfig.defaults
idf.py build
idf.py flash monitor   # Ctrl+] exits the monitor
idf.py menuconfig      # receivers: "CSI capture configuration" (+ detectors: "WiSentry fall detection", "WiSentry alert transports", "WiSentry backend"; + detector: "WiSentry LoRaWAN radio"; + detector_ble: "WiSentry setup (BLE and USB)"); emitter: "CSI emitter configuration"
```

### Data pipeline

```powershell
python -m ml_pipeline.data_collection.serial_collector --port COM19 --label fall_forward [--duration 60 --start-delay 5 --segment-plan plan.csv --session-file room.json --form]
python -m ml_pipeline.preprocessing.pipeline [--regenerate y]
python -m ml_pipeline.visualization.generate [path\to.csv] [--regenerate y] [--subcarriers variance --count 4]
python -m ml_pipeline.training.check_recording [--last N | --from GEN | <capture.csv>]   # right after recording: fall strength (x capture median), F9 timing as training aligns it, RSSI, rate
python -m ml_pipeline.data_collection.analyze_frames <capture.csv> --log <capture.log> [--stats <capture.stats.csv>]
python -m ml_pipeline.preprocessing.sampling <capture.csv>        # sampling-rate / jitter / gap report
python -m ml_pipeline.data_collection.shift_markers <test N> <seconds> [--dry-run]   # shift a capture's F9 markers (e.g. 14 -1)
python ml_pipeline\preprocessing\check_csv.py <capture.csv> [--remove-anomalies]
python -m ml_pipeline.rooms {check,draw} [--room room_hugo]       # room descriptions: what is missing, pictures
python tools\placement_experiment.py {height,rotation-link,rotation-falls,summary} [--port COM19]   # emitter height/rotation experiment, to dataset/experiments/ (out of training)
python tools\plot_placement_experiment.py [--name room_hugo_placement] [--skip-dataset]   # its figures, to dataset/experiments/<name>/figures/
.\clear_generation.ps1 [N] [-WhatIf]   # delete the latest N capture generations and everything derived from them
python tools\mock_backend.py --token <token> [--port 8080] [--fail 503 --fail-count 3 --retry-after 5]   # local backend for the receiver's uplink
python tools\provision.py --port COM19 {info,status,label,setup,finish,config,model,firmware,factory-reset}   # setup of detector_ble over USB
```

### Training

```powershell
python -m ml_pipeline.training.dataset build [--band movement|wideband] [--normalization none|trailing_rms]
python -m ml_pipeline.training.train --model {baseline,cnn_gru,cnn_tcn} --split {capture,room,self} [--seeds 0 1 2] [--gate] [--window-s 4] [--target-recall 0.95 | --threshold P] [--rooms R ...] [--exclude-labels L ...] [--mining-every N] [--ema-epochs E] [--distill [--distill-weight W]] [--gain-sigma S] [--noise-fraction F]
python -m ml_pipeline.training.train --init-from <run_id> --freeze-front --rooms <room>   # room fine-tuning
python -m ml_pipeline.training.evaluate replay <run_id> <raw capture.csv>     # probability/alarm plot
python -m ml_pipeline.training.evaluate summary                               # docs/generated/training/summary.md
.\run_training_comparison.ps1 [-Rooms r1,r2] [-RoomSplit] [-DryRun] [-Seeds 0,1,2,3,4]   # standard comparison runs (default rooms: room_hugo, academy_3, kitchen_mateus, room_rodrigo), then the summary
.\run_room_split.ps1 [-Rooms r1,r2] [-Seeds 0,1,2] [-Distill] [-DryRun]   # train on all rooms but one, test on that one, for each room
.\run_augmentation_comparison.ps1 [-Rooms r1,r2] [-Seeds 0,1,2] [-Repeats 2] [-DryRun]   # default augmentation vs --gain-sigma 0.7 vs --gain-sigma 0.7 --noise-fraction 0.2
.\run_distilled.ps1 [-Teachers 0,1,2,3,4] [-Threshold 0.7] [-DistillWeight 0.7] [-Patience 30] [-NoExport] [-DryRun]   # distilled cnn_gru (gain 0.7, noise 0.2), then summary and export at the threshold
python -m ml_pipeline.training.registry {list,promote <run_id> --name X}
python -m ml_pipeline.training.export build <run_id> [--evaluate] [--float-reference] [--threshold P] [--output PATH]   # receiver model package
python -m ml_pipeline.training.export inspect <package.wsm>
python tools\publish_models.py [--runs RUN ... | --all] [--remove-old] [--replace] [--export-only]   # export and publish the newest training round with its details (needs WISENTRY_DATABASE_URL)
python tools\plot_paper_figures.py [--run RUN] [--capture <label/capture.csv>]   # paper figures of the method, to docs/paper/figures/
python tools\plot_results_figures.py [--threshold 0.7] [--only thresholds ...]   # paper figures of the results, to docs/paper/figures/results/
python tools\plot_room_maps.py [--room room_hugo] [--no-strength]   # rooms: modelled link map, and RSSI and strength of the falls by day, to docs/paper/figures/rooms/
```

The paper figures are tracked in git. The room maps read the captures, so running the script again after new captures updates them. The other figures read the runs (final, baseline, generalization) and the threshold named in `tools/paper_config.py`: after training the runs again, name them there and run the scripts.

Labels must come from `dataset/labels.md`, which defines discrete events (`fall_*`, `sit_abrupt`, ...) and continuous states (`empty_room`, `walking`, ...). Falls from a chair are out of scope since 2026-12-01: their label and captures were removed, so do not record them or add a label for them. During capture, the global hotkey (F9 by default) writes event markers to `<capture>.events.csv`. `map_buds.ahk` maps the play/pause button on earbuds to F9. The hotkey uses the Windows API; on macOS and Linux (since 2026-12-09) each Enter typed in the collector's own terminal is a marker instead, and Enter pressed during the countdown is discarded. There the collector opens the port with RTS released before DTR: in the other order (what pyserial does), opening the port reset the receiver, so every capture on the Mac started about 4 s after the start beep (fixed 2026-12-10).

## Architecture

### Firmware layout (`firmware/`)

One ESP-IDF project per firmware; the code the receivers share is in components. `firmware/README.md` has the overview.

| Path | What | Uses |
|---|---|---|
| `firmware/collector/` | Capture-only receiver (datasets are recorded with `firmware/detector`): `main/main.c` only starts telemetry → Wi-Fi → CSI capture → pings. Default single-app partitions. | `csi_receiver` (its `CMakeLists.txt` lists only that component dir) |
| `firmware/detector/` | Receiver with the detector: `main/` holds only `main.c`, which also holds a LoRa-only test mode (`WISENTRY_LORA_STANDALONE_TEST`). Custom `partitions.csv`. | `csi_receiver`, `detector_app`, `fall_inference`, `provisioning`, `lora_comms` |
| `firmware/detector_ble/` | The detector plus setup over BLE and USB. Same partitions (checked by a test). Since 2026-12-10 its fallback network is the emitter's (`WIFI_SSID`/`WIFI_PASSWORD`, the same in every receiver, checked by a test), so a new board joins the emitter; setup opens with BOOT (3–5 s) or over USB, and a network stored by setup takes precedence. | same as `detector` without `lora_comms` (excluded in its `CMakeLists.txt`, LoRa off in its `sdkconfig`), plus ESP-IDF `protocomm` and NimBLE |
| `firmware/detector_offline/` | Frozen copy (since 2026-12-09) of the receiver of commit `5952499` (2026-12-02), recorded with before router mode: `firmware/detector` of that commit, with that commit's `csi_receiver` and `fall_inference` copied into its own `components/` (no `EXTRA_COMPONENT_DIRS`, checked by a test), its `sdkconfig` (same capture settings as today's detector) and its default model. Falls appear as ALARM/SEVERITY lines in the capture's `.log`. | its own `components/` |
| `firmware/emitter/` | SoftAP (+ router mode) | ESP-IDF only |
| `firmware/emitter_offline/` | Frozen copy of the emitter of commit `5952499`, with router mode off, for recording without an upstream network | ESP-IDF only |
| `firmware/components/csi_receiver/` | `wifi_connection.c`, `traffic_generator.c`, `diagnostics.c`, `tasks/csi_capture.c`, and the USB protocol (`tasks/telemetry.c`, `host_session.c`, `protocol_codec.c`, `session_fsm.c`). Its `Kconfig.projbuild` is the "CSI capture configuration" menu. | both receivers |
| `firmware/components/fall_inference/` | Pure-C detector | both detectors |
| `firmware/components/detector_app/` | `inference_task.c`, `model_store.c`, `config_store.c`, `alert_transport.c`, `uplink*`, `model/default_model.wsm`. Its `Kconfig.projbuild` holds the "WiSentry fall detection", "WiSentry alert transports" and "WiSentry backend" menus. | both detectors |
| `firmware/components/lora_comms/` | LoRaWAN EU868 ABP uplinks through a Dragino LoRa Bee (SX1276) with RadioLib 8.0.0 (a managed component that the first build downloads into the gitignored `firmware/detector/managed_components/`, pinned by `firmware/detector/dependencies.lock`), and the pure-C 3-byte payload (`lora_payload.c`, `docs/lorawan_test.md`). Its `Kconfig.projbuild` is the "WiSentry LoRaWAN radio" menu. The ABP keys go in the gitignored `lora_secrets.h` (from `lora_secrets.h.example`); without them LoRa stays off. | `detector` |
| `firmware/components/provisioning/` | Pure C: `config_rules.c` (both detectors), `prov_protocol.c` and `button_gesture.c` (setup) | both detectors |

- Shared code changes once, in the component; settings do not: each project has its own `sdkconfig`, so a shared setting (e.g. the ping interval) must be changed in all of them. In an `sdkconfig`, remove the `# default:` line above a value you change by hand, or `idf.py` may reset it.
- A detector's production build (`WISENTRY_USB_COLLECTOR=n`) drops `telemetry.c` and `host_session.c` from `csi_receiver`: its `CMakeLists.txt` checks `CONFIG_WISENTRY_USB_COLLECTOR`, which only the detectors define.
- `telemetry.c` knows nothing about the detector. The detector registers `telemetry_set_frame_observer(inference_feed)` before `telemetry_start`, and the telemetry task hands every frame to it.

### Receiver firmware

`app_main` creates a queue of **pool slot indices**, not packets, and then starts the services in order. Collector: telemetry (USB) → Wi-Fi → CSI capture → traffic generator, and capture runs only during sessions. Detector: fall detector (model load) → telemetry → uplink → Wi-Fi → CSI capture → traffic generator. When a model is loaded, CSI capture stays on outside USB sessions, so the detector always gets frames. With `CONFIG_WISENTRY_USB_COLLECTOR` off (production build), the detector task drains the slot queue itself and logs go to the plain console. That build cannot record datasets.

- **`tasks/csi_capture.c`**: the Wi-Fi CSI callback, which runs about 100 times per second in driver context and must stay cheap: no logging, no locks, no copies through the queue. It applies its steps in this order:
  1. emitter BSSID filter
  2. 802.11 type/subtype filter (`csi_frame_filter.h`; default `0x28` QoS data, which drops beacons)
  3. length filter
  4. optional own-MAC filter
  5. **sequence assignment**
  6. timestamp handling: during the first accepted intervals it measures jitter on both `esp_timer` and the RX hardware clock, then uses whichever is steadier. The 32-bit RX clock is extended to 64 bits starting from the `esp_timer` value, so the switch does not move the timestamps.
  7. copy into a static pool slot (`CONFIG_CSI_POOL_SLOTS`), then enqueue the slot index

  The filters run before step 5 on purpose, so rejected frames do not show up as false sequence gaps or distort the clock comparison.
- **`tasks/telemetry.c`**: the single consumer task. It drains slots, encodes CSI/STAT/LOG frames and writes them to USB Serial/JTAG. It also emits STAT every `TELEMETRY_STATS_PERIOD_MS` and redirects ESP-IDF logging into LOG frames. It owns session state, applying host commands through `session_fsm.c`.
- **`host_session.c`**: reads USB RX, decodes host commands (START/STOP/HEARTBEAT) and hands them to telemetry through a small control queue.
- **`session_fsm.c`**: a **pure** IDLE/RUNNING transition function with no hidden state, so it can be unit-tested from Python. CSI, STAT and LOG are only emitted while RUNNING. A heartbeat timeout or Wi-Fi loss returns the device to IDLE.
- **`protocol_codec.c`**: a pure-C frame codec and stream decoder (CRC-32, bounded resync), also tested from Python.
- **`traffic_generator.c`**: pings the gateway (the emitter) every `PING_INTERVAL_MS`. The replies are the CSI source.
  - It never waits for a reply. ESP-IDF's `esp_ping`, used until 2026-11-26, waited up to `PING_TIMEOUT_MS` for each one, so under Wi-Fi contention it stopped sending. In test339 it sent only ~60 requests/s, although ~93 % of them were answered.
  - A pacing task (`PING_TASK_PRIORITY`, `xTaskDelayUntil`) hands one tick per interval to the lwIP thread. The tick sends with the raw API, and a raw receive callback counts each reply as it arrives.
  - `ping_tracker.c` is the pure-C bookkeeping, host-tested in `tests/test_ping_tracker.py`. A reply within `PING_TIMEOUT_MS` is `ping_ok`; an unanswered or unsent request is `ping_timeout`.
- **`diagnostics.c`**: assembles the 14 STAT counters. It also holds optional frame histograms (`CONFIG_CSI_FRAME_DIAGNOSTICS`), which are compiled out by default.
- **`fall_inference/`** (component): the pure-C fall detector, with no ESP-IDF headers so the host tests can compile it.
  - It covers the package parser, the streaming signal path, the int8/int16 CnnGru (plus a float reference engine), and the alarms and severity.
  - It keeps all state in one arena and never allocates.
  - It is compiled with `-O2` even in debug builds.
- **`inference_task.c`**: the ESP glue for the detector.
  - It loads the model through `model_store.c`, allocates the arena once and runs the detector in its own task (priority 3, below telemetry).
  - With `WISENTRY_USB_COLLECTOR` on, telemetry copies every CSI frame to it through the frame observer (`inference_feed`). In production builds, it reads the pool slots in place.
  - At boot it times the integer and float engines. It logs ALARM/SEVERITY lines, plus statistics every 10 s; these reach the host only as LOG frames during a collector session.
- **`model_store.c`**: picks the uploaded package in the `model` partition (NVS flag `wisentry/model_up`) or the default package. The default comes from `firmware/components/detector_app/model/default_model.wsm`, embedded 4-byte aligned by the generated `default_model.S`. Every package is checked against its SHA-256 trailer (PSA) and then parsed.
- **`config_store.c`**: owns the receiver's NVS configuration (namespace `wisentry`): Wi-Fi, backend URL and token, room, and heartbeat interval.
  - Each field falls back to a Kconfig development value until the receiver is provisioned.
  - It also derives the device ID (`wisentry-<base MAC>`) and keeps the boot counter used in event IDs.
  - The validation rules live in the pure-C `config_rules.c`.
- **`uplink.c`**: delivers events and heartbeats to the backend over HTTPS (certificate bundle, keep-alive while messages are pending).
  - It runs at priority 2, below the detector; a build-time check enforces this.
  - The JSON bodies, status classification, backoff and queue policy are pure C in `uplink/`.
  - A message is written to NVS (`ev0`..`ev15`) only when its first attempt fails.
- **`alert_transport.c`** (`detector_app`): the detector reports alarms and severities here, and all of them go to `uplink.c`. With `WISENTRY_LORA_ENABLE` (on by default) and a running LoRa task, an alarm is also queued as a 3-byte LoRa fall message when the API cannot take it: at once if Wi-Fi is disconnected or the last backend request failed (`uplink_backend_reachable`), otherwise when its first delivery attempt fails (`uplink_set_undelivered_hook`). That covers the internet failing with the router up; severities stay Wi-Fi only. A missing or broken radio only affects LoRa. Only `firmware/detector` calls `alert_transport_start`: `detector_ble` starts the uplink directly and builds without LoRa.
- **`lora_comms/lora_manager.cpp`** (component): its own task (priority 1) starts the SX1276 and the ABP session, retrying every 10 s until the radio answers, then sends the queued payloads as unconfirmed uplinks within the duty-cycle budget. A fall goes out three times, 4 s apart, and a repeat within 20 s is dropped. The session is kept in NVS (namespace `lora`).
- **`wifi_connection.c`**: connects without blocking or aborting, and restricts itself to 5 GHz when the model's band is 5 GHz.
  - After every reconnection, `main.c`'s link callback updates the CSI BSSID filter and the ping target, then notifies the uplink.

### Setup (`firmware/detector_ble`)

- **Detection and setup never run together.** The receiver restarts to change (`restart.c`; the reason is kept in NVS, `setup_req`, for one boot). Setup starts only Wi-Fi for tests, BLE and USB. Detection releases the Bluetooth memory with `esp_bt_mem_release`.
- **One protocol, three implementations.** `provisioning_spec.json` is the source of truth for the setup messages. `prov_protocol.c`/`.h`, `tools/provision.py` and `mobile/lib/services/provisioning_protocol.dart` are checked against it and against `docs/provisioning_golden_vectors.json`. Change them together, with `docs/provisioning.md`.
- `prov_protocol.c` decides what a request means and whether it is allowed; everything that touches hardware is a hook in `setup_service.c`. BLE (`ble_link.c`) and USB (`usb_link.c` in setup and production, `telemetry_set_provision_handler` otherwise) both end there, behind one lock.
- Nothing is saved unless the Wi-Fi test works. Uploads are written in order, resume by SHA-256, and take effect at the next start.
- A new firmware is confirmed after 30 s of running or at a planned restart; otherwise the bootloader rolls back (`CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE`). It must be `wisentry_detector_ble`.
- Wi-Fi must use modem sleep while BLE is on, so setup uses its own `setup_wifi.c` instead of `wifi_connection.c` (which turns power save off).

Firmware style: static RAM, no heap in hot paths, and a trailing `//` comment on almost every variable and field declaration. Follow that style when editing.

### Wire protocol (v2): one spec, three implementations

`protocol_spec.json` is the **source of truth**. Python (`ml_pipeline/data_collection/protocol.py`) loads it at import time. The tests check that the constants in `firmware/components/csi_receiver/protocol_codec.h` match the spec. `docs/protocol_golden_vectors.json` holds complete encoded frames that both the Python and the C codecs must reproduce exactly.

A protocol change must update all of these together:

- `protocol_spec.json`
- `protocol_codec.h` and `protocol_codec.c`
- `protocol.py`
- `docs/protocol.md`
- the golden vectors

Read `docs/protocol.md` for the session semantics: START idempotency, which commands renew the watchdog, and STATUS counters.

### Host pipeline (`ml_pipeline/`)

- **`data_collection/serial_collector.py`** has three stages:
  1. a reader thread that pulls serial chunks
  2. `FrameDecoder` on the main loop, with `HostSession` handling the START → START_ACK handshake, periodic HEARTBEAT and STOP
  3. a disk-writer thread

  When the port disappears, the collector records the gap, reconnects and starts a **new session ID** without truncating the files. It writes:
  - `dataset/raw/<label>/test<gen>_<ts>.csv`, with rows `CSI,timestamp_us,channel,<interleaved int8 IQ...>`
  - `<capture>.events.csv` next to the capture
  - `.stats.csv`, `.log` and `.meta.json` under `dataset/raw/<label>/logs/<stem>/`

  The generation counter is kept in `generation.txt`.
- **`preprocessing/pipeline.py`**: `shared/csi_reader` (keeps the dominant IQ width and fails if there is no unique dominant width) → IQ → amplitude → drop all-null subcarriers → Hampel → causal Butterworth band-pass. The pass band is 0.5–20 Hz. The filter's sampling rate is **estimated per capture** from the device timestamps by `sampling.py`, not taken from config. Output goes to `dataset/processed/<label>/`, plus a report in `docs/generated/processed/`. Processed CSVs **renumber the kept subcarriers from 0**, so subcarrier IDs there are not raw CSI bin numbers. PCA exists (`fit_projector`), but the CLI never fits it.
- **`visualization/`**: six plots per capture (time_series, csi_overview, heatmap, psd, spectrogram, motion_energy), written to `docs/generated/figures/<plot>/<label>/`. Event markers are overlaid from `.events.csv`.
- **`dataset_status.py`**: rebuilds `dataset/status.md` after collection, preprocessing and visualization. Do not hand-edit that file or the processed CSVs; regenerate them instead.
- **`training/`** has its own detail in [ml_pipeline/training/README.md](ml_pipeline/training/README.md). The points that span several files:
  - **Inputs.** It does not use `dataset/processed`. `dataset.py` re-reads the raw CSVs with `read_csi_capture(drop_null=False)` and applies one **global subcarrier mask**, the intersection across all captures. It keeps **every** timestamp segment, interpolates onto a uniform 100 Hz grid, then applies the existing `preprocessing/filters` Hampel filter and causal band-pass.
  - **Cache.**
    - Parsed CSVs go to `dataset/cache/parsed/`.
    - Processed captures go to `dataset/cache/<config>-<mask>/`.
    - Entries are keyed on fingerprints of the CSV, the `.events.csv` and the `.meta.json`, plus `labels.md`. Exclusions are cached too.
  - **Labels** (`labels.py`).
    - Every `fall_*` event is positive, including `fall_recovered`. Stillness after a fall only sets severity to `no_recovery` and never suppresses an alarm.
    - Each F9 marker is aligned to the motion-energy peak in [marker − 2 s, marker + 3 s] (`marker_before_s`, `marker_after_s`).
  - **Windows** are (capture, input start) index pairs: 4 s core plus an 11-sample margin, with the hop a multiple of the model stride (4).
  - **Streaming.** `models.py` uses unpadded causal convolutions, so `stream_logits` computes convolution features once per segment and re-runs only the GRU per hop. A test checks this against windowed inference. Keep that property if the front end changes: no padding, and stride-aligned hop and margin.
  - **Splits** (`splits.py`) never put one capture in both training and test.
  - **Evaluation** (`evaluate.py`) works on events: votes plus a refractory period, then fall recall, false alarms per hour on state captures, latency and severity.
  - **Runs.** Each run goes to `models/runs/<run_id>/` (committed since 2026-12-03, except `comparison_logs/` and `replay_cache/`), with a model card and a report in `docs/generated/training/`. `registry promote` copies a run to `models/registry/`, which is committed.
- **`shared/signal.py`**: the vectorized trailing variance, used by the visualization motion-energy plot and by training (gate, severity, marker alignment).
- **Import boundary, enforced by `tests/test_shared_boundaries.py`**:
  - `data_collection` and `visualization` must not import each other.
  - `training` may import only `shared` and `preprocessing`, and nothing may import `training`.
  - Shared code goes in `ml_pipeline/shared/`.
  - `data_collection/csi_reader.py` is a compatibility re-export of `shared/csi_reader.py`.

### Health checks when reading captures

- `rx` counts every driver callback before any filter, so `rx - ping_ok` stays around 0.9/s because of beacons.
- The post-filter check is `queued - ping_ok`, which should be close to 0. Under contention it can grow: a reply later than `PING_TIMEOUT_MS` still gives CSI but is not `ping_ok`.
- `tx_drops` combines dropped CSI, STAT and LOG frames.
- `docs/firmware-validation.md` lists the hardware measurements that are still pending: USB TX mode comparison, pool sizing and clock selection.

## Conventions

- Docs, code and `dataset/status.md` are written in English.
- Commits follow Conventional Commits (`feat:`, `fix:`, `chore:`, `docs:`, `wip:`). `main` is the PR base.
- Captured data under `dataset/raw` is committed in some commits and cleared in others, for example after corrupted captures. `clear_generation.ps1` is the supported way to remove captures.
- Room names are English since 2026-12-12: `sala_hugo` → `room_hugo`, `sala_rodrigo` → `room_rodrigo`, `cozinha_mateus` → `kitchen_mateus` (and the removed `sala_grande_multiusos` → `room_grande_multiusos` in old reports), in `rooms.json`, every capture's `.meta.json`, folder names, model cards, reports, scripts and docs. Model packages (`.wsm`) exported before that keep the old names in their metadata: they cannot be edited (SHA-256), so `tests/test_backend_devices.py` still expects them in the shipped default model; the backend reads them as today's names (`RENAMED_ROOMS` in `ml_pipeline/shared/rooms.py`). Session files (`--session-file`) on other machines and captures from branches not yet merged must use or get the new names; the collector warns when a capture's room is not in `rooms.json`.
- `dataset/archive/<batch>/` keeps captures that are out of use but not deleted, in the same layout as `dataset/raw/` and with a README per batch. Every tool reads only `dataset/raw/`, so archived captures are out of training. Since 2026-12-05 it holds the 49 room_hugo falls of the old placement (`room_hugo_corner_hifi`), replaced by falls with the emitter lowered.
- `dataset/experiments/<name>/` holds captures recorded to answer one question (README there), in the layout of `dataset/raw/` and with normal labels. No tool reads it for training. The collector writes there with `--data-dir`; capture numbers stay shared with `dataset/raw/`, and logs always go to `logs/<stem>/` next to the CSV (also with `--output`).
- A capture whose files end in `.bak` inside `dataset/raw/` is set aside and read by no tool; removing the suffix brings it back. `shift_markers` also writes `.events.csv.bak` backups next to captures still in use. The room_hugo falls of 2026-12-05 come from two emitter positions 4 cm apart with the same metadata text: `fall_forward` 794–806 are strong (60×), the afternoon ones 811–852 weak (about 4×, like the old placement).
- The markers of the room_rodrigo event captures of 2026-12-10 (test956–962) were not pressed: F9 did not register, so they were placed afterwards on each capture's largest motion peak (lag 0 s; `dataset/data_per_label.md`, Known issues).
- Generated outputs are gitignored and never committed: `dataset/processed/`, `docs/generated/figures/` and `docs/generated/processed/`. The figures of a finished experiment are the exception: they stay in git next to its data, in `dataset/experiments/<name>/figures/`. Regenerate them locally with the preprocessing and visualization CLIs. Training reports in `docs/generated/training/` are still tracked.
