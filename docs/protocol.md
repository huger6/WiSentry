# CSI USB protocol

This is the sole protocol document. The machine-readable IDs and limits live in
`protocol_spec.json`; Python reads it directly and tests verify the matching C
header constants and Kconfig defaults. It records payload layouts, status
codes, default timeout/retry values and frame limits. All multibyte values are
little-endian.

## Frame envelope

| Offset | Size | Field |
|---:|---:|---|
| 0 | 2 | Sync `C3 5A` |
| 2 | 1 | Version `2` |
| 3 | 1 | Type ID |
| 4 | 2 | Payload length, excluding envelope and CRC |
| 6 | N | Payload |
| 6+N | 4 | CRC-32/ISO-HDLC over version through payload |

Maximum payload is 1024 bytes. The opaque START configuration maximum is 64
bytes (`CSI_SESSION_MAX_CONFIG` Kconfig); the receiver stores and returns its
length but does not interpret it. Stream decoders retain at most one maximum
frame and resynchronize on the sync word. A CRC-valid unsupported version is a
version error; version 1 requires reflashing the receiver with v2 firmware.

## Types and payloads

IDs are CSI=1, STAT=2, LOG=3, START=4, STOP=5, HEARTBEAT=6, START_ACK=7,
STATUS=8. CSI, STAT and LOG payload layouts remain unchanged from v1. CSI has
sequence `u32`, monotonic device timestamp `u64` in microseconds, channel `u8`,
RSSI `i8`, data length `u16`, then signed I/Q bytes. STAT is the existing 14
`u32` counters; LOG is UTF-8 log bytes and can be split across frames.

| Frame | Direction | Payload |
|---|---|---|
| START | Host → ESP | `session_id:u32`, `heartbeat_timeout_ms:u16`, `config_len:u8`, opaque config bytes |
| STOP | Host → ESP | `session_id:u32` |
| HEARTBEAT | Host → ESP | `session_id:u32` |
| START_ACK | ESP → Host | `session_id:u32`, status `u8`, protocol version `u8`, firmware ID length `u8`, device timestamp `u64`, firmware ID UTF-8 bytes, echoed config length `u8` |
| STATUS | ESP → Host | state `u8`, Wi-Fi connected `u8`, uptime `u64` microseconds, reason `u8`, active `session_id:u32` (0 in IDLE), lifetime `commands_dropped:u32` |

START status values: OK=0, NOT_READY=1 (Wi-Fi disconnected), BUSY=2,
BAD_CONFIG=3. A successful START_ACK timestamp marks the session's device time
baseline. Firmware ID uses the ESP-IDF app descriptor version. Duplicate START
with the same session ID, timeout and config is idempotent; reusing that ID with
changed parameters returns BAD_CONFIG. A new session ID while RUNNING restarts
the session. STOP is accepted only for a matching active session ID.
HEARTBEAT is answered with STATUS in either state. STATUS also reports the
number of host commands dropped because the control queue was full.

Device state values are IDLE=0 and RUNNING=1. STATUS reason values are NONE=0,
HOST_STOP=1, HEARTBEAT_TIMEOUT=2, WIFI_LOST=3. The watchdog is renewed only
when processing an accepted START or a HEARTBEAT whose session ID matches the
active session. A mismatched HEARTBEAT still receives STATUS but does not renew
the watchdog. Other frame types, STOP, and commands discarded because the
control queue is full never renew it. STAT/CSI/LOG are emitted only while
RUNNING. Boot logs before START are not retained for later delivery. RX counters
include packets before filters; session counters are reset on START. The host
baseline is the successful ACK so CSI sequence gaps report only loss downstream
of filtering.

## Runtime rules

The receiver starts IDLE while Wi-Fi connects. START while disconnected returns
NOT_READY. On accepted START, the receiver stops CSI callback admission, waits
for in-flight callback work, drains queued slots, resets sequence, statistics,
and clock-selection state without resetting the monotonic device clock, then
sends START_ACK before enabling the new session. STOP or heartbeat timeout
returns to IDLE. A new START resets a running session. Host capture duration
starts at the matching OK ACK; reconnects use a new session ID and increment
`session_restarts`. The receiver's host command task uses a 6144-byte stack at
priority 4 (below Wi-Fi); both values and its USB RX buffer/poll interval are
Kconfig settings. The 1024-byte default RX buffer and two-entry control queue
consume several kilobytes including decoder/task scratch space.

The STATUS payload grew from 15 to 19 bytes inside protocol v2. There is no
deployed compatibility issue while v2 is still unreleased; a v2 implementation
that expects the old fixed 15-byte payload must be updated before it interoperates
with this revision. Protocol v1 remains rejected with a clear version error.

## Golden vectors

`protocol_golden_vectors.json` contains complete encoded frames used by Python
and pure-C codec tests, including the CRC.
