# Project entry point and board startup only. CSI reception/inference and outbound alert
# services live in their own components under firmware/components.
idf_component_register(
    SRCS "main.c"
    INCLUDE_DIRS "."
    REQUIRES csi_receiver detector_app esp_event esp_netif esp_timer esp_wifi nvs_flash lwip
)
# The LoRa-only test mode (WISENTRY_LORA_STANDALONE_TEST) calls lora_comms. As in
# detector_app, a REQUIRES cannot depend on a Kconfig option.
idf_component_optional_requires(PRIVATE lora_comms)
