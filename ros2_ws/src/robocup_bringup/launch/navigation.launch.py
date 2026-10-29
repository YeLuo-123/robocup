"""Localize on a saved map and run Nav2 against existing robot drivers."""

from pathlib import Path

import yaml

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument, GroupAction, IncludeLaunchDescription, OpaqueFunction,
)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node, SetRemap
from launch_ros.substitutions import FindPackageShare


def validate_map(context):
    map_path = Path(LaunchConfiguration('map').perform(context)).expanduser()
    if not map_path.is_file():
        raise RuntimeError('Saved map YAML does not exist: %s' % map_path)
    with map_path.open(encoding='utf-8') as stream:
        metadata = yaml.safe_load(stream)
    if not isinstance(metadata, dict) or not metadata.get('image'):
        raise RuntimeError('Map YAML must specify an image: %s' % map_path)
    image_path = Path(metadata['image']).expanduser()
    if not image_path.is_absolute():
        image_path = map_path.parent / image_path
    if not image_path.is_file():
        raise RuntimeError('Map image does not exist: %s' % image_path)
    return []


def generate_launch_description():
    # Import on the robot, where Nav2 is installed. Argument discovery and map
    # validation can still be inspected on the operator computer.
    from nav2_common.launch import RewrittenYaml

    package_share = FindPackageShare('robocup_bringup')
    nav2_share = FindPackageShare('nav2_bringup')
    configured_params = RewrittenYaml(
        source_file=LaunchConfiguration('params_file'),
        param_rewrites={
            'set_initial_pose': LaunchConfiguration('set_initial_pose'),
            'initial_pose.x': LaunchConfiguration('initial_pose_x'),
            'initial_pose.y': LaunchConfiguration('initial_pose_y'),
            'initial_pose.yaw': LaunchConfiguration('initial_pose_yaw'),
        },
        convert_types=True,
    )
    common_arguments = {
        'use_sim_time': LaunchConfiguration('use_sim_time'),
        'autostart': LaunchConfiguration('autostart'),
        'params_file': configured_params,
        'use_composition': 'False',
    }
    return LaunchDescription([
        DeclareLaunchArgument('map', description='Absolute path to the saved map YAML.'),
        DeclareLaunchArgument('params_file', default_value=PathJoinSubstitution([
            package_share, 'config', 'nav2_params.yaml',
        ])),
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('autostart', default_value='true'),
        DeclareLaunchArgument('start_navigation', default_value='true'),
        DeclareLaunchArgument('start_odom_tf', default_value='false'),
        DeclareLaunchArgument('start_sensor_tf', default_value='false'),
        DeclareLaunchArgument('sensor_config', default_value=PathJoinSubstitution([
            package_share, 'config', 'sensor_mounts.yaml',
        ])),
        DeclareLaunchArgument('set_initial_pose', default_value='false'),
        DeclareLaunchArgument('initial_pose_x', default_value='0.0'),
        DeclareLaunchArgument('initial_pose_y', default_value='0.0'),
        DeclareLaunchArgument('initial_pose_yaw', default_value='0.0'),
        DeclareLaunchArgument('cmd_vel_topic', default_value='/cmd_vel'),
        OpaqueFunction(function=validate_map),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(PathJoinSubstitution([
                package_share, 'launch', 'robot_bringup.launch.py',
            ])),
            launch_arguments={
                'start_odom_tf': LaunchConfiguration('start_odom_tf'),
                'start_sensor_tf': LaunchConfiguration('start_sensor_tf'),
                'sensor_config': LaunchConfiguration('sensor_config'),
                'use_sim_time': LaunchConfiguration('use_sim_time'),
            }.items(),
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(PathJoinSubstitution([
                nav2_share, 'launch', 'localization_launch.py',
            ])),
            launch_arguments={
                **common_arguments, 'map': LaunchConfiguration('map'),
            }.items(),
        ),
        GroupAction([
            SetRemap(src='cmd_vel', dst='/cmd_vel_nav'),
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(PathJoinSubstitution([
                    nav2_share, 'launch', 'navigation_launch.py',
                ])),
                launch_arguments=common_arguments.items(),
            ),
        ], condition=IfCondition(LaunchConfiguration('start_navigation'))),
        Node(
            package='nav2_velocity_smoother', executable='velocity_smoother',
            name='velocity_smoother', output='screen',
            condition=IfCondition(LaunchConfiguration('start_navigation')),
            parameters=[configured_params, {
                'use_sim_time': LaunchConfiguration('use_sim_time'),
            }],
            remappings=[
                ('cmd_vel', '/cmd_vel_nav'),
                ('cmd_vel_smoothed', LaunchConfiguration('cmd_vel_topic')),
            ],
        ),
        Node(
            package='nav2_lifecycle_manager', executable='lifecycle_manager',
            name='lifecycle_manager_velocity', output='screen',
            condition=IfCondition(LaunchConfiguration('start_navigation')),
            parameters=[{
                'use_sim_time': LaunchConfiguration('use_sim_time'),
                'autostart': LaunchConfiguration('autostart'),
                'node_names': ['velocity_smoother'],
            }],
        ),
    ])
