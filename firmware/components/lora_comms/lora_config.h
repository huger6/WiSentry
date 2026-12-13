#pragma once

// Wiring, radio and queue settings of the Dragino LoRa Bee (SX1276) on the FireBeetle 2
// ESP32-C5. The pins match the table in docs/lorawan_test.md. DIO1 is not connected: the RX
// windows then close on a software timeout instead of the radio's RxTimeout interrupt.

#include <stdint.h>

#define LORA_SX1276_SCK_GPIO 23
#define LORA_SX1276_MISO_GPIO 25
#define LORA_SX1276_MOSI_GPIO 24
#define LORA_SX1276_NSS_GPIO 10
#define LORA_SX1276_RESET_GPIO 8
#define LORA_SX1276_DIO0_GPIO 26                // TxDone / RxDone interrupt (an ESP32-C5 strapping pin).
#define LORA_SPI_CLOCK_HZ 2000000               // SPI2 clock.

#define LORA_EU868_CHANNEL_0_HZ 868100000UL     // Frequency at radio start; LoRaWAN picks each uplink's channel.
// RX windows open on the FreeRTOS tick (10 ms here), up to about 20 ms late: widen them by this
// much so the downlink preamble still falls inside (RadioLib's scanGuardA).
#define LORA_RX_SCAN_GUARD_MS 40
#define LORA_QUEUE_LENGTH 8                     // Payloads waiting for an uplink.
#define LORA_QUEUE_RESERVED_FOR_ALERTS 2        // Slots heartbeats leave free for fall messages.
#define LORA_FALL_TX_COPIES 3                   // One original plus two unconfirmed repeats.
#define LORA_FALL_REPEAT_INTERVAL_MS 4000       // Bounded retry delay, before regulatory duty-cycle wait.
#define LORA_FALL_EVENT_COOLDOWN_MS 20000       // Ignore duplicate detector events inside this interval.
#define LORA_INIT_RETRY_MS 10000                // Delay before retrying a failed radio or session start.
#define LORA_WAIT_STEP_MS 1000                  // Longest single sleep while the duty cycle holds an uplink.
#define LORA_NVS_NAMESPACE "lora"               // RadioLib persistence and session buffers.

#if defined(__has_include)
#if __has_include("lora_secrets.h")
#include "lora_secrets.h"
#endif
#endif

#ifndef LORA_ABP_CREDENTIALS_CONFIGURED
#define LORA_ABP_CREDENTIALS_CONFIGURED 0
#endif

#ifndef LORA_ABP_DEVADDR
#define LORA_ABP_DEVADDR 0x00000000UL
#endif

#ifndef LORA_ABP_NWKSKEY
#define LORA_ABP_NWKSKEY { 0 }
#endif

#ifndef LORA_ABP_APPSKEY
#define LORA_ABP_APPSKEY { 0 }
#endif
