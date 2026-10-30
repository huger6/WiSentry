idf_component_register(
    SRCS
        "main.c"
        "tasks/csi_capture.c"
        "tasks/telemetry.c"
    INCLUDE_DIRS "." "tasks"
    REQUIRES driver esp_event esp_netif esp_wifi nvs_flash
)
