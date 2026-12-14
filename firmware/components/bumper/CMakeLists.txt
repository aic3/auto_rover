# debounce.c is pure C, and firmware/test builds it on the host too.
idf_component_register(
    SRCS "src/debounce.c" "src/bumper.c"
    INCLUDE_DIRS "include"
    PRIV_REQUIRES esp_driver_gpio
)
