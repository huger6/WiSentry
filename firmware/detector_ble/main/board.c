#include "board.h"

#include <stdbool.h>
#include <stdint.h>
#include "driver/gpio.h"
#include "esp_timer.h"
#include "sdkconfig.h"

#if CONFIG_WISENTRY_LED_ACTIVE_LOW
#define LED_ON 0
#else
#define LED_ON 1
#endif

static button_gesture_t s_gesture;            // Current button press.

esp_err_t board_init(void)
{
    const gpio_config_t button = {
        .pin_bit_mask = 1ULL << CONFIG_WISENTRY_BOOT_BUTTON_GPIO,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    esp_err_t err = gpio_config(&button);
    if (err != ESP_OK)
        return err;
    const gpio_config_t led = {
        .pin_bit_mask = 1ULL << CONFIG_WISENTRY_LED_GPIO,
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    return gpio_config(&led);
}

button_action_t board_poll(board_led_t pattern)
{
    uint32_t now_ms = (uint32_t)(esp_timer_get_time() / 1000);
    bool pressed = gpio_get_level(CONFIG_WISENTRY_BOOT_BUTTON_GPIO) == 0; // Active low.
    button_action_t action = button_gesture_update(&s_gesture, pressed, now_ms);
    bool on;                                   // LED state for this sample.
    switch (button_gesture_preview(&s_gesture, now_ms)) {
    case BUTTON_ACTION_OPEN_SETUP:
        on = true;                             // Steady light.
        break;
    case BUTTON_ACTION_PRINT_LABEL:
        on = now_ms % 100 < 50;                // Very fast blinking.
        break;
    default:
        on = (pattern == BOARD_LED_SLOW && now_ms % 1000 < 500) || (pattern == BOARD_LED_FAST && now_ms % 200 < 100);
        break;
    }
    gpio_set_level(CONFIG_WISENTRY_LED_GPIO, on ? LED_ON : !LED_ON);
    return action;
}
