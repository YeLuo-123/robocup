# robocup_bringup

建图与保存地图导航基础包：

1. `robot_bringup.launch.py`：接入已经运行的底盘驱动，提供 `/odom` 到
   `odom_combined -> base_footprint` 的 TF 桥接，并可选发布经过测量的传感器外参。
2. `cartographer.launch.py`：启动 Cartographer 2D 建图和栅格地图发布器。
3. `navigation.launch.py`：接入已有底盘与雷达，加载保存地图，启动 AMCL、Nav2
   和速度平滑器。
4. `config/slam.rviz` / `config/navigation.rviz`：电脑端建图与导航可视化。
5. `stop_navigation`：取消导航任务并发布零速度。

这个包不负责猜测或启动具体的 Wheeltec、N10P 或 Gemini 驱动。当前驱动已经在机器人上运行时，包直接订阅它们的 ROS2 话题；具体驱动启动方式之后根据车上的实际包名补充。

## 编译

```bash
cd ~/桌面/ros2
source /opt/ros/humble/setup.bash
colcon build --symlink-install
source install/setup.bash
```

## 先验证底盘 TF

```bash
ros2 launch robocup_bringup robot_bringup.launch.py
ros2 topic echo /odom --once
ros2 run tf2_ros tf2_echo odom_combined base_footprint
```

这个节点只读 `/odom`，不会向 `/cmd_vel` 发布速度指令。

车端 `wheeltec_robot.cpp` 将累计航向角 `Robot_Pos.Z` 同时写入四元数和
`/odom.pose.pose.position.z`。后者不是实际高度：若直接转成 TF，小车转弯后会
出现数米的虚假高度，AMCL 用相反的 Z 平移抵消它，使本地代价地图等二维图层
偏离地图平面。桥接默认 `zero_z: true`，只把 TF 的 Z 平移归零，保留 X/Y 和
四元数；原始 `/odom` 数据仍由底盘驱动发布。

仅接入真正具有三维高度的其他里程计时，使用 `zero_odom_z:=false` 关闭此处理。

## 传感器外参

编辑 `config/sensor_mounts.yaml`，填写实际测量的：

- `base_footprint -> gyro_link`
- `base_footprint -> laser_frame`
- `base_footprint -> camera_link`

填完后，将对应的 `publish_base_to_*` 改成 `true`，然后使用：

```bash
ros2 launch robocup_bringup robot_bringup.launch.py start_sensor_tf:=true
```

不要把默认的零偏移当作真实安装外参用于比赛。

## Cartographer 建图前置条件

本机需要安装 `ros-humble-cartographer-ros`，机器人侧需要有：

- `/scan`：`sensor_msgs/msg/LaserScan`
- `/imu/data_raw`：`sensor_msgs/msg/Imu`
- `/odom`：`nav_msgs/msg/Odometry`
- 完整的传感器 TF 链

启动命令：

```bash
ros2 launch robocup_bringup cartographer.launch.py
```

若雷达话题不是 `/scan`，例如驱动发布 `/laser/scan`，使用：

```bash
ros2 launch robocup_bringup cartographer.launch.py scan_topic:=/laser/scan
```

## 保存地图定位与导航

Nav2 在小车主机运行，电脑通过同一 ROS_DOMAIN_ID 接收地图和设置目标。
小车已经安装 Nav2 Humble 1.1.6；电脑只需 RViz 和本包，不必安装整套 Nav2。

当前地图保存在两处：

- 电脑：`/home/yxc/桌面/ros2/maps/slam_20261014_191228/`
- 小车：`/home/wheeltec/robocup_ws/maps/slam_20261014_191228/`

`map.yaml` 和 `map.pgm` 用于 AMCL/Nav2；`map.pbstream` 是 Cartographer 状态快照。

切换模式前停止 Cartographer 及其栅格地图发布器，退出键盘遥控；保留底盘、
雷达、传感器静态 TF 和 `/odom` 桥接。定位模式的 TF 分工为：

```text
map --AMCL--> odom_combined --odom_tf_broadcaster--> base_footprint
                                                    |--static--> laser
                                                    |--static--> gyro_link
```

