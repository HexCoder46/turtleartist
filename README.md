# Turtle Artist · ROS 2 Humble

A square or triangle starts as one action goal. Four Python nodes control two turtles, publish the frames and measure the drawing session. The separate artist_interfaces package uses ROS interface generation to make Python types from .action and .srv definitions.

## Run evidence

[Watch or download the demo](evidence/demo.mp4) · [ROS doctor output](evidence/doctor.txt) · [Recorded square run](bags/square)

### ROS graph

![Active nodes and topic connections in rqt_graph](evidence/rqt-graph.png)

### TF frames

![world is the parent of turtle1 and turtle2](evidence/tf-tree.png)

## Run the existing build

On the Mac, enter the same container in **each** terminal.

```bash
docker exec -it humble_dev /bin/bash
```

In each container shell run the following. Domain 63 isolates this demo from other turtlesim sessions.

```bash
cd /root/turtle_artist_ws
export ROS_DOMAIN_ID=63
source install/setup.bash
```

In terminal A start the five processes. Keep this terminal open. The Mac's X11 display must be running for the window.

```bash
ros2 launch turtle_artist artist.launch.py linear_speed:=0.7
```

In B, wait for both turtles to appear, then send a goal. Size means the length of one side in turtlesim units.

```bash
ros2 action send_goal /draw_shape artist_interfaces/action/DrawShape "{shape: square, size: 3.0}" --feedback
```

In C, while the turtle is drawing, change speed and turn the white pen magenta. Leave B visible so you can see feedback.

```bash
ros2 param set /shape_server linear_speed 1.8
ros2 param set /shape_server pen_g 0
```

After success, ask for totals in C. The distance should be close to 12 units.

```bash
ros2 service call /get_stats artist_interfaces/srv/GetStats "{}"
ros2 topic echo /distance_travelled --once
```

Send this in B, then cancel from C during motion.

```bash
ros2 action send_goal /draw_shape artist_interfaces/action/DrawShape "{shape: triangle, size: 3.0}" --feedback
```

```bash
ros2 service call /draw_shape/_action/cancel_goal action_msgs/srv/CancelGoal "{}"
ros2 service call /get_stats artist_interfaces/srv/GetStats "{}"
```

The empty cancellation request targets every active goal on this action. The server permits just one. B should print CANCELED. The partial distance remains in the total but the shape count stays unchanged. Stop the launch with Ctrl+C in A and relaunch for a fresh session.

## Clean build from the archive

Extract the archive, then use a new Ubuntu workspace containing this README and src/. Run these commands from that workspace root in a fresh Humble shell. In the existing container a separate clean build can be made by copying only src/ to a new directory. Keep the build mode consistent across builds.

```bash
source /opt/ros/humble/setup.bash
rosdep install --from-paths src --ignore-src --rosdistro humble -y
colcon build --symlink-install
source install/setup.bash
python3 -m pytest -q src/turtle_artist/test
export ROS_DOMAIN_ID=63
ros2 launch turtle_artist artist.launch.py
```

## How the code works

Read src/turtle_artist/turtle_artist/stats_node.py first. The ROS executor calls on_pose each time a new pose arrives. The first reading establishes a starting point. Later readings add the straight-line distance from the previous position. The node saves the total on self so the next callback can use it. GetStats returns the saved values. A separate subscription increments the count only when /shape_completed receives a shape name.

In geometry.py, vertices computes the target corners relative to the turtle's starting position and heading. A square turns through 90 degrees at each corner. An equilateral triangle turns through 120 degrees. The final point is exactly the start.

In shape_server.py, accept checks the request. execute waits for a result while tick runs every 0.02 seconds. Each tick reads the latest pose and speed, turns toward the next corner and moves when aligned. The turtle slows near a corner. The server restores the starting heading before reporting success. A cancellation publishes an immediate zero Twist and prevents further movement commands. Pen changes use the /turtle1/set_pen service.

In broadcaster.py, each pose becomes a transform from world to the corresponding turtle. In follower.py, lookup_transform('turtle2', 'turtle1', ...) answers “Where is turtle1 from turtle2's point of view?” The follower turns toward it, approaches when far away and backs up when too close. Its pen is off.

## Parameters

| Node | Name | Default | Meaning |
|---|---|---:|---|
| shape_server | linear_speed | 1.0 | Positive double, maximum forward units/s. Launch argument overrides YAML. |
| shape_server | angular_speed | 2.5 | Positive double, maximum rad/s |
| shape_server | pen_r | 255 | Red, integer 0–255 |
| shape_server | pen_g | 255 | Green, integer 0–255 |
| shape_server | pen_b | 255 | Blue, integer 0–255 |
| follower | standoff | 1.25 | Target gap in simulator units, read at startup |

Use decimals for doubles. The five server settings can change during a goal. Test validation with the following.

```bash
ros2 param set /shape_server linear_speed 0.0
ros2 param set /shape_server pen_r 300
ros2 action send_goal /draw_shape artist_interfaces/action/DrawShape "{shape: circle, size: 1.0}"
```

ROS rejected goals have no action result payload. For the reason, watch the launch log or start `ros2 topic echo /shape_error` before sending the invalid goal. Accepted goals return success and message. Feedback includes the current side and percentage of path covered. Progress can pause during turns.

## Inspection and bag replay

Run each tool in a sourced demo terminal. Use rqt_graph to inspect nodes and topics. The TF command generates a PDF. rqt_console shows log severity.

```bash
ros2 run rqt_graph rqt_graph
ros2 run tf2_tools view_frames
ros2 run rqt_console rqt_console
ros2 doctor
```

Record a new run in another terminal before sending a goal. Stop recording with Ctrl+C after completion.

```bash
ros2 bag record -o bags/new_run /turtle1/pose /turtle2/pose /turtle1/cmd_vel /turtle2/cmd_vel /tf /shape_completed /distance_travelled /parameter_events
```

The included bags/square contains 4,493 messages over 12.68 s. Replay on a different domain to keep recorded commands out of the live demo. In one sourced terminal start the listener, then play from a second sourced terminal.

```bash
ROS_DOMAIN_ID=64 ros2 topic echo /shape_completed std_msgs/msg/String --once
```

```bash
ros2 bag info bags/square
ROS_DOMAIN_ID=64 ros2 bag play bags/square
```

Expect data: square. This replays topic traffic. It does not reconstruct service calls or open a simulator window.

## Verified in humble_dev

- rosdep reported all dependencies installed. A clean symlink build finished both packages. Three geometry tests passed.
- Offscreen turtlesim completed a size-2 square with 100% feedback. GetStats returned 7.956248041112418 units and one shape. A size-1.5 triangle also succeeded. Cancelling another square left both velocities zero and two completed shapes.
- Recorded and replayed the square. A separate subscriber received the completion message.
- ros2 doctor summary: `All 5 checks passed`. Warnings listed available package updates and missing published versions for the two local packages.

## Limits

One goal at a time. The minimum side is 0.1. Goals crossing the simulator margins are rejected. Corner tolerance and sampled poses make measured lengths approximate. Teleports count as movement. The follower aims for a gap, not guaranteed collision avoidance at extreme speed or against walls. Restart the launch after resetting turtlesim because reset removes turtle2. Session counts reset when stats_node restarts.
