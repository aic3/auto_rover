# safety.c is pure C, and firmware/test builds it on the host too.
idf_component_register(
    SRCS "src/safety.c" "src/e_stop.c"
    INCLUDE_DIRS "include"
    PRIV_REQUIRES esp_driver_gpio
)
