idf_component_register(
    SRCS
        "main.c"
        "tasks/csi_capture.c"
        "tasks/telemetry.c"
    INCLUDE_DIRS "." "tasks"
    REQUIRES esp_event esp_netif esp_timer esp_wifi nvs_flash
    PRIV_REQUIRES esp_driver_uart
)
