idf_component_register(
    SRCS "main.c"
    INCLUDE_DIRS "." "../boards"
    REQUIRES pi_link safety motor_driver encoder imu_bno085 battery_ina219 bumper rc_receiver rover
             esp_driver_i2c esp_timer esp_system freertos
)

# The version from the top CMakeLists.txt, and the commit this was built
# from, with "+" if the firmware folder had changes, for the FIRMWARE frame.
# Both are read when CMake configures, so run `idf.py reconfigure` after a
# commit if you build without a clean.
idf_build_get_property(version PROJECT_VER)
string(REPLACE "." ";" parts "${version}")
list(GET parts 0 major)
list(GET parts 1 minor)
list(GET parts 2 patch)
execute_process(
    COMMAND git -c safe.directory=* rev-parse --short=8 HEAD
    WORKING_DIRECTORY ${CMAKE_CURRENT_LIST_DIR}
    OUTPUT_VARIABLE commit OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET RESULT_VARIABLE git_failed)
if(git_failed OR commit STREQUAL "")
    set(commit "unknown")
else()
    execute_process(
        COMMAND git -c safe.directory=* diff --quiet HEAD -- .
        WORKING_DIRECTORY ${CMAKE_CURRENT_LIST_DIR}/..
        RESULT_VARIABLE changed ERROR_QUIET)
    if(changed EQUAL 1)
        string(APPEND commit "+")
    endif()
endif()
target_compile_definitions(${COMPONENT_LIB} PRIVATE
    FIRMWARE_MAJOR=${major} FIRMWARE_MINOR=${minor} FIRMWARE_PATCH=${patch} FIRMWARE_COMMIT="${commit}")
