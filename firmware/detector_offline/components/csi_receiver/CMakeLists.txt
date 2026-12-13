# Receiver code shared by the collector and the detector: Wi-Fi station, pings, CSI
# capture, STAT diagnostics and the USB collector protocol (docs/protocol.md).

# The detector's production build (WISENTRY_USB_COLLECTOR off) leaves the USB protocol out.
# The collector project has no such option and always builds it.
set(usb_collector_sources "tasks/telemetry.c" "host_session.c")
if(DEFINED CONFIG_WISENTRY_USB_COLLECTOR AND NOT CONFIG_WISENTRY_USB_COLLECTOR)
    set(usb_collector_sources)
endif()

idf_component_register(
    SRCS
        "wifi_connection.c"
        "traffic_generator.c"
        "ping_tracker.c"
        "diagnostics.c"
        "tasks/csi_capture.c"
        "protocol_codec.c"
        "session_fsm.c"
        ${usb_collector_sources}
    INCLUDE_DIRS "." "tasks"
    REQUIRES esp_event esp_netif esp_timer esp_wifi lwip esp_driver_usb_serial_jtag esp_app_format
)
