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

The receivers (`firmware/collector` and `firmware/detector`) must use the same SSID and password. They
automatically join the emitter's channel. Flash and start the emitter before
starting the receiver.

## Router mode (alerts over the Internet)

The SoftAP alone has no Internet access, so the receiver's alerts cannot reach the
backend. In router mode the emitter does what a home router would:
- it also joins an upstream 5 GHz network (a home router or a phone hotspot) as a
  station;
- it forwards the receiver's traffic through NAPT;
- its DHCP server hands out the upstream DNS server, or `8.8.8.8` when the upstream network
  gives none.

The receiver needs no change: to it, the emitter is just a router.

Once per start, the emitter pings `8.8.8.8` and looks up a name, and prints the result:
`INTERNET OK` or `NO INTERNET`, then `DNS OK` or `NO DNS`. A network that blocks pings prints
`NO INTERNET` and still works if `DNS OK` follows.

Enable it in `idf.py menuconfig`, under **CSI emitter router mode**: turn on
`EMITTER_UPLINK_ENABLE` and set the upstream SSID and password. The option selects
`LWIP_IP_FORWARD` and `LWIP_IPV4_NAPT` by itself.

Limitations:
- **Channel.** The emitter has one radio, so the SoftAP moves to the upstream network's
  channel. The log warns when that is not `EMITTER_WIFI_CHANNEL`. The dataset was
  recorded on channel 36; keep the upstream network on channel 36 if you can (on a phone
  hotspot the channel is often not selectable).
- **Band.** Only 5 GHz upstream networks are joined (the band mode stays 5 GHz only).
- **Reconnection.** When the upstream connection comes up, the emitter disconnects its
  SoftAP clients once. The receiver then reconnects with a lease that includes DNS, on
  the new channel. Expect one short CSI gap at that moment.
