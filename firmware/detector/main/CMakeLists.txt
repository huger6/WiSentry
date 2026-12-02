# Start-up of the detector. The model, detector task, configuration and alerts come from
# the detector_app component; capture, pings, Wi-Fi and USB from csi_receiver.
idf_component_register(
    SRCS "main.c"
    INCLUDE_DIRS "."
    REQUIRES csi_receiver detector_app fall_inference esp_event esp_netif nvs_flash
)
