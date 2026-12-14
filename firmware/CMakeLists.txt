# The ESP32-S3 firmware (ESP-IDF v6.1). firmware/README.md has the steps:
#
#     idf.py set-target esp32s3 && idf.py build flash monitor
#
# The version goes into every FIRMWARE frame (docs/base-protocol.md). Bump it
# with each change that reaches a rover.
cmake_minimum_required(VERSION 3.22)
set(PROJECT_VER "0.1.0")
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(twinrover_firmware)
