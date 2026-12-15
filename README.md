# simCar_adpDemo
Example Application backed by a WeBots Simulation to show how adp modules can be used inside an adp application.

## Layout

| Folder | Content |
|---------------|---------|
| `deploy/` | `clone_repos.sh` clones all repos from `repos.txt` into `colcon_ws/src` |
| `launch/` | `simCar_adpDemo.launch.py`: starts the ADS stack for the simulation |
| `config/` | `base_params.yaml` (node parameters), `default.rviz`, `goals.csv` (goals shown in the GUI) |
| `colcon_ws/` | workspace, created by `deploy/clone_repos.sh` (not part of this repo) |

## Prerequisites

| Requirement | Version |
|-------------|---------|
| OS | Ubuntu 22.04 or 24.04 |
| ROS 2 (`desktop`) | Humble on 22.04, Jazzy on 24.04 |
| NVIDIA GPU and driver | driver must support CUDA 12 (check with `nvidia-smi`) |
| CUDA toolkit | 12.x in `/usr/local/cuda-12` (not 13), with `gcc-12` / `g++-12` |
| Webots | R2025a |
| Tools | `git`, `colcon`, `rosdep`, `pip` |

Everything else is installed by `rosdep` in the Setup below. How to install the requirements
above is described in **[PREREQUISITES.md](PREREQUISITES.md)**.

## Setup

1. Clone this repository and all modules:

```bash
git clone https://github.com/FSW-ADP/simCar_adpDemo.git
cd simCar_adpDemo/deploy
./clone_repos.sh                   # HTTPS
# ./clone_repos.sh --protocol ssh  # SSH, needs an SSH key registered on GitHub
```

2. Install all other dependencies with rosdep:

```bash
cd ../colcon_ws
source /opt/ros/humble/setup.bash  # use jazzy on Ubuntu 24.04
rosdep update
rosdep install --from-paths src --ignore-src -r -y
rosdep check --from-paths src --ignore-src -r
```

`rosdep install -r` continues after errors, so run the check. Its last line must be
`All system dependencies have been satisfied`, with no `ERROR` lines above it.
On Ubuntu 24.04 system-wide pip installs are blocked, so run the install as
`PIP_BREAK_SYSTEM_PACKAGES=1 rosdep install --from-paths src --ignore-src -r -y`.

3. Build:

```bash
colcon build
```

## Run

Terminal 1, simulation:

```bash
cd simCar_adpDemo
source colcon_ws/install/setup.bash
ros2 launch colcon_ws/src/webot_simulation/launch/webots_simulation_launch.py
```

Terminal 2, ADS stack with GUI and rviz:

```bash
cd simCar_adpDemo
source colcon_ws/install/setup.bash
ros2 launch launch/simCar_adpDemo.launch.py
```

In the GUI pick a goal, set a speed and press Start.

By default the simulated car is driven like the real vehicle with throttle/brake from
`vehicle_control_long`. With `control_mode:=ackermann` added to **both** commands, the car
follows the motion planner's speed directly and `vehicle_control_long` is not started.

## Troubleshooting

| Error | Cause and fix |
|-------|---------------|
| `rosdeps failed to install: pip: pip is not installed` | `sudo apt install python3-pip`, then rerun `rosdep install` |
| `error: externally-managed-environment` (pygeodesy) | Ubuntu 24.04, use `PIP_BREAK_SYSTEM_PACKAGES=1` as in Setup step 2 |
| `Cannot locate rosdep definition for [...]` | Run `rosdep update`. If it stays, a `package.xml` names a dependency rosdep doesn't know: report it to the repo owner |
| `Unable to locate package ros-<distro>-webots-ros2-driver` | The ROS apt source is missing or outdated, see [PREREQUISITES.md, step 1](PREREQUISITES.md#1-ros-2) |
| `Could NOT find CUDA` | CUDA 12 missing or not in `/usr/local/cuda-12`, see [PREREQUISITES.md, step 2](PREREQUISITES.md#2-cuda-12-toolkit-and-gcc-12) |
| GUI: ``version `Qt_5.15' not found`` | Only with a self-installed Qt: build with `--cmake-args -DQT_LIB_DIR=<qt>/gcc_64/lib -DCMAKE_PREFIX_PATH=<qt>/gcc_64` |
| Webots driver thinks it runs under WSL (only in Docker on a Windows/WSL host) | Known `webots_ros2_driver` issue. After `rosdep install`, patch the installed driver: `sudo sed -i "s/return 'microsoft-standard' in uname().release/return False/" /opt/ros/humble/local/lib/python3.10/dist-packages/webots_ros2_driver/utils.py` |

`lanelet2maps/scripts/relocate_map.py` is a standalone helper and also needs `pygeodesy`,
which `rosdep` already installs.

## Third-party software

The modules are licensed under Apache-2.0 (see `LICENSE` in each repository). They are built
against, but do not include, the libraries listed above, each under its own license.
Included third-party code is listed in the `NOTICE` file of the respective repository.
