"""Regression tests for Wheeltec yaw incorrectly treated as TF height."""

import math
import unittest
from types import SimpleNamespace

from nav_msgs.msg import Odometry

from robocup_bringup.odom_tf_broadcaster import OdomTfBroadcaster


class Logger:
    def info(self, message):
        pass

    def warn(self, message):
        pass


class BridgeFixture:
    def __init__(self, zero_z):
        self.parameters = {
            'zero_z': zero_z,
            'use_message_frames': True,
            'parent_frame': '',
            'child_frame': '',
        }
        self._last_frames = None
        self._warned_nonzero_z = False
        self.transforms = []
        self._broadcaster = SimpleNamespace(sendTransform=self.transforms.append)

    def get_parameter(self, name):
        return SimpleNamespace(value=self.parameters[name])

    def get_logger(self):
        return Logger()


class PlanarOdometryTests(unittest.TestCase):
    def make_message(self):
        message = Odometry()
        message.header.stamp.sec = 123
        message.header.frame_id = 'odom_combined'
        message.child_frame_id = 'base_footprint'
        message.pose.pose.position.x = -0.208
        message.pose.pose.position.y = 3.297
        message.pose.pose.position.z = 11.02660846710205
        message.pose.pose.orientation.z = math.sin(message.pose.pose.position.z / 2)
        message.pose.pose.orientation.w = math.cos(message.pose.pose.position.z / 2)
        return message

    def test_accumulated_yaw_is_not_published_as_height(self):
        bridge = BridgeFixture(zero_z=True)
        message = self.make_message()
        OdomTfBroadcaster._on_odom(bridge, message)
        transform = bridge.transforms[-1]
        self.assertEqual(transform.transform.translation.z, 0.0)
        self.assertEqual(transform.transform.translation.x, message.pose.pose.position.x)
        self.assertEqual(transform.transform.translation.y, message.pose.pose.position.y)
        self.assertEqual(transform.transform.rotation, message.pose.pose.orientation)
        self.assertEqual(transform.header, message.header)
        self.assertEqual(transform.child_frame_id, message.child_frame_id)
        self.assertEqual(message.pose.pose.position.z, 11.02660846710205)

    def test_height_passthrough_can_be_enabled_for_other_drivers(self):
        bridge = BridgeFixture(zero_z=False)
        message = self.make_message()
        OdomTfBroadcaster._on_odom(bridge, message)
        self.assertEqual(bridge.transforms[-1].transform.translation.z, message.pose.pose.position.z)


if __name__ == '__main__':
    unittest.main()
