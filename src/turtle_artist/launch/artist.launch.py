import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    config = os.path.join(get_package_share_directory('turtle_artist'), 'config', 'params.yaml')
    speed = ParameterValue(LaunchConfiguration('linear_speed'), value_type=float)
    actions = [
        DeclareLaunchArgument('linear_speed', default_value='1.0'),
        Node(package='turtlesim', executable='turtlesim_node', output='screen'),
    ]
    for name in ('stats_node', 'broadcaster', 'follower', 'shape_server'):
        params = [config]
        if name == 'shape_server':
            params.append({'linear_speed': speed})
        actions.append(Node(package='turtle_artist', executable=name,
                            parameters=params, output='screen'))
    return LaunchDescription(actions)
