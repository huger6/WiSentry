# Receiver for dataset recording: CSI to the PC over USB, no model.

# The following five lines of boilerplate have to be in your project's
# CMakeLists in this exact order for cmake to work correctly
cmake_minimum_required(VERSION 3.22)

# Only the shared receiver code: the collector never runs the detector.
set(EXTRA_COMPONENT_DIRS "${CMAKE_CURRENT_LIST_DIR}/../components/csi_receiver")

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
# The project name starts the firmware ID that serial_collector.py records: keep it.
project(wisentry_collector)
