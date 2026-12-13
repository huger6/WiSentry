# Copy of the receiver of commit 5952499 (2026-12-02), recorded with until router mode was turned
# on: firmware/detector at that commit, with the shared components of that commit (csi_receiver,
# fall_inference) copied into components/. ESP-IDF picks up a project's own components/ folder,
# and there is no EXTRA_COMPONENT_DIRS, so later changes to firmware/components do not reach it.

# The following five lines of boilerplate have to be in your project's
# CMakeLists in this exact order for cmake to work correctly
cmake_minimum_required(VERSION 3.22)

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
# The project name starts the firmware ID that serial_collector.py records: keep it.
project(wisentry_detector_offline)
