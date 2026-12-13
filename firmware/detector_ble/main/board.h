#pragma once

// The BOOT button and the LED of the FireBeetle 2 ESP32-C5 (docs/provisioning.md).

#include "esp_err.h"
#include "button_gesture.h"

typedef enum {
    BOARD_LED_OFF = 0,
    BOARD_LED_SLOW = 1,                        // One blink per second: setup is open.
    BOARD_LED_FAST = 2,                        // Five blinks per second: connecting to Wi-Fi.
} board_led_t;

#define BOARD_POLL_MS 50u                      // How often to call board_poll.

esp_err_t board_init(void);

// Sample the button and update the LED. Returns the action of a finished button press.
// While the button is held, the LED shows what releasing it would do.
button_action_t board_poll(board_led_t pattern);
