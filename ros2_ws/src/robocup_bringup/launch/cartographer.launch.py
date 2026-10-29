from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    package_share = FindPackageShare('robocup_bringup')
    bringup_launch = PathJoinSubstitution([
        package_share, 'launch', 'robot_bringup.launch.py'
    ])
    configuration_directory = PathJoinSubstitution([
        package_share, 'config'
    ])

    return LaunchDescription([
        DeclareLaunchArgument('scan_topic', default_value='/scan'),
        DeclareLaunchArgument('imu_topic', default_value='/imu/data_raw'),
        DeclareLaunchArgument('odom_topic', default_value='/odom'),
        DeclareLaunchArgument('start_odom_tf', default_value='false'),
        DeclareLaunchArgument(
            'start_sensor_tf', default_value='false',
            description='Enable only after sensor_mounts.yaml is calibrated.'
        ),
        DeclareLaunchArgument('sensor_config', default_value=PathJoinSubstitution([
            package_share, 'config', 'sensor_mounts.yaml'
        ])),
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('configuration_directory', default_value=configuration_directory),
        DeclareLaunchArgument('configuration_basename', default_value='cartographer.lua'),
        DeclareLaunchArgument('resolution', default_value='0.05'),
        DeclareLaunchArgument('publish_period_sec', default_value='1.0'),
        DeclareLaunchArgument('start_cartographer', default_value='true'),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(bringup_launch),
            launch_arguments={
                'odom_topic': LaunchConfiguration('odom_topic'),
                'start_odom_tf': LaunchConfiguration('start_odom_tf'),
                'start_sensor_tf': LaunchConfiguration('start_sensor_tf'),
                'sensor_config': LaunchConfiguration('sensor_config'),
                'use_sim_time': LaunchConfiguration('use_sim_time'),
            }.items(),
        ),
        Node(
            package='cartographer_ros',
            executable='cartographer_node',
            name='cartographer_node',
            output='screen',
            condition=IfCondition(LaunchConfiguration('start_cartographer')),
            arguments=[
                '-configuration_directory', LaunchConfiguration('configuration_directory'),
                '-configuration_basename', LaunchConfiguration('configuration_basename'),
            ],
            remappings=[
                ('scan', LaunchConfiguration('scan_topic')),
                ('imu', LaunchConfiguration('imu_topic')),
                ('odom', LaunchConfiguration('odom_topic')),
            ],
            parameters=[{'use_sim_time': LaunchConfiguration('use_sim_time')}],
        ),
        Node(
            package='cartographer_ros',
            executable='cartographer_occupancy_grid_node',
            name='cartographer_occupancy_grid_node',
            output='screen',
            condition=IfCondition(LaunchConfiguration('start_cartographer')),
            arguments=[
                '-resolution', LaunchConfiguration('resolution'),
                '-publish_period_sec', LaunchConfiguration('publish_period_sec'),
            ],
            parameters=[{'use_sim_time': LaunchConfiguration('use_sim_time')}],
        ),
    ])
