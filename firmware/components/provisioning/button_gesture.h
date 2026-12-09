#pragma once

// What holding the BOOT button does (docs/provisioning.md). Pure C: the caller samples the
// button and passes the time, so tests/test_provisioning.py can check every case.

#include <stdbool.h>
#include <stdint.h>

#define BUTTON_SETUP_MS 3000u                  // Held this long, then released: open setup.
#define BUTTON_LABEL_MS 5000u                  // Held this long, then released: print the label code.
#define BUTTON_RESET_MS 10000u                 // Still held at this point: factory reset.

typedef enum {
    BUTTON_ACTION_NONE = 0,
    BUTTON_ACTION_OPEN_SETUP = 1,
    BUTTON_ACTION_PRINT_LABEL = 2,
    BUTTON_ACTION_FACTORY_RESET = 3,
} button_action_t;

typedef struct {
    uint32_t pressed_at_ms;                    // When the current press started.
    bool raw;                                  // Last sample, for debouncing.
    bool pressed;                              // Debounced state: two equal samples.
    bool done;                                 // The current press already triggered the reset.
} button_gesture_t;

// Feed one sample (every 20-100 ms). Returns an action at most once per press.
button_action_t button_gesture_update(button_gesture_t *gesture, bool sample, uint32_t now_ms);

// What releasing now would do, for the LED. BUTTON_ACTION_NONE when not pressed.
button_action_t button_gesture_preview(const button_gesture_t *gesture, uint32_t now_ms);
