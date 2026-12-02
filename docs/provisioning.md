# Secure BLE provisioning

The Android app configures an ESP32-C5 over Bluetooth Low Energy (BLE). BLE is
used only for local setup; remote fall notifications continue to use the
existing backend-to-Firebase Cloud Messaging (FCM) path.

The app sends Wi-Fi credentials and room metadata. Backend URL, device token,
heartbeat interval, and model selection are not changed by this flow; they
continue to come from NVS or the firmware's development Kconfig defaults.

## Security and dependencies

The firmware uses Espressif `network_provisioning` 1.4.0 in
`NETWORK_PROV_MODE_SESSION_ONLY` mode. Its standard BLE provisioning service
provides Espressif protocomm Security 1. The Flutter app uses
`esp_provisioning_ble` 1.2.1 for Security 1 and encrypted custom data, with
`flutter_blue_plus` 1.36.8 as the BLE GATT transport. The provisioning package
does not scan or connect BLE devices itself, so the app combines the two
packages rather than treating a generic BLE plugin as the security protocol.

Security 1 authenticates the session with a proof of possession (PoP), uses
X25519 key agreement, and encrypts the session with AES-CTR. The app requests
the PoP from the physical device label and checks the ESP32 identity
(`wisentry-` plus its base-MAC address) only after authentication. A Bluetooth
name or advertised service UUID is used for discovery, not trusted as identity.
The PoP is a per-device secret: anyone who can read the label can authenticate
locally, so keep the label with the device and do not publish its code.

Verbose logging in the provisioning library is not enabled. The application
does not log the PoP, Wi-Fi password, or received credentials. The firmware
prints the PoP only on the explicit label-preparation button action described
below; this output is intentionally sensitive.

## Device activation and label preparation

The FireBeetle 2 ESP32-C5 BOOT button is GPIO28. The default firmware action is:

| Action | Result |
|---|---|
| Hold BOOT for 3 seconds | Start BLE setup/advertising. This also opens setup on an already configured receiver. |
| Hold BOOT for 5 seconds, then release before 10 seconds | Print the PoP once to the USB Serial/JTAG console for preparing the physical label. |
| Hold BOOT for 10 seconds | Erase stored network/backend settings and reboot. The PoP and model are preserved. |

If there is no valid Wi-Fi configuration and no development Wi-Fi fallback,
setup starts automatically at boot. The tracked development `sdkconfig` has a
valid emitter fallback, so a receiver built with those defaults requires the
3-second BOOT hold to open setup.

### Prepare a device label

1. Build and flash the firmware to that individual ESP32-C5. Stop the data
   collector first; it owns the USB port. Open a plain serial terminal on the
   receiver's USB Serial/JTAG console.
2. Boot the receiver once. Hold BOOT for 5 seconds and release it before the
   10-second factory-reset threshold.
3. Copy the 24-character lowercase hexadecimal PoP printed by the explicit
   action onto that unit's physical label. Do not copy it into source files,
   issue trackers, normal logs, or shared build artifacts.
4. Verify the printed code is legible, then close the terminal. The value is
   generated from 12 bytes of ESP hardware random output after the Wi-Fi RF
   entropy source is enabled, then stored in NVS. Further boots retain the same
   value.

If the output is missing, ensure the collector is stopped and the terminal is
connected to the receiver's USB Serial/JTAG console, then repeat the 5-second
hold. The collector build redirects ESP log messages into session frames, so
ordinary log output is not a reliable way to retrieve the label code; this
explicit action writes directly to the serial console.

### Factory reset and PoP rotation

The 10-second BOOT reset erases Wi-Fi, backend, room, and heartbeat settings,
but intentionally preserves the PoP and uploaded model. The same label remains
valid after this reset. Setup then opens automatically only if no usable
development Wi-Fi fallback is present; otherwise hold BOOT for 3 seconds.

Erasing/replacing the NVS partition (including an NVS erase caused by an
incompatible or damaged partition) removes the PoP. The next boot creates a
new random PoP, so the old label no longer works: repeat label preparation and
replace the physical label. Treat reflashing that preserves NVS differently
from an operation that erases NVS.

## App setup steps

1. Install and open the Android app. Choose **Adicionar dispositivo** and grant
   the requested Bluetooth permissions. On Android 11 and older, Android also
   requires location permission for BLE scans; the app asks only for
   foreground access. Enable Bluetooth if prompted.
2. Put the receiver into setup mode: hold BOOT for 3 seconds. On first setup
   with no Wi-Fi configuration and no development fallback, it starts
   advertising on its own.
3. Select the discovered `WiSentry-XXXXXX` device. Enter the PoP from its
   physical label, Wi-Fi SSID and password, and the room name. The app derives
   an ASCII room ID from the name; the device-specific fallback is used if the
   name cannot produce a slug.
