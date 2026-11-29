# ============================================================
# BURC Launchpad — Project Makefile
# ============================================================
#
# TITLE: BURC Launchpad Template Makefile
# AUTHOR: Cole H. Shaigec
# DATE: November 2026
# MAINTAINERS: Boston University Robotics Club
# This Makefile provides a standardized command-line interface
# for developing, building, testing, and running BURC projects.
#
# Design principles:
#   - Contributors should not need detailed Docker knowledge.
#   - Commands should work both on the host and inside the
#     Launchpad Dev Container wherever practical.
#   - Complex implementation logic belongs in scripts/ rather
#     than directly in Makefile recipes.
#   - Shared infrastructure targets should remain consistent
#     across BURC projects.
#
# ============================================================


.DEFAULT_GOAL := help

.PHONY: help liftoff preflight setup format fix format-check \
        lint analyze check build test run sim run-hardware clean \
		update-platform ci


# ============================================================
# Launchpad branding
# ============================================================

ORANGE := \033[38;5;208m
BOLD   := \033[1m
RESET  := \033[0m

# ============================================================
# Application configuration
# ============================================================

APP_PACKAGE := robot_bringup
APP_LAUNCH  := bringup_launch.py


# ============================================================
# Static analysis configuration
# ============================================================

# Maximum concurrent C/C++ static analysis workers.
# Override on machines with sufficient CPU and memory.
LAUNCHPAD_ANALYSIS_JOBS ?= 2

# ============================================================
# Execution environment
# ============================================================

# Project commands execute inside the standardized Launchpad
# environment, irrespective of where Make is invoked.
#
# Liftoff establishes the ROS and Python execution environment
# before transferring control to the requested command.

ifeq ($(LAUNCHPAD_ENV),development)
    RUN := /usr/local/bin/liftoff
    IN_CONTAINER := true
else
    RUN := docker compose exec -T dev /usr/local/bin/liftoff
    IN_CONTAINER := false
endif
\
# ============================================================
# Developer guidance
# ============================================================

help:
	@printf '\n%b🚀 BURC Launchpad%b\n' "$(BOLD)$(ORANGE)" "$(RESET)"
	@printf '%b=================%b\n' "$(ORANGE)" "$(RESET)"
	@printf '\nGetting started:\n'
	@printf '  make liftoff PROJECT=<id>  Initialize a new project on the host\n'
	@printf '  make preflight        Verify environment readiness\n'
	@printf '  make setup            Install project dependencies\n'
	@printf '\nDevelopment:\n'
	@printf '  make format           Automatically format source code\n'
	@printf '  make fix              Apply safe automatic lint fixes\n'
	@printf '  make format-check     Verify source code formatting\n'
	@printf '  make lint             Identify code quality violations\n'
	@printf '  make check            Execute static quality checks\n'
	@printf '  make build            Build the ROS workspace\n'
	@printf '  make test             Execute automated tests\n'
	@printf '  make run              Start the robot application\n'
	@printf '\nMaintenance:\n'
	@printf '  make clean            Remove generated build artifacts\n'
	@printf '  make update-platform  Upgrade Launchpad (host only)\n'
	@printf '  make ci		 	     Run continuous integration workflow\n'
	@printf '\n'

# ============================================================
# One-time project initialization
# ============================================================

# Pass literal Make arguments through the environment to the host initializer.
override PROJECT := $(value PROJECT)
override DISPLAY_NAME := $(value DISPLAY_NAME)
override DRY_RUN := $(value DRY_RUN)

liftoff: export PROJECT := $(PROJECT)
liftoff: export DISPLAY_NAME := $(DISPLAY_NAME)
liftoff: export DRY_RUN := $(DRY_RUN)

liftoff:
	@python3 scripts/initialize_project.py

# ============================================================
# Environment diagnostics
# ============================================================

# Inspect the development environment and report configuration
# problems alongside actionable remediation instructions.
#
# This operation is non-destructive and does not modify the
# development environment.
preflight:
	@bash scripts/preflight.sh


# ============================================================
# Environment provisioning
# ============================================================

setup:
ifeq ($(IN_CONTAINER),false)
	@docker compose up -d --build dev
endif
	@$(RUN) bash scripts/setup.sh

# ============================================================
# Static analysis and code quality
# ============================================================

# Apply standardized Python and C/C++ formatting.
format:
	@$(RUN) ruff format src scripts tests
	@$(RUN) bash scripts/cpp-format.sh

# Apply safe automated Python linting fixes.
fix:
	@$(RUN) ruff check --fix src scripts tests

# Verify formatting without modifying source files.
format-check:
	@$(RUN) ruff format --check src scripts tests
	@$(RUN) bash scripts/cpp-format.sh --check

# Perform static analysis without modifying source files.
lint:
	@$(RUN) ruff check src scripts tests
	@$(RUN) pyright

# Computationally intensive C/C++ static analysis.
# Requires compilation databases generated by make build.
analyze:
	@$(RUN) env LAUNCHPAD_ANALYSIS_JOBS="$(LAUNCHPAD_ANALYSIS_JOBS)" \
		bash scripts/cpp-lint.sh

# Execute all static quality gates.
check: format-check lint

# ============================================================
# Workspace compilation
# ============================================================

# Compile and install all ROS 2 workspace packages.
build:
	@$(RUN) bash scripts/build.sh

# Remove generated workspace artifacts.
# Project source files and dependencies are preserved.
clean:
	@$(RUN) rm -rf build install log

# ============================================================
# Application execution
# ============================================================

# Simulation is the safe default execution mode.
run: sim

# Execute against emulated external dependencies.
sim:
	@$(RUN) ros2 launch $(APP_PACKAGE) $(APP_LAUNCH) mode:=sim

# Explicitly opt into physical hardware execution.
run-hardware:
	@$(RUN) ros2 launch $(APP_PACKAGE) $(APP_LAUNCH) mode:=hardware

# ============================================================
# Automated testing
# ============================================================

# Execute Python and CMake-based package tests.
# Physical hardware tests are excluded by default in pytest.
test:
	@$(RUN) launchpad-pytest -m "not hardware"
	@$(RUN) bash scripts/cpp-test.sh

# ============================================================
# Platform maintenance
# ============================================================

# Pull the latest shared Launchpad platform, rebuild the
# development image, recreate the container, and verify
# the resulting environment.
#
# HOST ONLY: This operation replaces the development container.
# Project source files and persistent volumes are preserved.
update-platform:
	@bash scripts/update-platform.sh

# ============================================================
# Continuous integration
# ============================================================

# Execute the complete software quality gate sequentially.
#
# Compilation precedes static analysis because clang-tidy
# requires the generated compilation databases.
#
# Compilation also ensures that tests execute against
# current application artifacts rather than stale binaries.
#
# Project-level repos can extend this command to integrate
# formal verification, simulation testing, and other
# quality/correctness/reliability gates in CI. 
ci:
	@$(MAKE) build
	@$(MAKE) check
	@$(MAKE) analyze
	@$(MAKE) test