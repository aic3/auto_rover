cmake_minimum_required(VERSION 3.16)
project(twinrover_description)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)

ament_python_install_package(${PROJECT_NAME})

install(DIRECTORY urdf launch profiles
  DESTINATION share/${PROJECT_NAME})

ament_package()