4. The app authenticates the device, displays its verified device ID, and sends
   the configuration through the encrypted protocomm custom-data endpoint.
   It then polls Wi-Fi status. On success, the firmware persists the settings,
   stops BLE provisioning, and restarts. On failure it reports the connection
   or validation reason; check the inputs and retry.

The app requests an Android BLE MTU of 256 and requires at least 189. The
largest configuration message is 186 bytes (6-byte header plus maximum SSID,
password, room ID, and room name); Security 1's AES-CTR encryption does not
change its length, so it fits in one ATT write at that minimum. The Espressif
custom-data API splits payloads into 256-byte pieces, but the current bounded
configuration fits in one piece. A phone that cannot negotiate a sufficient
MTU is rejected with a visible error.

The current UI only supports Android. It does not test backend reachability:
success means the ESP32 joined Wi-Fi and saved configuration. The backend
settings remain those already stored on the device or supplied by development
defaults.

## BLE protocol

The firmware and app use the Espressif BLE provisioning service UUID
`021a9004-0382-4aea-bff4-6b3f1c5adfb4`. Security/session endpoints use
characteristic UUIDs `021aff51-0382-4aea-bff4-6b3f1c5adfb4`
(`prov-session`) and `021aff53-0382-4aea-bff4-6b3f1c5adfb4` (`proto-ver`).
The encrypted application endpoint is `custom-data`, UUID
`021aff54-0382-4aea-bff4-6b3f1c5adfb4`.

The compact custom-data protocol is binary; all string lengths are UTF-8 byte
counts, and strings have no terminator:

| Request | Payload | Response |
|---|---|---|
| `GET_INFO` `01` | None | `81, version, configured, id_length, device_id` |
| `SET_CONFIG` `02` | `version, ssid_len, password_len, room_id_len, room_name_len, ssid, password, room_id, room_name` | `82, status` |
| `GET_STATUS` `03` | None | `83, state, failure_reason` |

Protocol version is `1`. `configured` is `0` or `1`. A `SET_CONFIG` status of
`0` means accepted for connection testing; `1` malformed/unsupported request;
`2` another test is in progress; `3` invalid fields; and `4` the test task
could not start. Status states are `0` idle, `1` connecting, `2` success, and
`3` failed. Failure reasons are `1` network not found, `2` Wi-Fi
authentication failed, `3` association/other connection failure, and `4`
NVS persistence failure.

The SSID must be 1–32 bytes, Wi-Fi password 8–64 bytes, room ID 1–36 ASCII
characters from `[A-Za-z0-9._-]`, and room name 1–48 UTF-8 bytes. The Wi-Fi
password and PoP are never returned by the endpoint.

## Operational effects and recovery

BLE advertising and Security 1 use additional RAM while setup is active. The
firmware uses the provisioning component's BLE deinitialization handler and
reboots after successful persistence, so BLE is not kept active during normal
operation. The exact RAM/heap cost has not been measured on hardware.

Opening BLE on a configured receiver temporarily reconfigures its Wi-Fi
connection. CSI capture/inference and the existing alert/FCM pipeline are not
replaced, but the Wi-Fi transition can create a capture gap. If the new
network test fails, firmware attempts to restore the previous Wi-Fi credentials
and remains available for another attempt. If the app or BLE link disconnects,
reopen setup with BOOT and repeat the authenticated flow.

Troubleshooting:

- **No device found:** check receiver power, enable Bluetooth, grant permissions,
  and hold BOOT for 3 seconds. Confirm another app/collector is not holding the
  serial port only when preparing the label.
- **PoP mismatch:** verify the label belongs to the selected receiver. After an
  NVS erase or replacement, generate and attach a new label.
- **Wi-Fi not found/authentication failed:** check the SSID and password and
  confirm the access point supports the model's required band (the current
  model may require 5 GHz).
- **BLE disconnect during setup:** reactivate setup and retry. A successful
  configuration is persisted before BLE is shut down; if the phone lost the
  final status, check whether the device rebooted and reconnect to verify.
- **Permission denied:** grant nearby-device/Bluetooth access in Android
  settings; older Android versions also need foreground location for scanning.

## Validation and hardware test

From `mobile\`, install packages, run formatting, analysis, tests, and build the
Android debug APK:

```powershell
flutter pub get
dart format lib test
flutter analyze
flutter test
flutter build apk --debug
```

The firmware build/flash must use the ESP-IDF 6.1 environment and the
`esp32c5` target. After building and flashing, test the label action, BLE scan,
correct and incorrect PoP, successful Wi-Fi setup, invalid credentials,
reconfiguration, persistence after reboot, 10-second reset behavior, and the
existing CSI/inference/backend behavior. Do not treat compilation or host
tests as physical-device validation.
