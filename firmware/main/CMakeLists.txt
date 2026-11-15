# Register the firmware application sources and the ESP-IDF components they use.
idf_component_register(
    SRCS
        "main.c"
        "wifi_connection.c"
        "traffic_generator.c"
        "diagnostics.c"
        "tasks/csi_capture.c"
        "tasks/telemetry.c"
        "protocol_codec.c"
        "session_fsm.c"
        "host_session.c"
    INCLUDE_DIRS "." "tasks"
    REQUIRES esp_event esp_netif esp_timer esp_wifi nvs_flash lwip esp_driver_usb_serial_jtag esp_app_format
)
