# The fall detector's application code, shared by every receiver that runs the detector
# (firmware/detector and firmware/detector_ble): model loading, the detector task, the
# stored configuration and the alerts to the backend. Capture, pings, Wi-Fi and the USB
# protocol come from csi_receiver; the detector itself from fall_inference.

# Default model package, embedded 4-byte aligned through a generated .S file
# (export one with `python -m ml_pipeline.training.export build <run> --output
# firmware/components/detector_app/model/default_model.wsm`). Without it the receiver only
# runs uploaded models.
set(WISENTRY_DEFAULT_MODEL "${CMAKE_CURRENT_SOURCE_DIR}/model/default_model.wsm")
set(default_model_asm "${CMAKE_CURRENT_BINARY_DIR}/default_model.S")
set(model_sources)
if(EXISTS "${WISENTRY_DEFAULT_MODEL}")
    if(NOT CMAKE_BUILD_EARLY_EXPANSION)
        configure_file("${CMAKE_CURRENT_SOURCE_DIR}/model/default_model.S.in" "${default_model_asm}" @ONLY)
    endif()
    list(APPEND model_sources "${default_model_asm}")
endif()

idf_component_register(
    SRCS
        "alert_transport.c"
        "model_store.c"
        "inference_task.c"
        "config_store.c"
        "uplink.c"
        "uplink/uplink_messages.c"
        "uplink/uplink_queue.c"
        ${model_sources}
    INCLUDE_DIRS "."
    REQUIRES csi_receiver fall_inference provisioning esp_event esp_netif esp_timer esp_wifi nvs_flash
             lwip esp_app_format esp_partition mbedtls esp_http_client esp-tls
)

# alert_transport.c uses lora_comms when WISENTRY_LORA_ENABLE is on. Kconfig values are not
# known yet when ESP-IDF collects REQUIRES, so the dependency cannot depend on that option:
# it is added whenever lora_comms is in the build (detector_ble excludes it).
idf_component_optional_requires(PRIVATE lora_comms)

if(model_sources)
    # .incbin is invisible to the dependency scanner: reassemble when the package changes.
    set_source_files_properties("${default_model_asm}" PROPERTIES OBJECT_DEPENDS "${WISENTRY_DEFAULT_MODEL}")
    target_compile_definitions(${COMPONENT_LIB} PRIVATE WISENTRY_HAS_DEFAULT_MODEL=1)
else()
    target_compile_definitions(${COMPONENT_LIB} PRIVATE WISENTRY_HAS_DEFAULT_MODEL=0)
endif()
