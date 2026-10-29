#!/usr/bin/env python3
"""Publish calibrated static transforms from the robot base to sensors."""

import math

import rclpy
from geometry_msgs.msg import TransformStamped
from rclpy.node import Node
from tf2_ros.static_transform_broadcaster import StaticTransformBroadcaster


def quaternion_from_rpy(roll, pitch, yaw):
    cr = math.cos(roll * 0.5)
    sr = math.sin(roll * 0.5)
    cp = math.cos(pitch * 0.5)
    sp = math.sin(pitch * 0.5)
    cy = math.cos(yaw * 0.5)
    sy = math.sin(yaw * 0.5)
    return (
        sr * cp * cy - cr * sp * sy,
        cr * sp * cy + sr * cp * sy,
        cr * cp * sy - sr * sp * cy,
        cr * cp * cy + sr * sp * sy,
    )


class SensorTfBroadcaster(Node):
    def __init__(self):
        super().__init__('sensor_tf_broadcaster')

        self.declare_parameter('base_frame', 'base_footprint')
        self.declare_parameter('publish_base_to_imu', False)
        self.declare_parameter('publish_base_to_laser', False)
        self.declare_parameter('publish_base_to_camera', False)

        for sensor in ('imu', 'laser', 'camera'):
            self.declare_parameter('%s_frame' % sensor, {
                'imu': 'gyro_link',
                'laser': 'laser',
                'camera': 'camera_link',
            }[sensor])
            self.declare_parameter('%s_xyz' % sensor, [0.0, 0.0, 0.0])
            self.declare_parameter('%s_rpy' % sensor, [0.0, 0.0, 0.0])

        self._broadcaster = StaticTransformBroadcaster(self)
        transforms = []
        for sensor in ('imu', 'laser', 'camera'):
            if not self.get_parameter('publish_base_to_%s' % sensor).value:
                continue
            transforms.append(self._make_transform(sensor))

        if transforms:
            self._broadcaster.sendTransform(transforms)
            self.get_logger().info(
                'Published %d calibrated base-to-sensor static transform(s).',
                len(transforms),
            )
        else:
            self.get_logger().warn(
                'No sensor TF published. Set publish_base_to_* true only after '
                'measuring the corresponding sensor mount offsets.'
            )

    def _make_transform(self, sensor):
        xyz = list(self.get_parameter('%s_xyz' % sensor).value)
        rpy = list(self.get_parameter('%s_rpy' % sensor).value)
        if len(xyz) != 3 or len(rpy) != 3:
            raise ValueError('%s_xyz and %s_rpy must each contain 3 values' % (sensor, sensor))
        qx, qy, qz, qw = quaternion_from_rpy(*rpy)

        transform = TransformStamped()
        transform.header.stamp = self.get_clock().now().to_msg()
        transform.header.frame_id = self.get_parameter('base_frame').value
        transform.child_frame_id = self.get_parameter('%s_frame' % sensor).value
        transform.transform.translation.x = float(xyz[0])
        transform.transform.translation.y = float(xyz[1])
        transform.transform.translation.z = float(xyz[2])
        transform.transform.rotation.x = qx
        transform.transform.rotation.y = qy
        transform.transform.rotation.z = qz
        transform.transform.rotation.w = qw
        return transform


def main(args=None):
    rclpy.init(args=args)
    node = SensorTfBroadcaster()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
