## Firmware transport and pool validation

The default build uses a 2048-byte buffered USB Serial/JTAG TX ring, which selects the driver's interrupt-driven transmit path. To compare it with the driver's default unbuffered busy-wait path, set `CONFIG_TELEMETRY_INTERRUPT_TX=n`, rebuild, and capture both modes for equal-duration runs at the same fixed ping rate. Compare STAT `tx_drops`, CSI sequence gaps, and host-observed inter-arrival times. The device is not connected in this workspace, so there are no measured driver results yet.

The static pool defaults to 16 slots. Each slot holds 1008 CSI bytes and metadata (about 16.5 KiB total for 16 slots). STAT reports free heap sampled immediately before CSI capture starts; use that value and observed pool-exhaustion counts from the target board to tune `CONFIG_CSI_POOL_SLOTS`. No target-board heap measurement was available while implementing this change, so 16 is a configurable starting capacity rather than a board-measured optimum.

The CSI timestamp source is selected by the device after 63 accepted-packet intervals. STAT reports mean absolute interval error for both clocks and which one was selected. Check that the fixed ping generator yields one accepted CSI packet per configured interval before treating the jitter comparison as representative.
