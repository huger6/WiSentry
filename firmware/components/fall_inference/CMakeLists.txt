# Pure-C fall detector: model package parser, streaming signal path, int8/int16 network
# and alarm rule. No ESP-IDF headers, so tests/test_firmware_inference.py compiles the same
# files on the host and compares them with the training code.

set(inference_sources
    "model_package.c"
    "csi_dsp.c"
    "fall_model.c"
    "fall_alarm.c"
    "fall_detector.c"
    "fixed_math.c")

idf_component_register(
    SRCS ${inference_sources}
    INCLUDE_DIRS "."
)

# The detector runs on every CSI frame: build it optimized even when the rest of the
# application uses the default debug optimization.
set_source_files_properties(${inference_sources} PROPERTIES COMPILE_OPTIONS "-O2")
