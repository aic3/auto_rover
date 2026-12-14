# protocol.c is pure C, and firmware/test builds it on the host too.
idf_component_register(
    SRCS "src/protocol.c" "src/pi_link.c"
    INCLUDE_DIRS "include"
    PRIV_REQUIRES esp_driver_usb_serial_jtag esp_wifi esp_netif esp_event nvs_flash lwip
)
