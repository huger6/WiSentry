#pragma once

// Setup: the receiver does not detect. It listens over BLE and USB for a configuration, a
// model or a firmware, and then restarts (docs/provisioning.md).

#include "button_gesture.h"
#include "config_store.h"
#include "restart.h"

// Run setup. Never returns: it ends with a restart.
void setup_mode_run(const device_config_t *config, setup_reason_t reason);

// Do what a BOOT button press asks for, in setup or while detecting.
void setup_mode_button(button_action_t action, bool in_setup);
