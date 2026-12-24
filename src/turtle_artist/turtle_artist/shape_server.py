import math
import time

from geometry_msgs.msg import Twist
from rcl_interfaces.msg import SetParametersResult
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.node import Node
from rclpy.task import Future
from std_msgs.msg import String
from turtlesim.msg import Pose
from turtlesim.srv import SetPen

from artist_interfaces.action import DrawShape
from .common import run
from .geometry import vertices, wrap


class ShapeServer(Node):
    def __init__(self):
        super().__init__('shape_server')
        self.pose = None
        self.last_pose = 0.0
        self.busy = False
        self.active = None
        self.stopping = False
        self.pen_color = None
        self.pen_call = None
        self.velocity = self.create_publisher(Twist, '/turtle1/cmd_vel', 10)
        self.completed = self.create_publisher(String, '/shape_completed', 10)
        self.errors = self.create_publisher(String, '/shape_error', 10)
        self.pen = self.create_client(SetPen, '/turtle1/set_pen')
        self.create_subscription(Pose, '/turtle1/pose', self.on_pose, 10)
        self.add_on_set_parameters_callback(self.validate)
        for key, default in [('linear_speed', 1.0), ('angular_speed', 2.5),
                             ('pen_r', 255), ('pen_g', 255), ('pen_b', 255)]:
            self.declare_parameter(key, default)
        self.server = ActionServer(
            self, DrawShape, '/draw_shape', self.execute,
            goal_callback=self.accept, cancel_callback=self.cancel,
            callback_group=ReentrantCallbackGroup())
        self.create_timer(0.02, self.tick)

    def on_pose(self, pose):
        self.pose = pose
        self.last_pose = time.monotonic()

    def validate(self, params):
        for p in params:
            reason = ''
            if p.name in ('linear_speed', 'angular_speed'):
                if type(p.value) is not float or not math.isfinite(p.value) or p.value <= 0:
                    reason = f'{p.name} must be a finite double greater than zero'
            if p.name in ('pen_r', 'pen_g', 'pen_b'):
                if type(p.value) is not int or not 0 <= p.value <= 255:
                    reason = f'{p.name} must be an integer from 0 to 255'
            if reason:
                self.get_logger().warn('Parameter rejected: ' + reason)
                return SetParametersResult(successful=False, reason=reason)
        return SetParametersResult(successful=True)

    def update_pen(self):
        color = tuple(self.get_parameter('pen_' + c).value for c in 'rgb')
        if self.pen_call is not None and not self.pen_call.done():
            return
        if color != self.pen_color and self.pen.service_is_ready():
            self.pen_call = self.pen.call_async(SetPen.Request(
                r=color[0], g=color[1], b=color[2], width=3, off=0))
            self.pen_color = color

    def reject(self, reason):
        self.get_logger().error(reason)
        self.errors.publish(String(data=reason))
        return GoalResponse.REJECT

    def accept(self, request):
        if request.shape not in ('square', 'triangle'):
            return self.reject(f'Invalid shape name: {request.shape}. Use square or triangle.')
        if not math.isfinite(request.size) or request.size < 0.1:
            return self.reject('Size must be finite and at least 0.1')
        if self.busy:
            return self.reject('Another shape is in progress')
        if self.pose is None or time.monotonic() - self.last_pose > 0.5:
            return self.reject('No fresh turtle1 pose')
        p = self.pose
        points = vertices(p.x, p.y, p.theta, request.shape, request.size)
        if any(not (0.05 < v < 11.03) for point in points for v in point):
            return self.reject('Shape would cross the wall. Reset or choose a smaller size.')
        self.points = points
        self.heading = p.theta
        self.busy = True
        self.stopping = False
        self.get_logger().info(f'Goal accepted: {request.shape} size {request.size}')
        return GoalResponse.ACCEPT

    def cancel(self, handle):
        self.stopping = True
        self.velocity.publish(Twist())
        self.get_logger().warn('Goal cancelled. Stopping turtle1.')
        return CancelResponse.ACCEPT

    async def execute(self, handle):
        # Wait without blocking pose, timer, parameter or cancellation callbacks.
        self.side = 0
        self.progress = 0.0
        self.next_feedback = 0.0
        self.done = Future()
        self.active = handle
        return await self.done

    def finish(self, status, message):
        self.velocity.publish(Twist())
        handle = self.active
        if status == 'success':
            handle.succeed()
            self.completed.publish(String(data=handle.request.shape))
            self.get_logger().info(message)
        elif status == 'cancel':
            handle.canceled()
        else:
            handle.abort()
            self.get_logger().error(message)
        self.active = None
        self.busy = False
        self.done.set_result(DrawShape.Result(success=status == 'success', message=message))

    def feedback(self, percent):
        self.progress = max(self.progress, min(100.0, percent))
        now = time.monotonic()
        if now >= self.next_feedback or percent >= 100:
            self.next_feedback = now + 0.2
            self.active.publish_feedback(DrawShape.Feedback(
                side_number=min(self.side + 1, len(self.points)),
                percent_complete=self.progress))

    def tick(self):
        self.update_pen()
        if self.active is None:
            return
        if self.active.is_cancel_requested:
            self.finish('cancel', 'Drawing cancelled')
            return
        if self.stopping:
            return
        if time.monotonic() - self.last_pose > 0.5:
            self.finish('abort', 'Lost turtle1 pose')
            return
        pose = self.pose
        cmd = Twist()
        turning = self.get_parameter('angular_speed').value
        if self.side == len(self.points):
            # Restore the original heading so the next goal starts predictably.
            error = wrap(self.heading - pose.theta)
            if abs(error) < 0.012:
                self.feedback(100.0)
                self.finish('success', 'Shape completed: ' + self.active.request.shape)
                return
            cmd.angular.z = max(-turning, min(turning, 7 * error))
        else:
            x, y = self.points[self.side]
            dx, dy = x - pose.x, y - pose.y
            remaining = math.hypot(dx, dy)
            error = wrap(math.atan2(dy, dx) - pose.theta)
            fraction = max(0.0, 1.0 - remaining / self.active.request.size)
            self.feedback(100.0 * (self.side + fraction) / len(self.points))
            if remaining < 0.012:
                self.side += 1
            else:
                cmd.angular.z = max(-turning, min(turning, 7 * error))
                if abs(error) < 0.025:
                    speed = self.get_parameter('linear_speed').value
                    cmd.linear.x = min(speed, 6 * remaining)
        self.velocity.publish(cmd)


def main():
    run(ShapeServer)
