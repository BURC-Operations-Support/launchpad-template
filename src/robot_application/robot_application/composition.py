"""
BURC Launchpad — Composition Root

Constructs concrete dependencies and assembles them
into a complete application.
"""

from rclpy.executors import Executor, SingleThreadedExecutor

from robot_application.application import Application
from robot_application.execution_mode import ExecutionMode
from robot_application.nodes.heartbeat import HeartbeatNode
from robot_application.services.heartbeat import HeartbeatService


def compose(mode: ExecutionMode) -> Application:
    """Construct and return the complete application."""
    print(f"[INFO] Execution mode: {mode.value}")

    # Application services
    heartbeat_service: HeartbeatService = HeartbeatService()

    # ROS infrastructure
    heartbeat_node: HeartbeatNode = HeartbeatNode(
        service=heartbeat_service,
        period=1.0,
    )

    executor: Executor = SingleThreadedExecutor()

    # Application assembly
    application: Application = Application(
        nodes=[heartbeat_node],
        executor=executor,
    )

    return application
