import math
from rclpy.node import Node
from std_msgs.msg import Float64, String
from turtlesim.msg import Pose
from artist_interfaces.srv import GetStats
from .common import run


class StatsNode(Node):
    def __init__(self):
        super().__init__('stats_node')
        self.previous = None
        self.distance = 0.0
        self.count = 0
        self.distance_pub = self.create_publisher(Float64, '/distance_travelled', 10)
        self.create_subscription(Pose, '/turtle1/pose', self.on_pose, 10)
        self.create_subscription(String, '/shape_completed', self.on_completion, 10)
        self.create_service(GetStats, '/get_stats', self.get_stats)

    def on_pose(self, pose):
        current = (pose.x, pose.y)
        if self.previous is not None:
            self.distance += math.dist(self.previous, current)
        self.previous = current
        self.distance_pub.publish(Float64(data=self.distance))

    def on_completion(self, msg):
        self.count += 1
        self.get_logger().info(f'Completed {msg.data}, total {self.count}')

    def get_stats(self, request, response):
        response.total_distance = self.distance
        response.shapes_drawn = self.count
        return response


def main():
    run(StatsNode)
