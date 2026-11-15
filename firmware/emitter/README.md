# CSI emitter firmware

This standalone ESP-IDF application runs on the second ESP32-C5. It creates a
SoftAP. The receiver sends the same periodic ICMP pings used with the old
router setup, and the SoftAP automatically answers them so its transmissions
produce the CSI samples.

## Build and flash

Run these commands from this directory:

```powershell
cd firmware\emitter
idf.py set-target esp32c5
idf.py build
idf.py flash
```

`set-target esp32c5` is required for this project. If the project was
previously configured for another chip, run it again before building; it
regenerates the target-specific configuration and flash command.

Configure the SoftAP SSID/password and 5 GHz channel with `idf.py menuconfig`
under **CSI emitter configuration**. The available non-DFS channels are 36,
40, 44, and 48; channel 36 is the default. The emitter explicitly selects
5 GHz-only band mode. Set **SoftAP beacon interval (TU)** in the same menu;
ESP-IDF 6.1 accepts multiples of 100 TU in the range 100–60000, with 100 TU
as the default. Startup logs show both requested and effective beacon and DTIM
values.

The receiver firmware in `firmware` must use the same SSID and password. It
automatically joins the emitter's channel. Flash and start the emitter before
starting the receiver.
