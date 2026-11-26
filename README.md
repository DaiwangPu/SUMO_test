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

## Windows 批量实验

项目已在 Eclipse SUMO 1.24 和 Python 3.13 上验证。将 Python 和 SUMO 的 `bin` 目录加入 PATH，并确保 Python 能导入 `traci`。若通过 SUMO 安装目录提供 TraCI，将 `SUMO_HOME` 设为安装目录，脚本会从其 `tools` 目录加载。

1. 用 Excel 或记事本打开 [experiments.csv](experiments.csv)，一行填写一个场景，并保存为逗号分隔的 UTF-8 CSV。
2. 双击仓库根目录下的 [run_experiments.cmd](run_experiments.cmd)。使用 IDE 时也可以直接运行 [run_experiments.py](bus_lane_corridor/run_experiments.py)。
3. 打开 `bus_lane_corridor/outputs/experiments/` 下最新批次中的 `batch_summary.csv`，查看各场景的结果。

| 表格列 | 填写方式 |
| --- | --- |
| `scenario` | 场景名称，例如 `q900` |
| `social_vph` | 三类社会车辆合计流量，单位为辆/h |
| `cav_weight`、`chv_weight`、`hv_weight` | 三类相对权重。例如 `1,1,1` 各占三分之一，`2,3,5` 分别占 20%、30%、50% |
| `bus_vph` | 独立的公交流量，单位为辆/h |
| `seed` | 随机种子，留空时为 23423 |

表中预填了 600、900、1200 辆/h 三组社会车流量，公交均为 60 辆/h。程序按表格顺序逐组运行，每组完成后保存独立的发车需求、TraCI 时序、车辆轨迹、换道和行程文件。每次双击创建一个新批次目录，其中还有本次实验表的副本。

汇总表为每组记录配置流量、各车型到达数，并分别统计社会车辆与公交的平均行程时间、在路等待时间和发车延迟。行程指标基于已到达车辆，某类没有到达车辆时相应均值留空。程序会先检查表格。通过检查后，如果某组运行失败，会在汇总表中标明并继续处理其余组。

## 单场景运行

如需使用 SUMO-GUI 查看单个场景，可在 IDE 中为 `run_traci.py` 添加 `--gui` 参数，或在终端执行以下命令。绘图需要 Matplotlib。

```powershell
cd .\bus_lane_corridor
python .\run_traci.py --gui
python .\plot_results.py
```

省略 `--gui` 可使用命令行模式运行。SUMO 以 0.1 s 步长推进仿真，TraCI 时序和轨迹每 1 s 采样。

结果写入 `bus_lane_corridor/outputs/`。其中 `traci_timeseries.csv` 记录信号状态和末端各车道的排队、速度，`tripinfo.xml` 记录行程和等待时间，`lanechanges.xml` 记录换道原因，`fcd.xml` 记录车辆轨迹。绘图脚本生成 `corridor_timeseries.png`。

## 修改单场景与路网

社会车辆每类的流量等于总流量乘该类占比。比例依次为 CAV、CHV、HV，三项之和为 1。公交流量独立设置。以下命令按当前默认值生成 `demand.rou.xml`。

```powershell
python .\generate_demand.py --social-vph 900 --ratios 1/3 1/3 1/3 --bus-vph 60
```

在 [routes.rou.xml](bus_lane_corridor/routes.rou.xml) 中调整车型和跟驰参数。修改路网源文件后，在场景目录运行 `.\build_network.ps1` 重新生成供 SUMO 加载的 `network.net.xml`。参阅 [场景说明](bus_lane_corridor/README.md) 了解文件与参数的对应关系。
