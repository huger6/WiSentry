# Collector application: start-up only. Capture, pings, Wi-Fi and the USB protocol come
# from the shared csi_receiver component (firmware/components).
idf_component_register(
    SRCS "main.c"
    INCLUDE_DIRS "."
    REQUIRES csi_receiver esp_netif nvs_flash
)
