cmake_minimum_required(VERSION 3.8)
project(artist_interfaces)
find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
rosidl_generate_interfaces(${PROJECT_NAME}
  "action/DrawShape.action"
  "srv/GetStats.srv")
ament_export_dependencies(rosidl_default_runtime)
ament_package()
