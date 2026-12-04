"""Starts the ADS stack for the Webots parkplatz simulation.

Run the simulation first (webot_simulation/launch/webots_simulation_launch.py), then:

    cd simCar_adpDemo
    source colcon_ws/install/setup.bash
    ros2 launch launch/simCar_adpDemo.launch.py

Parameters, rviz layout and the GUI goal list are in ../config.

With control_mode:=ackermann (passed to both launch files) the car follows the motion
planner's speed directly and vehicle_control_long is not started.

All nodes run in the namespace of the simulated Tesla, so they talk to the Webots driver
directly, over the same interface as the real vehicle (gps/fix, gps/heading, gps/velocity,
vehicle_state in; throttle, brake, steering_angle, enable_disable out).
"""
import os

import launch
import lifecycle_msgs.msg
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, Shutdown, TimerAction
from launch.conditions import LaunchConfigurationEquals
from launch_ros.actions import LifecycleNode, Node
from launch_ros.events.lifecycle import ChangeState


def generate_launch_description():
    # Set LOG format
    os.environ['RCUTILS_CONSOLE_OUTPUT_FORMAT'] = '{time} [{name}] [{severity}] {message}'

    repo_root = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
    config_dir = os.path.join(repo_root, 'config')

    # Namespace of the Tesla in webot_simulation/launch/webots_simulation_launch.py
    namespace = 'CAR1HGCM82633A006666'

    params_path = os.path.join(config_dir, 'base_params.yaml')
    rviz_path = os.path.join(config_dir, 'default.rviz')
    map_path = os.path.join(repo_root, 'colcon_ws', 'src', 'lanelet2maps', 'maps', 'demo_area.osm')

    # Webots Tesla Model 3, rear axle as reference (same as wheel_base / distRearaxle*_m in base_params.yaml)
    vehicle_dimensions = {
        'wheel_base': '2.94',
        'front_bumper': '3.62',
        'rear_bumper': '0.88',
    }
    tf_launch_dir = os.path.join(get_package_share_directory('local_tf_publisher'), 'launch')

    static_tf_vehicle = launch.actions.IncludeLaunchDescription(
        launch.launch_description_sources.PythonLaunchDescriptionSource(
            os.path.join(tf_launch_dir, 'static_tf_vehicle.launch.py')),
        launch_arguments={'namespace': namespace, **vehicle_dimensions}.items(),)

    static_tf_vis = launch.actions.IncludeLaunchDescription(
        launch.launch_description_sources.PythonLaunchDescriptionSource(
            os.path.join(tf_launch_dir, 'static_tf_vis.launch.py')),
        launch_arguments={'namespace': namespace, 'half_track': '0.8', **vehicle_dimensions}.items(),)

    # The Webots driver draws the simulated Tesla (simulation_reference_markers) in the frame
    # "world" = Webots world coordinates. The map's local frame (<namespace>/base_link) uses
    # the same coordinates, so both frames are identical.
    sim_world_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='tf_sim_world',
        namespace=namespace,
        arguments=['--frame-id', 'world', '--child-frame-id', namespace + '/base_link'],
    )

    # control_mode must match the one the simulation was started with:
    #   pedals (default): vehicle_control_long turns the motion planner's ackermann speed into
    #                     throttle/brake for the car
    #   ackermann:        the car follows the ackermann speed itself, no vehicle_control_long
    control_mode_arg = DeclareLaunchArgument(
        'control_mode', default_value='pedals', choices=['pedals', 'ackermann'],
        description='Longitudinal input of the simulated car (same as for the simulation)')

    vehicle_control = Node(
        condition = LaunchConfigurationEquals('control_mode', 'pedals'),
        package = 'vehicle_control_long',
        executable = 'vehicle_control_long',
        name = 'vehicle_control_long',
        #output = 'screen',
        namespace = namespace,
        parameters = [
            params_path,
        ]
    )

    adp_gui_node = Node(
        package = 'adp_gui',
        executable = 'adp_gui',
        name = 'adp_gui',
        namespace = namespace,
        #output = 'screen',
        parameters = [
            params_path,
        ],
        cwd = config_dir,   # the GUI reads goals.csv from its working directory
        on_exit=Shutdown(),
    )
    motion_planner = Node(
        package = 'motion_planner',
        executable = 'motion_planner',
        name = 'motion_planner',
        namespace = namespace,
        output = 'screen',
        parameters = [
            params_path,
        ]
    )
    # maneuver_planner2 is a plain node (maneuver_planner is the old lifecycle version)
    maneuver_planner = Node(
        package = 'maneuver_planner',
        executable = 'maneuver_planner2',
        name = 'maneuver_planner',
        namespace = namespace,
        #output = 'screen',
        parameters = [
            params_path,
        ]
    )
    path_control_mpc = Node(
        name = 'PathControlMPC',
        package = 'path_control_mpc',
        executable = 'path_control_mpc',   # needs cuda
        namespace = namespace,
        #output = 'screen',
        parameters = [
            params_path,
        ]
    )
    rviz = Node(
        package = 'rviz2',
        executable = 'rviz2',
        name = 'rviz2',
        output = 'screen',
        namespace = namespace,
        arguments=['-d', rviz_path],
    )
    route_planner_node = LifecycleNode(
        package = 'route_planner',
        executable = 'route_planner_composition',
        name = 'RP',
        namespace = namespace,
        output = 'screen',
        parameters = [
            params_path,
            {'map.osm_file': map_path},
        ]
    )
    route_planner_configure = EmitEvent(
        event=ChangeState(
            lifecycle_node_matcher = launch.events.process.matches_executable('route_planner_composition'),
            transition_id = lifecycle_msgs.msg.Transition.TRANSITION_CONFIGURE,
        )
    )

    def route_planner_activate(delay_s):
        return TimerAction(
            period=delay_s,
            actions=[
                EmitEvent(
                    event = ChangeState(
                        lifecycle_node_matcher = launch.events.process.matches_executable('route_planner_composition'),
                        transition_id = lifecycle_msgs.msg.Transition.TRANSITION_ACTIVATE,
                    )
                )
        ])

    local_tf_publisher = Node(
        package = 'local_tf_publisher',
        executable = 'local_tf_publisher',
        name='local_tf_publisher',
        #output = 'screen',
        namespace = namespace,
        parameters = [
            params_path,
        ]
    )

    return LaunchDescription([
        control_mode_arg,
        static_tf_vehicle,
        static_tf_vis,
        sim_world_tf,
        route_planner_node,
        adp_gui_node,
        motion_planner,
        vehicle_control,
        path_control_mpc,
        local_tf_publisher,
        maneuver_planner,
        route_planner_configure,
        # multiple activations for worst case, when it fails on slow PC or heavy CPU usage ...
        route_planner_activate(0.0),
        route_planner_activate(1.0),
        route_planner_activate(5.0),
        rviz,
    ])
