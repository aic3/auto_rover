cmake_minimum_required(VERSION 3.16)
project(twinrover_navigation)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)

ament_python_install_package(${PROJECT_NAME})

install(DIRECTORY behavior_trees config launch
  DESTINATION share/${PROJECT_NAME})
install(PROGRAMS scripts/lifecycle_up scripts/tilt_guard scripts/goal_guard
  DESTINATION lib/${PROJECT_NAME})

if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  ament_add_pytest_test(test_params test/test_params.py
    APPEND_ENV PYTHONPATH=${CMAKE_CURRENT_SOURCE_DIR})
  ament_add_pytest_test(test_tilt test/test_tilt.py
    APPEND_ENV PYTHONPATH=${CMAKE_CURRENT_SOURCE_DIR})
  # Runs scripts/goal_guard against a stand-in action server, so it needs ROS.
  ament_add_pytest_test(test_goal_guard test/test_goal_guard.py TIMEOUT 120)
  ament_add_pytest_test(test_lifecycle test/test_lifecycle.py
    APPEND_ENV PYTHONPATH=${CMAKE_CURRENT_SOURCE_DIR})
  # Runs scripts/lifecycle_up against real lifecycle nodes, so it needs ROS.
  ament_add_pytest_test(test_lifecycle_up test/test_lifecycle_up.py TIMEOUT 180)
endif()

ament_package()
