cmake_minimum_required(VERSION 3.16)
project(twinrover_bringup)

find_package(ament_cmake REQUIRED)

install(DIRECTORY config launch foxglove record
  DESTINATION share/${PROJECT_NAME})

ament_package()
