# ina219_math.c is pure C, and firmware/test builds it on the host too.
idf_component_register(
    SRCS "src/ina219_math.c" "src/ina219.c"
    INCLUDE_DIRS "include"
    REQUIRES esp_driver_i2c
)
