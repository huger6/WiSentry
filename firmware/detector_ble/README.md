# Detector with BLE and USB setup

The [detector](../detector/README.md) plus setup from a phone or a PC: Wi-Fi, room,
backend, **model** and **firmware**, over Bluetooth or the USB cable. The messages are
described in [`docs/provisioning.md`](../../docs/provisioning.md).

Detection, alerts, partitions and the USB collector protocol are the detector's, from the
same shared code (`components/detector_app`). See its README for those.

## Build and flash

```powershell
cd firmware\detector_ble
idf.py build
idf.py flash monitor
```

The first time, use a full `idf.py flash`: it also writes the bootloader, which needs the
rollback option of this project. Later versions can be installed with the app or with
`tools\provision.py`.

Do not run `idf.py set-target`: the tracked `sdkconfig` already targets the esp32c5.

**A new board opens setup by itself.** Unlike the detector, this project has no built-in
network. To use the emitter, configure its network once:

```powershell
python tools\provision.py --port COM19 config --ssid WiSentry-Emitter --room-id lab
```

## How it starts

```
start -> was setup asked for, or is there no network?
           yes -> setup:  Wi-Fi for tests + BLE + USB. No detection.
           no  -> detect: exactly as the detector. No BLE.
```

It always restarts between the two. While detecting, the memory reserved for Bluetooth goes
back to the heap.

| File in `main/` | What it does |
|---|---|
| `main.c` | Chooses between the two; starts the detector |
| `setup_mode.c` | Runs setup: timeouts, button, LED |
| `setup_service.c` | Connects the setup messages to the hardware |
| `setup_wifi.c` | Tests a Wi-Fi network |
| `ble_link.c`, `usb_link.c` | The two ways in |
| `firmware_update.c`, `model_upload.c` | Write and check the uploads |
| `label_code.c` | The secret code on the device label |
| `board.c` | BOOT button and LED |
| `restart.c` | Restarts, after saving the waiting alerts |

The message rules are pure C in `components/provisioning` and are tested on the PC
(`tests/test_provisioning.py`).

## USB

With `WISENTRY_USB_COLLECTOR` on (default), `serial_collector.py` can watch the detector, and
setup requests share the same port. In setup, and in production builds, the log is plain
text: `idf.py monitor` shows it.

## Settings

Under **WiSentry setup (BLE and USB)** in menuconfig: GPIOs, timeouts, and how long a new
firmware must run before it is kept (30 s). The backend and detector settings are in the
same menus as in the detector.

Five settings must stay as they are in `sdkconfig`, and `tests/test_firmware_layout.py`
checks them: firmware rollback, Bluetooth (NimBLE), its 517-byte MTU, its 8 KB task stack,
and protocomm Security 1.

`WISENTRY_SETUP_ROOT_CODE` also accepts the code `root` over Bluetooth, for tests
([what it opens](../../docs/provisioning.md#the-test-code-root)). It is on in the tracked
`sdkconfig`.

## Not measured yet

Nothing in this project has run on a board yet. The checks to do are in
[`docs/firmware-validation.md`](../../docs/firmware-validation.md#setup-over-ble-and-usb-pending).
