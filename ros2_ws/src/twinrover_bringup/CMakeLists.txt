cmake_minimum_required(VERSION 3.16)
project(twinrover_bringup)

find_package(ament_cmake REQUIRED)

install(DIRECTORY config launch foxglove record
  DESTINATION share/${PROJECT_NAME})

# Point Fast DDS at config/fastdds.xml in every terminal that sources the workspace.
ament_environment_hooks(env-hooks/fastdds.dsv.in env-hooks/fastdds.sh.in)

ament_package()
