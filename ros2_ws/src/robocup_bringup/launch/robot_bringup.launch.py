from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    package_share = FindPackageShare('robocup_bringup')
    sensor_config = PathJoinSubstitution([
        package_share, 'config', 'sensor_mounts.yaml'
    ])

    return LaunchDescription([
        DeclareLaunchArgument(
            'odom_topic', default_value='/odom',
            description='Wheel odometry topic from the base driver.'
        ),
        DeclareLaunchArgument(
            'start_odom_tf', default_value='true',
            description='Bridge the wheel odometry message to odom->base TF.'
        ),
        DeclareLaunchArgument(
            'start_sensor_tf', default_value='false',
            description='Publish calibrated base-to-sensor static TFs.'
        ),
        DeclareLaunchArgument(
            'sensor_config', default_value=sensor_config,
            description='YAML file containing measured sensor mount offsets.'
        ),
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument(
            'zero_odom_z', default_value='true',
            description='Ground-plane odom TF; Wheeltec position.z encodes yaw, not height.'
        ),

        Node(
            package='robocup_bringup',
            executable='odom_tf_broadcaster',
            name='odom_tf_broadcaster',
            output='screen',
            condition=IfCondition(LaunchConfiguration('start_odom_tf')),
            parameters=[{
                'odom_topic': LaunchConfiguration('odom_topic'),
                'zero_z': LaunchConfiguration('zero_odom_z'),
                'use_sim_time': LaunchConfiguration('use_sim_time'),
            }],
        ),
        Node(
            package='robocup_bringup',
            executable='sensor_tf_broadcaster',
            name='sensor_tf_broadcaster',
            output='screen',
            condition=IfCondition(LaunchConfiguration('start_sensor_tf')),
            parameters=[
                LaunchConfiguration('sensor_config'),
                {'use_sim_time': LaunchConfiguration('use_sim_time')},
            ],
        ),
    ])
