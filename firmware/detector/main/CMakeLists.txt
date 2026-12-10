# Project entry point and board startup only. CSI reception/inference and outbound alert
# services live in their own components under firmware/components.
set(main_requires csi_receiver detector_app esp_event esp_netif esp_timer esp_wifi nvs_flash lwip)
if(CONFIG_WISENTRY_LORA_STANDALONE_TEST)
    list(APPEND main_requires lora_comms)
endif()
idf_component_register(
    SRCS "main.c"
    INCLUDE_DIRS "."
    REQUIRES ${main_requires}
)
