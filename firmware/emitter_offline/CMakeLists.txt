# Emitter without Internet: the SoftAP that answers the receiver's pings, as it was before
# router mode existed (commit ea91b1d, 2026-11-15). For recording where there is no upstream
# network; firmware/emitter is the one with router mode.
cmake_minimum_required(VERSION 3.22)

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(wisentry_emitter_offline)
