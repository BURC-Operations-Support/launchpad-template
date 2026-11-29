![CI/CD](https://github.com/BURC-Operations-Support/launchpad-template/actions/workflows/ci.yaml/badge.svg)
![ROS 2](https://img.shields.io/badge/ROS_2-Lyrical-blue)
![Python](https://img.shields.io/badge/Python-3.14-blue)
![C++](https://img.shields.io/badge/C%2B%2B-20-blue)
![Architecture](https://img.shields.io/badge/Architecture-amd64%20%7C%20arm64-lightgrey)
# BURC Launchpad

Launchpad is the Boston University Robotics Club’s standard platform for developing, testing, and delivering robotics software. It gives each project the same containerized ROS 2 toolchain, Make commands, quality checks, and image publication workflow. The template includes a small Python and C++ application that exercises the path from source code to a runnable production image.

Use the template to start a project with working build, test, and delivery infrastructure. Keep robot behavior in testable services, use ROS nodes to connect those services to the rest of the system, and select external dependencies at startup. The examples illustrate these conventions and assume familiarity with ROS 2 when extending the application.

## Platform capabilities

Launchpad provides a standardized robotics software development lifecycle, from repository creation to deployable production artifacts.

| Capability | Platform provision |
| --- | --- |
| Development environment | Containerized ROS 2 Lyrical, Python 3.14 and C++20 toolchain |
| Dependency management | Locked Python dependencies and ROS dependency resolution |
| Developer tooling | Integrated formatting, linting, type checking, static analysis and debugging |
| Application architecture | Composition roots, dependency injection and separation of ROS infrastructure from application logic |
| Hardware-independent development | CAN transport abstraction, virtual transport and device emulation |
| Automated testing | Python and C++ unit tests, integration tests and production smoke tests |
| Continuous integration | Automated software quality gates through GitHub Actions |
| Continuous delivery | Native AMD64 and ARM64 production builds and GHCR publication |
| Production packaging | Multi-stage Docker images separating development tools from deployed applications |
| Developer onboarding | Standardized Make commands, environment diagnostics and VS Code Dev Container integration |

These capabilities are supplied through a common platform rather than independently implemented by each robotics project.

## Design philosophy

Robotics projects should spend their engineering effort on robot behavior, perception, planning, control and hardware integration rather than repeatedly constructing development environments and software delivery infrastructure.

Launchpad is deliberately opinionated. It establishes common engineering conventions, reproducible environments and automated quality gates across BURC projects while allowing individual teams to implement robot-specific functionality.

Its design prioritizes:

- Reproducible development and production environments.
- Consistent engineering practices across project teams.
- Hardware-independent development and automated validation.
- Low onboarding friction for inexperienced contributors.
- Explicit dependency management and application composition.
- Traceable, automated software delivery.

## Operating environments

| Environment | Requirements and scope |
| --- | --- |
| Supported development workflow | Linux containers with ROS 2 Lyrical, Python 3.14, and a C++20 build. Use Docker Engine on Linux or Docker Desktop in Linux-container mode on macOS. |
| Windows | Use a WSL 2 Linux shell with Docker integration if developing on Windows. The repository supplies Bash recipes and no native Windows setup. The workflow does not validate Windows hosts. |
| Automated validation | GitHub Actions uses Linux runners for the software gate and native Linux `amd64` and `arm64` runners for production builds and smoke tests. |
| Physical CAN | The SocketCAN adapter requires a Linux kernel and a configured CAN interface visible to the application process. A passing container preflight or simulation does not establish physical hardware compatibility. |

Install Git, Bash, Make, Python 3.9 or newer, and Docker with the `docker compose` plugin on your host. Start Docker and ensure your user can access its daemon. Configure a Git author name and email before running host preflight. You also need network access to pull images and resolve dependencies. Authenticate to GitHub Container Registry (GHCR) if an image requires credentials. VS Code with the Dev Containers extension is optional. The ROS, Python, and C++ toolchains are supplied inside the development environment.

## Quickstart

1. Open the [BURC Launchpad template on GitHub](https://github.com/BURC-Operations-Support/launchpad-template). Choose **Use this template → Create a new repository** and create the project repository in the appropriate organization.
2. Clone **your new repository** and enter its root. Replace the example owner and repository values with the ones shown on GitHub.

   ```sh
   git clone https://github.com/YOUR-ORG/YOUR-ROBOT.git
   cd YOUR-ROBOT
   make liftoff PROJECT=arctos
   make preflight
   ```

   Choose your own lowercase project identifier. For example, `PROJECT=arctos` defaults to the display name **Arctos**. Add `DISPLAY_NAME="ARCTOS"` to override it or `DRY_RUN=1` to preview the changes. Use lowercase letters, digits, and single underscores between groups, starting with a letter. Python keywords and the template prefix `robot` are reserved.

   Project commands use 🚀 by default. To pick a different icon, run `make liftoff PROJECT=arctos DISPLAY_NAME="ARCTOS" ICON="🦾"` in place of the initialization command above. `ICON` accepts single-line text, including emoji sequences. Launchpad preflight and other shared platform commands retain their branding.

   Liftoff requires a clean Git working tree and runs once per project. It renames the template packages and updates project metadata using host Python and Git. Review the resulting changes and commit `.launchpad-project.json`, which records the project identifier, display name, and icon. Setup provisions the container, and simulation runs the application after it is built.

   Follow any `[FAIL]` remediation and rerun preflight. The host warning that the container toolchain has yet to be inspected is expected before provisioning.
3. In the same host terminal, build and start the Compose development service, install dependencies, and compile the workspace.

   ```sh
   make setup
   make build
   ```

4. Run the example in simulation. Look for Python heartbeat messages and C++ `Received heartbeat` messages. Press **Ctrl+C** to stop the launch.

   ```sh
   make sim
   ```

5. Run the full software gate before opening a pull request.

   ```sh
   make ci
   ```

   For a shorter test-only run after building, use `make test`.
6. For VS Code, open the project root and choose **Dev Containers: Reopen in Container**. The configuration attaches to Compose service `dev` at `/workspace`, selects `/opt/venv/bin/python`, and requests Python, Pylance, Python Debugger, Ruff, and C/C++ extensions. Run `make preflight` in the integrated Bash terminal to inspect the ROS and language toolchains. Closing the Dev Container stops its Compose environment. From the host, `docker compose up -d dev` restarts an already provisioned service.

Compose mounts the checkout at `/workspace` and persists `/opt/venv` in the `python_env` named volume. You can edit files on the host or in the container. Source edits do not require an image rebuild. Rebuild the ROS workspace before testing installed code or launching after a change.

## Make command reference

Run these commands from the repository root. On the host, container-backed recipes use `docker compose exec -T dev` and require a running `dev` service unless the target starts it. Inside the Dev Container, they invoke the same `liftoff` wrapper directly. The wrapper sources the ROS underlay, activates the project virtual environment, and sources the installed ROS overlay when present.

| Command | Behavior |
| --- | --- |
| `make` or `make help` | Print the built-in command summary. |
| `make liftoff PROJECT=<id>` | Initialize a clean template checkout on the host. `DISPLAY_NAME` sets the display name, `ICON` sets the project icon (default 🚀), and `DRY_RUN=1` previews changes. |
| `make preflight` | Check Git and host Docker readiness or inspect ROS, Python, C++, and CAN userspace tooling in the Dev Container. Failures return a nonzero status. |
| `make setup` | On the host, build and start `dev` with Compose. Synchronize locked Python dependencies and update and install ROS dependencies in the container. Workspace compilation is a separate step. |
| `make format` | Apply Ruff formatting to Python and clang-format to C/C++ files under `src/`. Ruff scans `src/`, `scripts/`, and `tests/`. |
| `make fix` | Apply Ruff’s safe automatic Python lint fixes to `src/`, `scripts/`, and `tests/`. |
| `make format-check` | Check Ruff and clang-format formatting without editing source files. |
| `make lint` | Run Ruff lint and Pyright. |
| `make analyze` | Run clang-tidy against compilation databases from `make build`. Defaults to two workers. Use `make analyze LAUNCHPAD_ANALYSIS_JOBS=1` to reduce memory use. |
| `make check` | Run `format-check` and `lint`. Run `analyze` or `ci` for C/C++ static analysis. |
| `make build` | Build and install the ROS workspace with colcon, using a merged install, CMake testing enabled, and compilation database export. |
| `make test` | Run pytest with `-m "not hardware"`, then run CMake package tests through colcon. Build first. |
| `make run` or `make sim` | Launch `robot_bringup/bringup_launch.py` with `mode:=sim`. Build first. |
| `make run-hardware` | Launch with `mode:=hardware`. The template’s Python composition root raises `NotImplementedError` until the project implements hardware support. |
| `make clean` | Delete generated `build/`, `install/`, and `log/`, including local build and test diagnostics. |
| `make update-platform` | Host only. Pull the shared platform image, rebuild and recreate `dev`, and run container preflight. |
| `make ci` | Run `build`, `check`, `analyze`, and `test` in sequence. This is the local equivalent of the workflow’s software gate after setup. |

`APP_PACKAGE` and `APP_LAUNCH` in the Makefile select the package and launch file for the run targets. If a project changes those defaults, update its deployment command and production smoke test as well.

## Repository layout

| Path | Responsibility |
| --- | --- |
| `src/robot_application/` | Python ROS package. Contains the entry point, composition root, lifecycle owner, ROS nodes, services, interfaces, adapters, emulators, and package-local tests. |
| `src/robot_cpp/` | C++ ROS package. Headers live in `include/robot_cpp/`, implementations in `src/`, and GoogleTest sources in `test/`. |
| `src/robot_bringup/` | System-level launch files under `launch/` and project runtime settings under `config/`. CMake installs both directories into the package share directory. |
| `src/robot_description/` | Robot descriptions, geometry, and alternative model assets installed into the package share directory. |
| `tests/` | Workspace-level Python tests, currently including motor emulation tests under `integration/`. |
| `scripts/` | Environment activation and entry point, setup, preflight, build, C++ quality and test wrappers, platform updater, and production smoke test. |
| `.devcontainer/`, `.vscode/` | VS Code Dev Container configuration and workspace editor settings. |
| `.github/workflows/` | GitHub Actions software validation, production image validation, and publication. |
| `Dockerfile`, `compose.yaml`, `Makefile` | Image stages, local development service, and contributor command interface. |
| `pyproject.toml`, `uv.lock`, `pyrightconfig.json` | Python dependencies, lockfile, Ruff and pytest settings, and Pyright settings. |
| `.clang-format`, `.clang-tidy` | C/C++ formatting and static analysis rules. |
| `build/`, `install/`, `log/` | Generated colcon build files and compilation databases, installed workspace overlay, and command logs. Keep them out of version control. |

## Developing a project

### Python

1. Put application logic under `src/robot_application/robot_application/services/` and write package-local unit tests under `src/robot_application/test/`.
2. Define external dependency contracts under `interfaces/`, implement concrete dependencies in `adapters/` or `emulators/`, and assemble them in `composition.py`. Update the ROS layer under `nodes/` when topics, messages, or scheduling change.
3. Keep package metadata and ament resource registration in `setup.py`, `setup.cfg`, `resource/`, and `package.xml`. The `ament_python` package installs a console script named `heartbeat`. That executable starts the whole Python application, including the motor node in simulation.
4. Run `make format` and `make lint`, then `make build` and `make test`. Use `make sim` to exercise the installed application with the C++ monitor.

### C++

1. Keep ROS-independent logic in `src/robot_cpp/src/services/` with headers under `include/robot_cpp/services/`. Put ROS topics, timers, and message handling in `nodes/` within those source and include trees.
2. Add new targets and dependencies to the package’s `CMakeLists.txt` and declare their ROS dependency keys in `package.xml`. Follow the existing split between the standalone `heartbeat_monitor_service` library and the installed `heartbeat_monitor` executable.
3. Register tests under `if(BUILD_TESTING)` with `ament_add_gtest`. Rebuild with `make build` and run `make check`, `make analyze`, and `make test`.

### Dependencies

| Dependency | Where to declare it | How to install it |
| --- | --- | --- |
| Third-party Python library | Add or remove it with uv in the Dev Container at `/workspace`. Commit both `pyproject.toml` and `uv.lock`. | `make setup` uses `uv sync --locked --no-install-project`. The production builder also passes `--no-dev`. |
| ROS package or system library resolved by rosdep | Add the dependency key and appropriate build, execution, or test scope to the consuming package’s `package.xml`. For compiled dependencies, add the required CMake discovery and linking. | `make setup` updates rosdep for the configured ROS distribution and installs dependencies for the source packages with `--ignore-src`. |
| Shared platform tool | Propose changes to the Launchpad maintainers. | Shared tooling comes from the development base image. Project-specific dependencies belong in the project’s declarations. |

Inside the Dev Container, run `uv add <dependency>` for a runtime library, `uv add --dev <dependency>` for a development-only library, or `uv remove <dependency>` to remove a runtime dependency. Use `uv remove --dev <dependency>` for the development group. Replace the placeholder with the package name. Avoid `pip install` and `uv pip install` for project dependencies because they bypass the lockfile. Declare ROS-provided libraries such as `rclpy` in the ROS manifest. The container uses the system interpreter and exposes ROS Python packages through the sourced underlay. Colcon installs the project’s own ROS packages.

After pulling dependency changes, run `make setup` and `make build`. Apt packages installed through rosdep live in the development container’s filesystem, so rerun setup after container recreation even when the Python volume was retained.

## Application architecture

The [bringup launch file](src/robot_bringup/launch/bringup_launch.py) starts separate Python and C++ processes. The packages share a ROS message contract on `heartbeat` (`std_msgs/msg/UInt64`). The Python node publishes an incrementing counter once a second. The C++ node subscribes and passes the sequence to a service that detects discontinuities. The bringup package declares dependencies on both application packages.

```mermaid
flowchart TD
    Bringup["robot_bringup sets LAUNCHPAD_MODE"] --> PyMain["Python __main__.py"]
    Bringup --> CppMain["C++ main.cpp"]
    PyMain --> PyCompose["Python composition.py"]
    CppMain --> CppCompose["C++ composition.cpp"]
    PyCompose --> Publisher["HeartbeatNode"]
    CppCompose --> Subscriber["HeartbeatMonitorNode"]
    Publisher -->|heartbeat · UInt64| Subscriber
    Publisher --> Heartbeat["HeartbeatService"]
    Subscriber --> Monitor["HeartbeatMonitor service"]
```

- **Entry points and application owners.** The entry points establish and shut down the ROS context. Each composition root builds its process’s object graph, and its `Application` registers nodes and spins a single-threaded executor. Python also destroys its nodes and closes registered resources on shutdown.
- **Composition roots.** Put decisions about execution mode and concrete dependencies in `composition.py` or `composition.cpp`. Pass dependencies to nodes and services at construction so the same behavior can run against test doubles or production implementations.
- **Services and interfaces.** Services own application behavior and can run in tests without a ROS graph. The Python `MotorService` depends on the `Motor` protocol, and the demonstration `MotorDriver` depends on the `CanTransport` protocol. The C++ monitor node receives its ROS-independent service through constructor injection.
- **Adapters and nodes.** Device adapters handle protocol encoding and transport I/O. ROS nodes translate messages into service calls, publish results, and schedule periodic work. The emulator also has a ROS scheduling node so its protocol logic can be exercised separately.

## Simulation, hardware, and CAN

The launch argument `mode` accepts `sim` (the default) and `hardware`. Bringup exports it as `LAUNCHPAD_MODE` for both processes. Execution mode is independent of the image stage, so the production image can run the same simulation as the development environment.

In simulation, the Python composition root connects the driver to a stateful motor emulator using two in-process, queue-backed `VirtualCanTransport` endpoints. The emulator processes one pending command per timer callback. With no namespace applied, the motor ROS node receives `std_msgs/msg/Int32` commands on `/motor/command` and publishes available feedback on `/motor/feedback`.

```mermaid
flowchart LR
    Command["/motor/command"] --> Node["MotorNode"]
    Node --> Feedback["/motor/feedback"]
    Node --> Service["MotorService"]
    Service -->|Motor protocol| Driver["MotorDriver"]
    Driver <-->|CanTransport| Pair["Connected virtual CAN endpoints"]
    Pair <-->|CanTransport| Emulator["MotorEmulator"]
    Timer["EmulatorNode timer"] --> Emulator
```

| Component | Behavior |
| --- | --- |
| `CanFrame` and `CanTransport` | Represent classical CAN data frames with standard or extended IDs and up to eight payload bytes. The transport exposes `send`, `receive`, and `close`. |
| `VirtualCanTransport` | Transfers frames between paired endpoints in the Python process. It requires no kernel CAN interface and does not model arbitration, bus timing, or physical faults. |
| `SocketCanTransport` | Opens a raw Linux SocketCAN socket on a preconfigured physical CAN or kernel `vcan` interface. The adapter handles classical data frames. The template does not wire it into either run mode. |
| `MotorDriver` and `MotorEmulator` | Use demo frame IDs `0x101` for position commands and `0x201` for feedback, each with a signed 32-bit little-endian payload. The emulator echoes the requested position. This protocol is incompatible with production motor protocols such as CANopen and MKS. |

The development toolchain includes `ip`, `candump`, `cansend`, and `cangen`. These tools operate on interfaces exposed by the Linux kernel. They cannot observe the Python queue-backed transport.

Before enabling hardware mode, a downstream project must implement its actual device protocol, provision the CAN interface and bitrate, and give its deployment access to that interface through the appropriate network namespace and permissions. Wire the transport and resource cleanup into the Python composition root. Validate the configuration and device behavior on the intended robot before operating it. The supplied Compose file contains only the development service and has no physical CAN configuration. The current Python hardware branch raises `NotImplementedError`, and the C++ monitor uses the same implementation in both modes. The repository’s tests establish software behavior in emulation.

### Robot descriptions and simulation assets

Put URDF or Xacro descriptions in `src/robot_description/urdf/`, semantic descriptions in `srdf/`, visual and collision geometry in `meshes/`, and alternative simulation models in `models/`. These directories start as placeholders. CMake installs their contents under `share/robot_description` and excludes the placeholder files.

Resolve installed assets through the ROS package index using `ament_index_python.packages.get_package_share_directory` in Python or `ament_index_cpp::get_package_share_directory` in C++. Put system launch and configuration files in `robot_bringup` and declare dependencies in the consuming package’s manifest. Downstream projects supply the robot model, choose and configure any physics simulator or planning stack, and integrate it into bringup. The default bringup does not start a simulator or load robot description assets.

## Quality checks and tests

Ruff formats Python and checks imports, annotations, and other rules configured in `pyproject.toml`. Pyright uses standard checking for the configured `src/` and `scripts/` trees and resolves imports using the container interpreter and ROS paths. Clang-format uses the repository’s C/C++ style. Clang-tidy treats enabled warnings as errors and uses the compilation databases generated by `make build`. It prefers the workspace database and falls back to per-package databases.

| Test category | Where it belongs and how it runs |
| --- | --- |
| Python unit | Place focused tests in the package’s `test/` directory, using `test_*.py` files and `test_*` functions. The template tests heartbeat counter behavior and virtual CAN delivery, ordering, and closure. |
| C++ unit | Place tests under the package’s `test/` directory and register them in CMake. The existing GoogleTest suite validates sequence tracking independently of ROS. |
| Integration | Put cross-component Python tests in `tests/integration/` and use `@pytest.mark.integration`. The existing suite checks the demonstration driver and emulator’s command encoding and feedback through virtual CAN. |
| End-to-end | Use the registered `e2e` marker for project-level Python scenarios. The supplied production smoke test is a separate shell script that checks package discovery, Python imports, and heartbeat delivery between the two ROS processes. |
| Hardware | Mark Python tests that require a physical robot with `@pytest.mark.hardware`. Run them explicitly against a project-approved fixture. Keep hardware-dependent CMake tests out of the default colcon suite because the pytest marker filter does not apply to them. The template supplies no hardware test fixture or hardware test suite. |

Pytest discovers tests under `src/` and `tests/` and rejects unregistered markers. Run a specific suite from the Dev Container after building:

```sh
launchpad-pytest -m integration
launchpad-pytest src/robot_application/test/test_virtual_can.py
```

Once your project has hardware tests and a configured fixture, select the Python hardware suite explicitly with `launchpad-pytest -m hardware`. For CMake test results, see `build/<package>/test_results/` and `build/<package>/Testing/`. Look in `log/` for colcon output.

## Continuous integration and delivery

The [GitHub Actions workflow](.github/workflows/ci.yaml) runs on pull requests, pushes to `main`, and manual dispatch. It cancels superseded runs for the same workflow and ref.

1. **Software gate.** A Linux runner executes `make preflight`, `make setup`, and `make ci`. The workflow uploads available colcon logs and CMake test results for seven days, prints Compose logs on failure, and tears down the development service and its volumes.
2. **Production validation.** After the software gate, native `amd64` and `arm64` jobs each build the `runtime` target and run `scripts/smoke-test.sh` inside the image. The script verifies that all four template packages are discoverable, imports `rclpy` and `robot_application`, and waits for the C++ subscriber to log `Received heartbeat` in simulation.
3. **Publication.** On runs for `main` outside pull request events, each architecture job authenticates with GHCR using `GITHUB_TOKEN` and pushes its validated image under `build-<run-id>-<arch>`. The run ID stays the same across partial reruns, so an architecture job that already passed can contribute its validated image. Once both jobs pass, the publisher combines those images into a multi-architecture manifest and verifies the `sha-<commit>` tag. GHCR receives `main` and `sha-<commit>` tags under `ghcr.io/<lowercase-owner>/<lowercase-repo>`. This step references the validated images directly.

Project maintainers manage Actions and GHCR access for their repository and adapt the smoke test to their deployed application. Pull requests run validation without publishing images. The workflow publishes deployable artifacts. Deployment to a robot is a downstream responsibility.

### Production image

| Stage | Contents and role |
| --- | --- |
| `development` | Extends `ghcr.io/burc-operations-support/launchpad:main`, creates the ROS-compatible `/opt/venv`, and installs the shared activation and entry point scripts. Compose uses this stage with the mounted project checkout. |
| `builder` | Installs locked production Python dependencies and ROS build and execution dependencies, then builds a merged ROS install with CMake testing disabled. |
| `runtime` | Starts from `ros:lyrical-ros-core-resolute`, resolves ROS execution dependencies from project manifests, and copies the builder’s Python environment and installed ROS workspace. It uses installed artifacts without a source checkout or development bind mounts. |

To build and run the template’s production simulation locally from the host, use the same Docker target as CI and supply the launch command:

```sh
docker build --target runtime --tag launchpad-runtime:local .
docker run --rm -it launchpad-runtime:local \
  ros2 launch robot_bringup bringup_launch.py mode:=sim
```

To run a published version, substitute the repository’s lowercase owner and name and the full commit SHA. Use `main` to follow the latest published build, or pin the manifest digest for immutable deployment.

```sh
IMAGE=ghcr.io/your-org/your-robot:sha-your-full-commit-sha
docker pull "$IMAGE"
docker run --rm -it "$IMAGE" ros2 launch robot_bringup bringup_launch.py mode:=sim
```

The runtime entry point activates ROS and Python, requires the installed overlay, and executes the supplied command. The image defaults to `bash`. Supply an explicit command in deployment and configure robot interfaces, runtime settings, and networking for the target system.

## Platform updates and ownership

From a native host terminal, run:

```sh
make update-platform
make setup
make ci
```

The updater first checks host prerequisites, then pulls the shared platform image, rebuilds and recreates `dev`, and verifies the new toolchain. It preserves the checkout and named volumes. Packages installed directly in the previous container’s filesystem are lost on recreation. Setup restores declared dependencies, and the software gate verifies the resulting environment. Reopen the Dev Container after the update.

| Owner | Responsibilities |
| --- | --- |
| Launchpad maintainers | Maintain the shared base image, container activation contract, template workflows and tooling, and common quality standards. Communicate changes that downstream projects need to adopt. |
| Downstream project maintainers | Maintain robot behavior, dependencies, models, bringup configuration, device protocols, emulation fidelity, hardware tests, and deployment. Review shared template changes and integrate them into the project as needed. |

Updating the base image does not merge newer template files into a project created from GitHub’s template. Review changes to the shared template separately and bring them into the downstream repository through its normal review process.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| Docker daemon unavailable, Compose missing, or Git identity unset | Start Docker, confirm the current user can access it, and run `make preflight` on the host. Follow the printed remediation before provisioning. |
| Compose says `dev` is stopped | Run `docker compose up -d dev` from the host. Run `make setup` if the service has not been provisioned or needs its declared dependencies restored. |
| Image pull or publication is denied | Check access to the relevant GHCR package. For Actions publication, inspect the job output and the repository’s permissions for publishing to the destination package. |
| uv reports a stale lockfile | Use uv inside the Dev Container to update the dependency declaration and lockfile together, then commit both and rerun `make setup`. |
| rosdep cannot resolve a dependency | Check the manifest key, dependency scope, and availability for ROS 2 Lyrical. Fix the declaration or arrange a supported source with the project maintainers, then rerun setup. |
| ROS cannot find a package, executable, or recently changed asset | Run `make build`, then retry the Make target. For a Bash session opened before the build, run `source /usr/local/bin/launchpad-env.sh` inside the Dev Container to load the new overlay. |
| CMake reports stale paths or analysis cannot find its database | Run `make build` to regenerate compile commands. For stale artifacts after a toolchain or package change, save any needed logs, run `make clean`, and rebuild. If analysis is short on memory, use `make analyze LAUNCHPAD_ANALYSIS_JOBS=1`. |
| Hardware mode reports that physical hardware is unconfigured | Use `make sim` for the template. For a downstream hardware implementation, confirm that the required interface is visible and up in the application’s Linux network namespace and that the adapter uses the project’s device protocol. |
| The production container starts Bash or exits immediately | Supply the explicit `ros2 launch` command shown above. If startup reports a missing overlay, check that the image was built from the `runtime` target and that no mount hides `/workspace/install`. |

## Attribution

Launchpad template and infrastructure authored by Cole H. Shaigec and maintained by the Boston University Robotics Club. The included ROS package manifests declare Apache-2.0.
