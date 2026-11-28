"""
BURC Launchpad — System-Level Composition

Defines the constituent ROS processes and their
system-level runtime configuration.

Individual processes construct their own internal
dependencies through their respective composition roots.
"""

from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription(
        [
            Node(
                package="robot_application",
                executable="heartbeat",
                output="screen",
            ),
            Node(
                package="robot_cpp",
                executable="heartbeat_monitor",
                output="screen",
            ),
        ]
    )
