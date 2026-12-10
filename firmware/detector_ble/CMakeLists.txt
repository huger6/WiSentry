# Receiver with the on-device fall detector and setup over BLE or USB.

# The following five lines of boilerplate have to be in your project's
# CMakeLists in this exact order for cmake to work correctly
cmake_minimum_required(VERSION 3.22)

# Shared receiver code: csi_receiver, detector_app, fall_inference and provisioning.
set(EXTRA_COMPONENT_DIRS "${CMAKE_CURRENT_LIST_DIR}/../components")
# Only firmware/detector starts LoRa (alert_transport_start): keep lora_comms and RadioLib
# out of this build. WISENTRY_LORA_ENABLE is off in sdkconfig to match.
set(EXCLUDE_COMPONENTS lora_comms)

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
# The project name starts the firmware ID that serial_collector.py records, and the receiver
# only installs a firmware with this name: keep it.
project(wisentry_detector_ble)
