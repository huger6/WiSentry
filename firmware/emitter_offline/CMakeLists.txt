# Copy of the emitter of commit 5952499 (2026-12-02), recorded with until router mode was turned
# on: the SoftAP that answers the receiver's pings. Router mode is in the code but off in this
# sdkconfig. firmware/emitter is the one with router mode on.
cmake_minimum_required(VERSION 3.22)

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(wisentry_emitter_offline)
