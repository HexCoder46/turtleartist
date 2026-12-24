import math
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.time import Time
from tf2_ros import Buffer, TransformListener, TransformException
from turtlesim.srv import Spawn, SetPen
from .common import run


class Follower(Node):
    def __init__(self):
        super().__init__('follower')
        self.gap = self.declare_parameter('standoff', 1.25).value
        self.buffer = Buffer()
        self.listener = TransformListener(self.buffer, self)
        self.velocity = self.create_publisher(Twist, '/turtle2/cmd_vel', 10)
        self.spawn = self.create_client(Spawn, '/spawn')
        self.pen = self.create_client(SetPen, '/turtle2/set_pen')
        self.spawn_request = None
        self.pen_request = None
        self.create_timer(0.04, self.follow)

    def follow(self):
        if not self.pen.service_is_ready():
            if self.spawn_request is None and self.spawn.service_is_ready():
                self.spawn_request = self.spawn.call_async(
                    Spawn.Request(x=2.0, y=2.0, theta=0.0, name='turtle2'))
            return
        if self.pen_request is None:
            self.pen_request = self.pen.call_async(SetPen.Request(off=1))
        if not self.pen_request.done():
            return
        cmd = Twist()
        try:
            # The artist's position expressed in the follower's own coordinates.
            tf = self.buffer.lookup_transform('turtle2', 'turtle1', Time())
            age = self.get_clock().now() - Time.from_msg(tf.header.stamp)
            if age.nanoseconds < 500_000_000:
                point = tf.transform.translation
                error = math.hypot(point.x, point.y) - self.gap
                angle = math.atan2(point.y, point.x)
                cmd.angular.z = max(-5.0, min(5.0, 5.0 * angle))
                if abs(error) > 0.04:
                    cmd.linear.x = max(-3.0, min(4.0, 3.0 * error)) * max(0.0, math.cos(angle))
        except TransformException:
            pass
        self.velocity.publish(cmd)


def main():
    run(Follower)