AMCL 与 Cartographer 不应同时发布 `map -> odom_combined`，里程计 TF 也只应有
一个发布者。当前建图实例曾同时存在 Cartographer 和里程计桥接发布的
`odom_combined -> base_footprint`；切换到 AMCL 后由桥接独占该 TF。

小车端启动（在 SSH 会话中）：

```bash
cd /home/wheeltec/robocup_ws
source /opt/ros/humble/setup.bash
source /home/wheeltec/wheeltec_ros2/install/setup.bash
source install/setup.bash
ros2 launch robocup_bringup navigation.launch.py \
  map:=/home/wheeltec/robocup_ws/maps/slam_20261014_191228/map.yaml
```

默认复用已有 TF。只有对应 TF 发布者未运行时，才加 `start_odom_tf:=true` 或
在已校准配置下加 `start_sensor_tf:=true`。

启动后默认等待初始位置。电脑端用 RViz 的 **2D Pose Estimate** 在地图上标记
小车当前位置与朝向，确认激光点对齐墙面后，用 **2D Goal Pose** 指定目标。
当前车端版本的 BT navigator 支持 `/goal_pose`，因此可用标准 RViz 目标工具。

若在同一次运行中由 SLAM 切换，且小车没有移动，可读取切换前的 SLAM 位姿，
作为 `set_initial_pose:=true initial_pose_x:=... initial_pose_y:=...
initial_pose_yaw:=...` 的启动参数。这些坐标不应在下次启动时盲目复用。

只运行定位时加 `start_navigation:=false`。进行隔离检查时，可把导航速度输出
改到 `cmd_vel_topic:=/cmd_vel_test`；该话题不会连接到底盘。

电脑端可视化：

```bash
cd /home/yxc/桌面/ros2
source /opt/ros/humble/setup.bash
source install/setup.bash
rviz2 -d src/robocup_bringup/config/navigation.rviz
```

取消任务并停车（电脑端或小车端）：

```bash
ros2 run robocup_bringup stop_navigation
```

该命令取消 `navigate_to_pose`、`navigate_through_poses`、`follow_waypoints` 的
活动目标，然后持续一秒发送零速度。不要在导航期间同时运行向 `/cmd_vel`
发布指令的键盘遥控节点。

### 车型与参数依据

车端 `turn_on_wheeltec_robot.launch.py` 选择 `mini_mec_robot.urdf`。读取各碰撞 STL，
按 URDF 关节与碰撞原点变换后，模型 XY 边界为：

```text
x: [-0.134809, 0.131491] m
y: [-0.114911, 0.115089] m
长 × 宽: 0.266300 × 0.230000 m
```

`config/nav2_params.yaml` 使用覆盖这些边界的矩形并增加 `footprint_padding: 0.02`，
配置全向 AMCL 与 DWB。模型尺寸包含 URDF 中的底盘、轮子、雷达及相机；额外安装
的结构需要补入 footprint。该依据是车端模型，不是实车测量。

导航平移速度不超过 0.15 m/s，横向分量上限 0.10 m/s，角速度上限 0.4 rad/s。
速度经 `/cmd_vel_nav -> velocity_smoother -> /cmd_vel` 输出，输入超时 0.5 秒后
平滑降至零。真实速度与制动距离仍取决于底盘及里程计校准。

全局与局部膨胀半径均为 0.20 m。车端日志曾出现规划/恢复请求确认超时及
控制循环超时，故 BT 的 `default_server_timeout` 从 20 ms 调整为 1000 ms，
DWB 采样改为 8 × 5 × 12，减少轨迹评估开销。该调整已针对观察到的错误，
实车通过狭窄区域的效果还需要重新发送目标验证。

## 当前已知事项

- 当前车上能看到 `/odom`、`/imu/data_raw` 和 Gemini 图像话题。
- 雷达已在 `/scan` 发布，frame_id 为 `laser`；IMU frame_id 为 `gyro_link`。
- 当前运行的激光静态 TF 沿用车端 mini_mec 默认外参 `[0.03163, 0.00009, 0.09502]`，
  IMU 沿用零偏移。这些是厂家配置，尚未实测校准；`sensor_mounts.yaml` 继续保持关闭。
- `ai_msgs` 是机器人侧 DNN 示例使用的自定义接口，本机若未安装该接口，不能在本机直接 `ros2 topic echo /dnn_node_sample`。
