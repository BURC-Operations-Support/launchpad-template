"""
BURC Launchpad — Application Entry Point

Establishes the runtime context and manages the
application's outermost lifecycle.
"""

import rclpy
from rclpy.executors import ExternalShutdownException

from robot_application.application import Application
from robot_application.composition import compose


def main() -> None:
    rclpy.init()

    try:
        application: Application = compose()

        try:
            application.run()
        except KeyboardInterrupt, ExternalShutdownException:
            pass
        finally:
            application.shutdown()

    finally:
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
