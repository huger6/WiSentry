# Pure-C setup messages shared by BLE and USB (docs/provisioning.md): configuration rules,
# request handling and the BOOT button gestures. No ESP-IDF headers, so the host tests
# (tests/test_provisioning.py, tests/test_uplink.py) compile the same files.
idf_component_register(
    SRCS
        "config_rules.c"
        "prov_protocol.c"
        "button_gesture.c"
    INCLUDE_DIRS "."
)
