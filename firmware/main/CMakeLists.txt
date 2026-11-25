# Register the firmware application sources and the ESP-IDF components they use.

# Pure-C fall detector (also compiled on the host by tests/test_firmware_inference.py).
set(inference_sources
    "inference/model_package.c"
    "inference/csi_dsp.c"
    "inference/fall_model.c"
    "inference/fall_alarm.c"
    "inference/fall_detector.c"
    "inference/fixed_math.c")

# Default model package, embedded 4-byte aligned through a generated .S file
# (export one with `python -m ml_pipeline.training.export build <run> --output
# firmware/main/model/default_model.wsm`). Without it the receiver only runs uploaded models.
set(WISENTRY_DEFAULT_MODEL "${CMAKE_CURRENT_SOURCE_DIR}/model/default_model.wsm")
set(default_model_asm "${CMAKE_CURRENT_BINARY_DIR}/default_model.S")
set(model_sources)
if(EXISTS "${WISENTRY_DEFAULT_MODEL}")
    if(NOT CMAKE_BUILD_EARLY_EXPANSION)
        configure_file("${CMAKE_CURRENT_SOURCE_DIR}/model/default_model.S.in" "${default_model_asm}" @ONLY)
    endif()
    list(APPEND model_sources "${default_model_asm}")
endif()

# USB collector protocol (dataset recording); left out of production builds.
set(collector_sources)
if(CONFIG_WISENTRY_USB_COLLECTOR)
    list(APPEND collector_sources "tasks/telemetry.c" "host_session.c")
endif()

idf_component_register(
    SRCS
        "main.c"
        "wifi_connection.c"
        "traffic_generator.c"
        "diagnostics.c"
        "tasks/csi_capture.c"
        "protocol_codec.c"
        "session_fsm.c"
        ${collector_sources}
        "model_store.c"
        "inference_task.c"
        "config_rules.c"
        "config_store.c"
        "uplink.c"
        "uplink/uplink_messages.c"
        "uplink/uplink_queue.c"
        ${inference_sources}
        ${model_sources}
    INCLUDE_DIRS "." "tasks"
    REQUIRES esp_event esp_netif esp_timer esp_wifi nvs_flash lwip esp_driver_usb_serial_jtag esp_app_format
             esp_partition mbedtls esp_http_client
)

# The detector runs on every CSI frame: build it optimized even when the rest of the
# application uses the default debug optimization.
set_source_files_properties(${inference_sources} PROPERTIES COMPILE_OPTIONS "-O2")

if(model_sources)
    # .incbin is invisible to the dependency scanner: reassemble when the package changes.
    set_source_files_properties("${default_model_asm}" PROPERTIES OBJECT_DEPENDS "${WISENTRY_DEFAULT_MODEL}")
    target_compile_definitions(${COMPONENT_LIB} PRIVATE WISENTRY_HAS_DEFAULT_MODEL=1)
else()
    target_compile_definitions(${COMPONENT_LIB} PRIVATE WISENTRY_HAS_DEFAULT_MODEL=0)
endif()
