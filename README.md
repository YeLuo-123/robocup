# RoboCup 小车项目

WHEELTEC X5 小车的独立代码仓库。包含网页控制台、Cartographer 建图、AMCL 定位、Nav2 导航、区域与多点任务、语音房间导航，以及 YOLO-World v2 视觉寻物。

本地项目目录：`C:\Users\32839\Desktop\robocup`。

独立 GitHub 仓库：[YeLuo-123/robocup](https://github.com/YeLuo-123/robocup)。

## 代码与使用说明

- [x5_http_console](x5_http_console/README.md)：网页、ROS 启动与导航参数、任务调度、语音与视觉服务、部署和测试说明。
- [自主探索](x5_http_console/exploration.py)：开始播报、前沿目标调度、结束检查与自动保存。
- [导航参数](x5_http_console/config/nav2_params.yaml)：AMCL、NavFn A*、Rotation Shim、DWB 和代价地图参数。
- [robocup_bringup](ros2_ws/src/robocup_bringup/README.md)：从车端只读备份的自定义 ROS 功能包，包含 TF 桥接、Cartographer 和 Nav2 启动文件。
- [迁移记录](MIGRATION.json)：分离时的源提交，以及原始文件的 SHA-256。
- [备份清单](BACKUP_MANIFEST.json)：本仓库所选文件的字节数和 SHA-256。

机载程序目录仍为 `/home/wheeltec/x5_http_console`，网页地址为 `http://192.168.0.108:8080/`。本次仅分离和备份代码，不改变小车服务、参数或运行状态。

## 当前状态

语音房间导航已有现场成功记录；自主探索当前为自定义的简化 Frontier 实现。目标排除、重试和目标评分仍有已知限制，整场实车自主探索尚未完成验收。历史验证条件详见模块 README 与 `config/*acceptance.json`。

运行依赖车端 ROS 2 Humble、Nav2、Cartographer、原厂雷达/底盘驱动。自定义 `robocup_bringup` 源码已备份在 `ros2_ws/src`；恢复时将其放到车端 `~/robocup_ws/src`，在 `~/robocup_ws` 执行 `colcon build --symlink-install --packages-select robocup_bringup`，以生成程序使用的 `/home/wheeltec/robocup_ws/install/setup.bash`。原厂驱动继续使用车上已有安装。视觉和语音模型通过模块内下载脚本准备，依赖见 `vision_requirements.txt` 和 `asr_requirements.txt`。

## 更新云端备份

```powershell
node tools/prepare_backup.mjs
node tools/prepare_backup.mjs --verify
git add .
git diff --cached --stat
git commit -m "Update RoboCup robot code"
git push origin main
```

源码、配置、网页、服务文件、测试和部署记录纳入备份。模型权重、真实场地地图、区域标注、日志、录音、缓存和设备凭据不在当前代码备份范围内。
