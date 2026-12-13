#include "button_gesture.h"

// Action for a press that lasted `held_ms` and ended.
static button_action_t release_action(uint32_t held_ms)
{
    if (held_ms >= BUTTON_RESET_MS)
        return BUTTON_ACTION_FACTORY_RESET;
    if (held_ms >= BUTTON_LABEL_MS)
        return BUTTON_ACTION_PRINT_LABEL;
    return held_ms >= BUTTON_SETUP_MS ? BUTTON_ACTION_OPEN_SETUP : BUTTON_ACTION_NONE;
}

button_action_t button_gesture_update(button_gesture_t *gesture, bool sample, uint32_t now_ms)
{
    bool stable = sample == gesture->raw;      // Two equal samples in a row.
    gesture->raw = sample;
    if (stable && sample != gesture->pressed) {
        gesture->pressed = sample;
        if (sample) {
            gesture->pressed_at_ms = now_ms;
            gesture->done = false;
        } else if (!gesture->done) {
            return release_action(now_ms - gesture->pressed_at_ms);
        }
    }
    if (gesture->pressed && !gesture->done && now_ms - gesture->pressed_at_ms >= BUTTON_RESET_MS) {
        gesture->done = true;                  // Fires while held; the release does nothing more.
        return BUTTON_ACTION_FACTORY_RESET;
    }
    return BUTTON_ACTION_NONE;
}

button_action_t button_gesture_preview(const button_gesture_t *gesture, uint32_t now_ms)
{
    if (!gesture->pressed || gesture->done)
        return BUTTON_ACTION_NONE;
    return release_action(now_ms - gesture->pressed_at_ms);
}
