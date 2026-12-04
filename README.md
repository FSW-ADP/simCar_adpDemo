# simCar_adpDemo
Example Application backed by a WeBots Simulation to show how adp modules can be used inside an adp application.

## Layout

| Folder | Content |
|--------|---------|
| `deploy/` | `clone_repos.sh` clones all repos from `repos.txt` into `colcon_ws/src` |
| `launch/` | `simCar_adpDemo.launch.py`: starts the ADS stack for the simulation |
| `config/` | `base_params.yaml` (node parameters), `default.rviz`, `goals.csv` (goals shown in the GUI) |
| `colcon_ws/` | workspace, created by `deploy/clone_repos.sh` (not part of this repo) |

## Setup

```bash
cd simCar_adpDemo/deploy
./clone_repos.sh
cd ../colcon_ws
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
