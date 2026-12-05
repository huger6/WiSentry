## Firmware transport and pool validation

The default build uses a 2048-byte buffered USB Serial/JTAG TX ring, which selects the driver's interrupt-driven transmit path. To compare it with the driver's default unbuffered busy-wait path, set `CONFIG_TELEMETRY_INTERRUPT_TX=n`, rebuild, and capture both modes for equal-duration runs at the same fixed ping rate. Compare STAT `tx_drops`, CSI sequence gaps, and host-observed inter-arrival times. The device is not connected in this workspace, so there are no measured driver results yet.

The static pool defaults to 16 slots. Each slot holds 1008 CSI bytes and metadata (about 16.5 KiB total for 16 slots). STAT reports free heap sampled immediately before CSI capture starts; use that value and observed pool-exhaustion counts from the target board to tune `CONFIG_CSI_POOL_SLOTS`. No target-board heap measurement was available while implementing this change, so 16 is a configurable starting capacity rather than a board-measured optimum.

The CSI timestamp source is selected by the device after 63 accepted-packet intervals. STAT reports mean absolute interval error for both clocks and which one was selected. The RX clock is extended to 64 bits starting from the `esp_timer` value at the first accepted packet, so switching to it does not move the timestamps. Firmware before this change started it at the raw 32-bit RX value, which made every capture jump at frame 63: by about −72 ms, or by about −2^32 µs (−71.6 min) once the receiver had been up for more than 71.6 min. Check that the fixed ping generator yields one accepted CSI packet per configured interval before treating the jitter comparison as representative.

## Ping generator under Wi-Fi contention (pending)

Until 2026-11-26 the receiver pinged with ESP-IDF's `esp_ping`. It sends one request, waits up to `PING_TIMEOUT_MS` (30 ms) for the reply, and only then sends the next one. Under contention on the channel, one late reply therefore stopped the whole stream.

Capture `dataset/raw/x/test339` reproduced the 2026-11-25 academy_3 gaps: a laptop on another network ran speedtests on channel 36 next to the boards.

| Period | Requests/s (`ping_ok` + `ping_timeout`) | CSI frames/s |
|---|---:|---:|
| Clean | 102 | 102 |
| Speedtest 1 | 93 (min 45) | 90 |
| Speedtest 2 | 89 (min 36) | 86 |
| Speedtest 3 | 60 (min 36) | 56 |

In the worst episode the air lost about 4 frames/s. The other ~40/s were never requested.

`traffic_generator.c` now sends every `PING_INTERVAL_MS` regardless of replies, and counts the replies in the lwIP thread as they arrive. With a clean channel this gives the same stream as before: one request per interval, with the reply 1–2 ms later. Under contention the expected result is:

- requests stay at about 100/s;
- the gaps shrink to the time the channel is really blocked;
- replies can arrive in clusters after a block.

Pending A/B measurement, on the same setup as test339 with the laptop on channel 36:

- Run 3 speedtests with the old firmware (commit `e034e20`) and 3 with the new one.
- Press F9 at the start and at the end of each speedtest.
- Compare CSI frames per second, gaps above 50 ms, and requests per second from STAT.

## On-device fall detector

The receiver runs the detector in `firmware/components/fall_inference/` on every CSI frame. It logs
two lines every `CONFIG_WISENTRY_INFERENCE_STATS_PERIOD_S` (10 s), plus one line per
alarm and per severity verdict. These are USB LOG frames, so they only reach the host
during a collector session, and the collector writes them to the capture's `.log` file:

```
W (…) inference: stats frames=1000 busy=7.9% push_max=31000us window=24100us | total windows=410 gated=0 alarms=0 breaks=1 rejected=0 dropped=0 oversize=0 capture_lost=0 | heap=… min=…
W (…) inference: model 20261122_191737_cnn_gru_capture_6957fa src=default hash=f2a1748d60381a25 arena=… | bench window min/avg/max int=…/…/…us float=…/…/…us | sample int=…us float=…us
W (…) inference: ALARM t_us=… p=830/1000
W (…) inference: SEVERITY alarm_t_us=… severity=recovered samples=2000
```

The figures in the example lines are placeholders. `busy` is the share of wall time spent
processing frames. The float benchmark only runs when the package carries float reference
weights (`--float-reference`).

### First board measurement (2026-11-25)

