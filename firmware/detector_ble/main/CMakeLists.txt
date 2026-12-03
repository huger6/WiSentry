# Start-up, setup over BLE and USB, and firmware updates. The detector itself, the stored
# configuration and the alerts come from the detector_app component; the setup messages
# from provisioning; capture, pings, Wi-Fi and the USB frames from csi_receiver.
idf_component_register(
    SRCS
        "main.c"
        "board.c"
        "restart.c"
        "label_code.c"
        "firmware_update.c"
        "model_upload.c"
        "setup_service.c"
        "setup_wifi.c"
        "setup_mode.c"
        "ble_link.c"
        "usb_link.c"
    INCLUDE_DIRS "."
    REQUIRES csi_receiver detector_app fall_inference provisioning esp_event esp_netif esp_timer esp_wifi
             nvs_flash esp_partition esp_app_format app_update bt protocomm mbedtls esp_driver_gpio
             esp_driver_usb_serial_jtag esp_hw_support
)
