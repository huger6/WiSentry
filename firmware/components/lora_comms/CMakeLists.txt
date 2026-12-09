idf_component_register(
    SRCS "lora_manager.cpp" "lora_payload.cpp"
    INCLUDE_DIRS "."
    REQUIRES radiolib esp_timer nvs_flash
)

# Keep RadioLib and its included ESP-IDF HAL declarations compatible with this project's
# 100 Hz FreeRTOS tick.
target_compile_definitions(${COMPONENT_LIB} PRIVATE RADIOLIB_RELAX_RTOS_TICK=1)
idf_component_get_property(radiolib_component jgromes__radiolib COMPONENT_LIB)
target_compile_definitions(${radiolib_component} PRIVATE RADIOLIB_RELAX_RTOS_TICK=1)
# RadioLib 8.0.0 omits a GPIO field added by ESP-IDF 6.1.
target_compile_options(${radiolib_component} PRIVATE -Wno-error=missing-field-initializers)