Board and setup:
- FireBeetle 2 ESP32-C5 at 240 MHz.
- Model `20261122_191737_cnn_gru_capture_6957fa`, exported with float reference weights.
- A 3-minute collector session (`dataset/raw/random/test235_…`).
- Firmware as of the first integration, with the dot product not yet unrolled.

| Measurement | Field | Measured | Note |
|---|---|---|---|
| Integer window (GRU over 100 steps) | `bench … int=` | 47.6 ms min, 47.9 ms mean | About 10 cycles per multiply-accumulate; the estimate was 4–6 |
| Float window | `bench … float=` | 810 ms min, 815 ms mean | 17× the integer window, 3.4× the 240 ms hop |
| Front end per sample | `sample int=` / `float=` | 214 µs / 2078 µs | |
| Signal path plus front end per frame | `busy` with almost no windows | about 1.4 ms (15 % CPU) | Float math emulated in software: amplitudes, Hampel, band-pass, energy |
| Free heap | `heap`, `min` | 115 KB, minimum 93 KB | Detector arena 29.6 KB |
| Frames lost before the detector | `dropped`, `capture_lost` | 0, 0 | |
| CSI frames of another length | `rejected` | 0 | |

**Float inference cannot run in real time.** The windows alone would need 3.4× the CPU,
and the float front end (2.08 ms × 100 frames/s) another 2×. The integer engine needs
about 20 % of the CPU for windows every 240 ms, plus the signal path.

**Bug found in this run: the ping task was starved.**
- *Symptom.* `breaks` grew by one every ~5.2 s, and only ~2 windows ran every 10 s instead
  of ~41.
- *Evidence.* The capture itself had a 52 ms timestamp gap every 5.19 s, with no sequence
  gaps, which means pings were never sent rather than frames lost.
- *Cause.* ESP-IDF's ping task runs at priority 2, below the detector (3). A ~48 ms GRU
  window delayed the next pings, and the resulting CSI gap exceeded the 50 ms segment
  threshold.
- *Loop.* Every break restarted the detector's 5.1 s warm-up, and the first window of the
  next segment caused the next gap.
- *Fix.* The ping task now runs at `CONFIG_PING_TASK_PRIORITY` (default 6). A build-time
  check keeps it above the detector.
- *Impact on data.* Captures recorded with the unfixed firmware carry these gaps and should
  not be used for training.

### Second board measurement, after the fix (2026-11-25)

Setup: integer-only package, unrolled dot product, `PING_TASK_PRIORITY` 6, and a 3-minute
collector session (`dataset/raw/random/test237_…`).

| Measurement | Measured |
|---|---|
| CSI stream | One continuous 180 s segment; no timestamp jumps; largest interval 37 ms; 100.0 pings/s |
| Segment breaks in the detector | 0 |
| Windows | 41–42 every 10 s (one every 0.24 s, as designed) |
| Detector CPU load (`busy`) | 41–45 % |
| Integer window | Boot benchmark 49.4 ms min; live 61–63 ms, including preemption by telemetry and Wi-Fi |
| Front end per sample | 166 µs (214 µs before unrolling) |
| Free heap | 115 KB, minimum 103 KB |
| Frames lost or rejected | 0 |

- **Unrolling.** The four-way unrolled dot product made the front end 22 % faster, but did
  not speed up the GRU (47.6 → 49.4 ms). The GRU's cost is therefore probably not loop
  overhead. Candidates to try next:
  - reading the int8 weights from flash through the cache (the package is in flash);
  - running the code itself from flash.
- **CPU budget.** About 26 % goes to the GRU windows and about 15 % to the signal path and
  front end.
- **False alarms.** The session had random activity and no falls, and raised 11 alarms in
  3 minutes (about 220 per hour), with window probabilities from 0.056 to 0.42 against a
  0.043 threshold. This matches the model's cross-validated false-alarm rate (about 150
  per hour); the firmware is not the cause. Every severity verdict was `recovered`.

## Alerts to the backend (checkpoint 2)

Setup:
- the emitter in router mode;
- the PC on the same upstream network, running `tools/mock_backend.py`;
- the receiver built with `WISENTRY_ALLOW_HTTP` and the mock's URL and token.

