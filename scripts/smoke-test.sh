#!/usr/bin/env bash

# ============================================================
# TITLE: BURC Launchpad Production Smoke Test
# DESCRIPTION: Validate the assembled production environment
# AUTHOR: Cole H. Shaigec
# DATE: November 2026
# MAINTAINERS: Boston University Robotics Club
#
# NOTES:
# Production smoke tests must never require or actuate
# physical hardware.
#
# Downstream projects should adapt these tests to their
# application-specific runtime acceptance requirements.
# ============================================================

set -euo pipefail

printf '\n🚀 BURC Launchpad Production Smoke Test\n'
printf '=======================================\n\n'

# Verify package discovery through the installed ROS overlay.
for package in \
    robot_application \
    robot_cpp \
    robot_description \
    robot_bringup
do
    ros2 pkg prefix "$package" >/dev/null

    printf '[PASS] ROS package: %s\n' "$package"
done

# Verify the production Python environment.
 /opt/venv/bin/python -c '
import rclpy
import robot_application
'

printf '[PASS] Production Python imports\n'

# Start the application in simulation mode and capture
# its output for subsequent behavioural verification.
LOG_FILE="$(mktemp)"

ros2 launch robot_bringup bringup_launch.py mode:=sim \
    >"$LOG_FILE" 2>&1 &

LAUNCH_PID=$!

cleanup() {
    kill -INT "$LAUNCH_PID" 2>/dev/null || true
    wait "$LAUNCH_PID" 2>/dev/null || true

    printf '\n--- Application output ---\n'
    cat "$LOG_FILE"

    rm -f "$LOG_FILE"
}

trap cleanup EXIT

# Wait for evidence of successful communication between
# the Python heartbeat publisher and C++ subscriber.
for ((attempt=1; attempt<=30; attempt++)); do
    if ! kill -0 "$LAUNCH_PID" 2>/dev/null; then
        printf '[FAIL] Application terminated unexpectedly.\n' >&2
        exit 1
    fi

    if grep -q 'Received heartbeat' "$LOG_FILE"; then
        printf '[PASS] ROS inter-node communication\n'
        printf '\n[SUCCESS] Production smoke test passed.\n'
        exit 0
    fi

    sleep 1
done

printf '[FAIL] Timed out waiting for heartbeat communication.\n' >&2
exit 1