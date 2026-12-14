# wheel_speed.c is pure C, and firmware/test builds it on the host too.
idf_component_register(
    SRCS "src/wheel_speed.c" "src/encoder.c"
    INCLUDE_DIRS "include"
    PRIV_REQUIRES esp_driver_gpio esp_driver_pcnt
)
