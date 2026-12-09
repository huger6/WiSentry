# Receiver that records datasets with the fall detector running, without a backend: the
# detector's capture, model and USB collector protocol, with alarms only logged.

# The following five lines of boilerplate have to be in your project's
# CMakeLists in this exact order for cmake to work correctly
cmake_minimum_required(VERSION 3.22)

# Shared receiver code (csi_receiver), the detector's application code (detector_app) and
# the pure-C detector (fall_inference).
set(EXTRA_COMPONENT_DIRS "${CMAKE_CURRENT_LIST_DIR}/../components")

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
# The project name starts the firmware ID that serial_collector.py records: keep it.
project(wisentry_detector_offline)