| Check | Expected |
|---|---|
| Heartbeat about 22 s after Wi-Fi connects, then every minute | Mock prints `HEARTBEAT … state=detecting csi=` near 100 Hz and no `low_csi_rate`; the receiver logs `uplink: heartbeat -> 200` |
| An alarm reaches the mock twice | `EVENT detected … severity=pending`, then about 20 s later `EVENT assessed … severity=recovered`, with the push the app would get |
| Retries | With `--fail 503 --fail-count 3 --retry-after 5`, the receiver logs `-> 503 (will retry)` and delivers about 5 s later; the mock answers 200 to any repeat |
| Messages kept across a reboot | Stop the mock, trigger an alarm, reset the receiver, restart the mock: the receiver logs `restored 1 undelivered message(s)` and delivers it with its original event ID |
| Detector unaffected | `busy`, `breaks`, `dropped` and `capture_lost` as in the second measurement |
| TLS (later, with the real backend) | First HTTPS request succeeds; heap minimum stays above about 60 KB |

Not measured yet.

## Setup over BLE and USB (pending)

Firmware: `firmware/detector_ble`. Nothing here has run on a board yet. Each line is one
check; note the result next to it.

**Build and first start**

| Check | Expected |
|---|---|
| `idf.py build` | Builds. The application fits its 1792 KB slot (note the size) |
| `idf.py flash monitor` on an empty board | `setup is open (not configured)`, then `advertising as WiSentry-XXXXXX`; the LED blinks once per second |
| Free heap in setup | The log prints it. With BLE and Wi-Fi on, above about 70 KB, because the HTTPS check needs about 45 KB |
| Free heap while detecting | `heap` and `min` in the detector statistics, against 115 KB and 103 KB in the detector |

**Test code**

| Check | Expected |
|---|---|
| Start setup with BOOT | The log prints `TEST BUILD: the code 'root' is accepted` |
| Connect from the app with `root`, then with the label code | Both work |
| Link the account after connecting with `root` | The API accepts it, and a second link with the label code works |
| Setup opened by a Wi-Fi failure | `root` is refused and the label code works |
| `CONFIG_WISENTRY_SETUP_ROOT_CODE` off | `root` is refused and the label code works |

**USB from the PC**

| Check | Expected |
|---|---|
| `provision.py info` in setup and while detecting | Answers in both; `setup_mode` changes |
| `provision.py label` twice, with a restart in between | The same 24 characters |
| `provision.py config` with the right password | `WIFI_CONNECTING`, `WIFI_CONNECTED`, then `LOCAL_ONLY` or `ONLINE`; restarts and detects |
| The same with a wrong password | `WIFI_FAILED` and `AUTH_FAILED`; the previous network still works |
| `provision.py model <file.wsm>` | Installs; after the restart `info` shows `UPLOADED` and its ID |
| A damaged `.wsm` | Refused by the tool before sending |
| `provision.py firmware <new build>` | Installs (note the time); after the restart `info` shows the new version |
| A collector `.bin` | Refused by the tool before sending |
| `serial_collector.py` while detecting | Works as with the detector |

**BLE from the app**

| Check | Expected |
|---|---|
| Wrong label code | Refused |
| Right code, then Wi-Fi and room | Saved; the receiver restarts and detects |
| Model upload | Works (note the time) |
| Firmware upload | Works (note the time; about 2 to 4 minutes are expected for 1.5 MB) |
| Walk away in the middle of an upload and come back | The app reconnects and continues |

**API registration from the app**

| Check | Expected |
|---|---|
| **Associar à minha conta** over BLE, on a new receiver | `ONLINE`; the receiver appears in the device list |
| The same over the cable | The same, without asking for the label code |
| The same with the API switched off | The app says it cannot reach the API; nothing changes on the receiver |
| A second phone with another account and the label code | Both accounts get the next alert |
| Remove the receiver from one account | Only the other one gets the next alert |
| Install a model and a firmware from the API list | As from a file |

**Recovery**

| Check | Expected |
|---|---|
| A firmware that resets at start (for example `abort()` in `app_main`) | After one reset, the previous firmware is back |
| BOOT for 3, 6 and 10 s | Setup, label code, factory reset |
| Factory reset with an alert still waiting (API switched off) | After setup, the old alert never arrives |
| `idf.py erase-flash`, then a fall | The alert arrives: its `event_id` has a new, large boot counter |
| Switch the access point off for 11 minutes | Setup opens; with the access point back, the receiver detects again within about a minute |
| Leave setup alone for 10 minutes | It restarts and detects |
| Alarm just before BOOT is held for 3 s | The alert still arrives, after the restart |

**The existing detector**

Its files moved to `components/detector_app`. Build and run `firmware/detector` once: the
statistics lines and the heartbeats must be the same as before.
