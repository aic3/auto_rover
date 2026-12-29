# Host build of the firmware's pure C code: the parts that decide how the
# wheels move and what goes on the wire, with no ESP-IDF. CI's firmware job
# builds this with gcc, runs firmware_tests, and gives rover_sim and
# frame_tool to the pytest files here, which check them against twinrover_base.
#
#     cmake -S firmware/test -B /tmp/firmware-host && cmake --build /tmp/firmware-host
#     ctest --test-dir /tmp/firmware-host --output-on-failure
cmake_minimum_required(VERSION 3.16)
project(twinrover_firmware_host C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_EXTENSIONS ON)   # gnu11, as ESP-IDF builds it, for M_PI
set(COMPONENTS ${CMAKE_CURRENT_SOURCE_DIR}/../components)

add_library(firmware_core STATIC
    ${COMPONENTS}/pi_link/src/protocol.c
    ${COMPONENTS}/safety/src/safety.c
    ${COMPONENTS}/motor_driver/src/wheel_pid.c
    ${COMPONENTS}/encoder/src/wheel_speed.c
    ${COMPONENTS}/imu_bno085/src/shtp.c
    ${COMPONENTS}/battery_ina219/src/ina219_math.c
    ${COMPONENTS}/bumper/src/debounce.c
    ${COMPONENTS}/rc_receiver/src/rc_channels.c
    ${COMPONENTS}/rc_receiver/src/crsf.c
    ${COMPONENTS}/rc_receiver/src/sbus.c
    ${COMPONENTS}/rover/src/rover.c
    ${COMPONENTS}/rover/src/battery_cutoff.c
    ${COMPONENTS}/rover/src/sensor_watch.c
)
target_include_directories(firmware_core PUBLIC
    ${COMPONENTS}/pi_link/include
    ${COMPONENTS}/safety/include
    ${COMPONENTS}/motor_driver/include
    ${COMPONENTS}/encoder/include
    ${COMPONENTS}/imu_bno085/include
    ${COMPONENTS}/battery_ina219/include
    ${COMPONENTS}/bumper/include
    ${COMPONENTS}/rc_receiver/include
    ${COMPONENTS}/rover/include
)
target_compile_options(firmware_core PUBLIC -Wall -Wextra -Werror -Wno-unused-parameter)
# The tests and the sim take the board's numbers from the same header as main.c.
target_include_directories(firmware_core PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/../boards)
target_link_libraries(firmware_core PUBLIC m)

add_executable(firmware_tests test_main.c)
target_link_libraries(firmware_tests firmware_core)

# For the pytest files: frame_tool writes and reads frames, rover_sim runs the
# control tick against a simulated drivetrain.
add_executable(frame_tool frame_tool.c)
target_link_libraries(frame_tool firmware_core)
add_executable(rover_sim rover_sim.c)
target_link_libraries(rover_sim firmware_core)

enable_testing()
add_test(NAME firmware_tests COMMAND firmware_tests)
