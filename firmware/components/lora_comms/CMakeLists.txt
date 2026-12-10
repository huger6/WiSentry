idf_component_register(
    SRCS "lora_manager.cpp" "lora_payload.c"
    INCLUDE_DIRS "."
    REQUIRES jgromes__radiolib esp_driver_gpio esp_driver_spi esp_timer nvs_flash csi_receiver
)

# RadioLib's ESP-IDF HAL refuses to build below a 1000 Hz FreeRTOS tick; this project runs at
# 100 Hz. lora_manager.cpp makes the waits cooperative and widens the RX windows instead.
target_compile_definitions(${COMPONENT_LIB} PRIVATE RADIOLIB_RELAX_RTOS_TICK=1)
idf_component_get_property(radiolib_component jgromes__radiolib COMPONENT_LIB)
target_compile_definitions(${radiolib_component} PRIVATE RADIOLIB_RELAX_RTOS_TICK=1)
# RadioLib 8.0.0 omits a GPIO field added by ESP-IDF 6.1.
target_compile_options(${radiolib_component} PRIVATE -Wno-error=missing-field-initializers)
