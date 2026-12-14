# shtp.c is pure C, and firmware/test builds it on the host too.
idf_component_register(
    SRCS "src/shtp.c" "src/bno085.c"
    INCLUDE_DIRS "include"
    REQUIRES esp_driver_i2c
    PRIV_REQUIRES freertos
)
