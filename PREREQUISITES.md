# Prerequisites

The workspace needs three things that `rosdep` cannot provide: ROS 2 itself (with rosdep,
pip and colcon), the CUDA 12 toolkit and the Webots simulator. This page explains how to
install them, in this order. Cloning, `rosdep install` and building are described in the
[README](README.md#setup).

| Ubuntu | ROS 2 | Status |
|--------|-------|--------|
| 22.04 | Humble | tested |
| 24.04 | Jazzy | tested, needs one extra setting during Setup (see README) |

## 1. ROS 2

Install ROS 2 (`ros-humble-desktop` on 22.04, `ros-jazzy-desktop` on 24.04) by following the
official guide: <https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html>
(replace `humble` with `jazzy` in the link for 24.04). Complete the sections
**Install ROS 2 packages** and **Environment setup**.

Then install the build tools, rosdep and pip, and initialize rosdep once per machine:

```bash
sudo apt update
sudo apt install -y python3-rosdep python3-pip python3-colcon-common-extensions git
sudo rosdep init
```

`sudo rosdep init` reports an error if rosdep was already initialized. That is harmless.
pip is needed because rosdep installs `pygeodesy` through pip, and fails if pip itself is
missing.

## 2. CUDA 12 toolkit and gcc-12

`path_control_mpc` (repo `mpcPathControl`) needs NVIDIA's CUDA **12** toolkit in
`/usr/local/cuda-12`, compiled with `gcc-12`. Do not use CUDA 13. The machine also needs an
NVIDIA driver that supports CUDA 12 (check with `nvidia-smi`).

Ubuntu 22.04:

```bash
wget https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2204/x86_64/cuda-keyring_1.1-1_all.deb
sudo apt install -y ./cuda-keyring_1.1-1_all.deb
sudo apt update
sudo apt install -y cuda-toolkit-12-2 gcc-12 g++-12
```

On Ubuntu 24.04, use `ubuntu2404` in the link and `cuda-toolkit-12-6`.

Check that the path the build expects exists:

```bash
ls /usr/local/cuda-12/bin/nvcc
```

If your CUDA 12 lives elsewhere, pass it to the build:
`colcon build --cmake-args -DCUDA_TOOLKIT_ROOT_DIR=/path/to/cuda`.

## 3. Webots

rosdep installs the ROS side (`webots_ros2_driver`, `webots_ros2_tesla`), but not the
simulator itself. Install Webots R2025a:

```bash
wget https://github.com/cyberbotics/webots/releases/download/R2025a/webots_2025a_amd64.deb
sudo apt install -y ./webots_2025a_amd64.deb
echo 'export WEBOTS_HOME=/usr/local/webots' >> ~/.bashrc
```

`WEBOTS_HOME` takes effect in new shells. Open a new terminal or run `source ~/.bashrc`.

## Next

Continue with **Setup** in the [README](README.md#setup).
