# SUMO 公交专用道仿真

使用 Eclipse SUMO 和 Python TraCI 模拟一段单向、长 1000 m 的三车道路段，支持调整各车型流量并采集排队、车速、换道和行程数据。场景文件位于 [bus_lane_corridor](bus_lane_corridor/)。

## 场景

最右侧 0 号车道是公交专用道，公交在该车道发车并关闭主动换道。社会车辆从 1、2 号车道发车，可在前 900 m 的两条社会车道之间换道。末端 100 m 禁止换道。末端信号以绿灯 30 s、黄灯 3 s、红灯 30 s 循环。四类车均关闭靠右换道动机。

| 车辆 | 跟驰模型 | 默认流量 |
| --- | --- | ---: |
| CAV 网联自动驾驶 | CACC | 300 辆/h |
| CHV 网联人工驾驶 | IDM | 300 辆/h |
| HV 非网联人工驾驶 | Krauss | 300 辆/h |
| 网联人工驾驶公交 | IDM | 60 辆/h |

## 快速运行

项目已在 Eclipse SUMO 1.24 和 Python 3.13 上验证。将 SUMO 的 `bin` 目录加入 PATH，并确保 Python 能导入 `traci`。若通过 SUMO 安装目录提供 TraCI，将 `SUMO_HOME` 设为安装目录，脚本会从其 `tools` 目录加载。绘图需要 Matplotlib。

在仓库根目录打开 PowerShell。

```powershell
cd .\bus_lane_corridor
python .\run_traci.py --gui
python .\plot_results.py
```

省略 `--gui` 可使用命令行模式运行。SUMO 以 0.1 s 步长推进仿真，TraCI 时序和轨迹每 1 s 采样。

结果写入 `bus_lane_corridor/outputs/`。其中 `traci_timeseries.csv` 记录信号状态和末端各车道的排队、速度，`tripinfo.xml` 记录行程和等待时间，`lanechanges.xml` 记录换道原因，`fcd.xml` 记录车辆轨迹。绘图脚本生成 `corridor_timeseries.png`。

## 修改场景

社会车辆每类的流量等于总流量乘该类占比。比例依次为 CAV、CHV、HV，三项之和为 1。公交流量独立设置。以下命令按当前默认值生成 `demand.rou.xml`。

```powershell
python .\generate_demand.py --social-vph 900 --ratios 1/3 1/3 1/3 --bus-vph 60
```

在 [routes.rou.xml](bus_lane_corridor/routes.rou.xml) 中调整车型和跟驰参数。修改路网源文件后，在场景目录运行 `.\build_network.ps1` 重新生成供 SUMO 加载的 `network.net.xml`。参阅 [场景说明](bus_lane_corridor/README.md) 了解文件与参数的对应关系。
