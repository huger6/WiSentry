# CSI USB telemetry protocol

This document defines protocol version 1. All multibyte integers are serialized
explicitly in little-endian byte order. The wire format is independent of C
structure layout and host endianness.

## Frame format

Every frame has this layout:

| Offset | Size | Field | Version 1 value / meaning |
|---:|---:|---|---|
| 0 | 2 | Sync | `0xC3 0x5A` |
| 2 | 1 | Version | `1` |
| 3 | 1 | Type | `1` CSI, `2` STAT, `3` LOG |
| 4 | 2 | Length | Payload length in bytes, unsigned LE; excludes header and CRC |
| 6 | Length | Payload | Type-specific bytes |
| 6 + Length | 4 | CRC | CRC-32/ISO-HDLC, unsigned LE |

The CRC uses reflected polynomial `0xEDB88320`, initial value `0xFFFFFFFF`,
final XOR `0xFFFFFFFF`, and covers bytes from Version through the final payload
byte. Sync and the CRC field are excluded. The maximum payload is 1024 bytes.
Receivers must reject unsupported versions/types, oversized payloads, and CRC
failures, then search subsequent bytes for the next sync pattern.

## CSI payload (type 1)

| Offset | Size | Field |
|---:|---:|---|
| 0 | 4 | Sequence number, unsigned LE; assigned after filtering and before queue insertion |
| 4 | 8 | Device timestamp in microseconds, unsigned LE, from the lower-jitter source selected at runtime |
| 12 | 1 | Wi-Fi channel, unsigned |
| 13 | 1 | RSSI in dBm, signed two's-complement |
| 14 | 2 | CSI byte count, unsigned LE |
| 16 | N | CSI bytes, signed 8-bit I/Q components in driver order |

The frame Length is `16 + N`; the CSI byte count must equal `N`. Sequence
numbers advance for every packet accepted by the MAC/length filters, even if
the fixed pool or queue is full. Therefore any later capture or transmit loss
appears as a sequence gap. Sequence wrap from `0xFFFFFFFF` to zero is allowed.
The firmware measures 63 accepted-packet intervals from both `esp_timer_get_time()`
and `rx_ctrl.timestamp` against the configured fixed ping interval. It uses the
source with lower mean absolute interval error for subsequent CSI frames. The
hardware RX timestamp is 32-bit and is extended across wrap. Until the on-device
measurement finishes, timestamps use `esp_timer_get_time()`.

## STAT payload (type 2)

All fields are unsigned 32-bit LE values in this order: timestamp in
microseconds truncated to 32 bits, callbacks received, wrong MAC, wrong length,
queued, queue full, pool exhausted, traffic replies, traffic timeouts, transmit
drops, selected timestamp source (`0` ESP timer, `1` Wi-Fi RX clock), mean
absolute inter-arrival error for ESP timer in microseconds, and the same error
for the Wi-Fi RX clock, and free heap in bytes sampled when CSI capture starts.
Payload size is 56 bytes. Jitter is measured over the
first 63 accepted-packet intervals after boot against `PING_INTERVAL_MS`; the
timestamp source is switched to whichever clock has lower mean absolute error.
Until the measurement is complete CSI timestamps use `esp_timer_get_time()`.
The STAT timestamp wraps approximately every 71.6 minutes; CSI timestamps do
not have this limitation.

## LOG payload (type 3)

LOG payload is a sequence of bytes from an ESP-IDF log line, without an
additional terminator. Firmware may split long log lines across LOG frames.
The receiver should treat payloads as UTF-8 with replacement for invalid byte
sequences. LOG frames share the same transport and can be dropped under USB
backpressure.

## Shared golden vectors

`protocol_golden_vectors.json` contains complete encoded frames used by both
the pure-C host codec test and the Python codec tests. Hex strings contain no
spaces. Tests must compare complete frames, including CRC and little-endian
fields.
