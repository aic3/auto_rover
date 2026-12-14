# Pure C, and firmware/test builds it on the host too.
idf_component_register(
    SRCS "src/rover.c"
    INCLUDE_DIRS "include"
    REQUIRES pi_link safety motor_driver encoder bumper
)
