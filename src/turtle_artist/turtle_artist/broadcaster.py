import math
from functools import partial
from geometry_msgs.msg import TransformStamped
from rclpy.node import Node
from tf2_ros import TransformBroadcaster
from turtlesim.msg import Pose
from .common import run


class Broadcaster(Node):
    def __init__(self):
        super().__init__('broadcaster')
        self.tf = TransformBroadcaster(self)
        for name in ('turtle1', 'turtle2'):
            self.create_subscription(Pose, f'/{name}/pose', partial(self.broadcast, name), 10)

    def broadcast(self, name, pose):
        transform = TransformStamped()
        transform.header.stamp = self.get_clock().now().to_msg()
        transform.header.frame_id = 'world'
        transform.child_frame_id = name
        transform.transform.translation.x = float(pose.x)
        transform.transform.translation.y = float(pose.y)
        transform.transform.rotation.z = math.sin(pose.theta / 2)
        transform.transform.rotation.w = math.cos(pose.theta / 2)
        self.tf.sendTransform(transform)


def main():
    run(Broadcaster)
