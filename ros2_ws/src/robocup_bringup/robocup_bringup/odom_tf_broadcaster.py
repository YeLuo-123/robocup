#!/usr/bin/env python3
"""Publish odom -> base TF from the wheel odometry message.

The Wheeltec base driver currently publishes /odom but does not publish the
corresponding TF.  This node bridges that interface without sending any
velocity command to the robot.
"""

import rclpy
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from tf2_ros import TransformBroadcaster


class OdomTfBroadcaster(Node):
    def __init__(self):
        super().__init__('odom_tf_broadcaster')

        self.declare_parameter('odom_topic', '/odom')
        self.declare_parameter('parent_frame', '')
        self.declare_parameter('child_frame', '')
        self.declare_parameter('use_message_frames', True)
        # The Wheeltec driver stores accumulated yaw (radians), not height,
        # in pose.position.z. Keep the ground robot's odometry TF planar.
        self.declare_parameter('zero_z', True)

        odom_topic = self.get_parameter('odom_topic').value
        qos = QoSProfile(
            history=HistoryPolicy.KEEP_LAST,
            depth=20,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.VOLATILE,
        )
        self._broadcaster = TransformBroadcaster(self)
        self._last_frames = None
        self._warned_nonzero_z = False
        self.create_subscription(Odometry, odom_topic, self._on_odom, qos)
        self.get_logger().info('Bridging %s to TF; no /cmd_vel is published.' % odom_topic)

    def _on_odom(self, msg: Odometry) -> None:
        use_message_frames = self.get_parameter('use_message_frames').value
        parent = self.get_parameter('parent_frame').value
        child = self.get_parameter('child_frame').value
        if use_message_frames or not parent:
            parent = msg.header.frame_id or 'odom_combined'
        if use_message_frames or not child:
            child = msg.child_frame_id or 'base_footprint'

        frames = (parent, child)
        if frames != self._last_frames:
            self.get_logger().info('Publishing TF %s -> %s' % frames)
            self._last_frames = frames

        tf = TransformStamped()
        tf.header.stamp = msg.header.stamp
        if tf.header.stamp.sec == 0 and tf.header.stamp.nanosec == 0:
            tf.header.stamp = self.get_clock().now().to_msg()
        tf.header.frame_id = parent
        tf.child_frame_id = child
        tf.transform.translation.x = msg.pose.pose.position.x
        tf.transform.translation.y = msg.pose.pose.position.y
        if self.get_parameter('zero_z').value:
            tf.transform.translation.z = 0.0
            if abs(msg.pose.pose.position.z) > 1e-6 and not self._warned_nonzero_z:
                self.get_logger().warn(
                    'Ignoring odometry position.z=%.3f for planar TF; '
                    'the Wheeltec driver stores accumulated yaw in this field.'
                    % msg.pose.pose.position.z
                )
                self._warned_nonzero_z = True
        else:
            tf.transform.translation.z = msg.pose.pose.position.z
        tf.transform.rotation = msg.pose.pose.orientation
        self._broadcaster.sendTransform(tf)


def main(args=None):
    rclpy.init(args=args)
    node = OdomTfBroadcaster()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
