"""Cancel navigation actions, then send zero velocity to the base."""

import time

import rclpy
from action_msgs.srv import CancelGoal
from geometry_msgs.msg import Twist


def main(args=None):
    rclpy.init(args=args)
    node = rclpy.create_node('navigation_stop')
    publisher = node.create_publisher(Twist, '/cmd_vel', 10)
    failed = False
    try:
        for action in ('navigate_to_pose', 'navigate_through_poses', 'follow_waypoints'):
            client = node.create_client(CancelGoal, '/%s/_action/cancel_goal' % action)
            if not client.wait_for_service(timeout_sec=5.0):
                node.get_logger().error('Cancel service unavailable: %s' % action)
                failed = True
                node.destroy_client(client)
                continue
            # A zero goal ID and zero timestamp request cancellation of all goals.
            future = client.call_async(CancelGoal.Request())
            rclpy.spin_until_future_complete(node, future, timeout_sec=5.0)
            if not future.done() or future.exception() is not None:
                node.get_logger().error('Cancellation did not complete: %s' % action)
                failed = True
            else:
                response = future.result()
                if response.return_code != CancelGoal.Response.ERROR_NONE:
                    node.get_logger().error(
                        'Cancel request rejected for %s (code %d)' % (action, response.return_code),
                    )
                    failed = True
                else:
                    node.get_logger().info(
                        '%s: %d goal(s) cancelling' % (action, len(response.goals_canceling)),
                    )
            node.destroy_client(client)
        if failed:
            node.get_logger().error('Some action cancellations failed; sending zero velocity.')
        else:
            node.get_logger().info('Navigation cancelled; sending zero velocity.')
    finally:
        deadline = time.monotonic() + 1.0
        while rclpy.ok() and time.monotonic() < deadline:
            publisher.publish(Twist())
            rclpy.spin_once(node, timeout_sec=0.1)
        node.destroy_node()
        rclpy.shutdown()
    if failed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
