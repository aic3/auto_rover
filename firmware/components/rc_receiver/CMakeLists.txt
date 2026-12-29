# rc_channels.c, crsf.c and sbus.c are pure C, and firmware/test builds them on the host too.
idf_component_register(
    SRCS "src/rc_channels.c" "src/crsf.c" "src/sbus.c" "src/rc_receiver.c"
    INCLUDE_DIRS "include"
    PRIV_REQUIRES esp_driver_gpio esp_driver_uart esp_timer freertos
)
