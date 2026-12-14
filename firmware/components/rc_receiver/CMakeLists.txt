# crsf.c is pure C, and firmware/test builds it on the host too.
idf_component_register(
    SRCS "src/crsf.c" "src/rc_receiver.c"
    INCLUDE_DIRS "include"
    PRIV_REQUIRES esp_driver_uart esp_timer freertos
)
