# 三车道公交专用道走廊（SUMO 基础场景）

这个场景按以下规则建立：

- 单向道路总长 **1000 m**，行驶方向为 `x = 0 → 1000` m；
- 共 3 条车道，SUMO 的 **lane 0 是最右侧车道**，且全程仅允许公交车使用；
- `main_0` 为前 900 m，普通车只能在 lane 1 和 lane 2 之间换道；
- `main_1` 为末端 100 m，所有常规车辆均被禁止换道；
- 终点信号灯周期为 63 s：绿灯 30 s → 黄灯 3 s → 红灯 30 s；
- 自带 CAV、CHV、HV 三类社会车流和独立的公交流，以及可导出逐秒运行数据的 TraCI 脚本。

## 文件说明

| 文件 | 用途 |
| --- | --- |
| `network.nod.xml` | 节点，包括 900 m 分界点与终点信号灯 |
| `network.edg.xml` | 三车道路段和车道权限/换道规则 |
| `network.con.xml` | 各车道一一对应的连接关系 |
| `network.tll.xml` | 固定配时信号控制方案 |
| `routes.rou.xml` | 四类车辆的驾驶模型、参数和行驶路线 |
| `generate_demand.py` | 按社会车辆总流量、三类比例和独立的公交流量生成需求 |
| `demand.rou.xml` | 当前仿真加载的发车时间、车道和车流量 |
| `scenario.sumocfg` | SUMO 运行配置 |
| `build_network.ps1` | 用 `netconvert` 生成 `network.net.xml` |
| `run_traci.py` | TraCI 启动、逐秒采集并导出 CSV |
| `plot_results.py` | 绘制 TraCI 导出的排队和速度图 |

## 运行方式

如需顺序运行多组流量，编辑根目录的 [experiments.csv](../experiments.csv) 后双击 [run_experiments.cmd](../run_experiments.cmd)。批量设置与结果说明见 [项目 README](../README.md#windows-批量实验)。

在此目录打开 PowerShell 后依次执行：

```powershell
.\build_network.ps1
python .\run_traci.py --gui
python .\plot_results.py
```

不需要可视化界面时，去掉 `--gui`：

```powershell
python .\run_traci.py
```

输出文件将位于 `outputs/`：

- `traci_timeseries.csv`：逐秒车辆数、各车道排队长度、平均速度与信号状态；
- `tripinfo.xml`：每辆车的旅行时间、等待时间等；
- `lanechanges.xml`：换道事件，可用来验证末端 100 m 没有换道；
- `fcd.xml`：逐秒采样的车辆轨迹；
- `corridor_timeseries.png`：`plot_results.py` 生成的图。

## 建模约定

SUMO 车道序号由右向左递增，因此此场景中的车道含义为：

| 车道 ID 后缀 | 物理位置 | 允许车型 |
| --- | --- | --- |
| `_0` | 最右侧 | `bus` |
| `_1` | 中间 | `passenger` |
| `_2` | 最左侧 | `passenger` |

为了让“前 900 m 可换道、末端 100 m 禁止换道”精确生效，道路在 900 m 处分为两条连续 edge。这不会改变实际道路总长度，也不会引入交叉口信号控制。

## 车型与交通需求

| 车型 | 跟驰模型 | 初始设定 |
| --- | --- | --- |
| CAV（网联自动驾驶社会车辆） | CACC | 协同自适应巡航，期望时距参数为 1.0 s |
| CHV（网联人工驾驶社会车辆） | IDM | 人工跟驰，期望时距参数为 1.2 s |
| HV（非网联人工驾驶社会车辆） | Krauss | 人工跟驰，期望时距参数为 1.2 s，含驾驶随机性 |
| 公交（网联人工驾驶） | IDM | 期望时距参数为 1.8 s，采用公交车身尺寸和加速度 |

这些参数为仿真初值。网联标记 `connected` 可由 TraCI 从车型读取。SUMO 的 CACC 在跟驰间距控制中对 CACC 前车使用协同策略，对其他前车采用 ACC。仿真步长为 0.1 s，CHV 和公交的决策间隔为 0.5 s，HV 为 1 s。TraCI 与 FCD 每 1 s 采样一次。

四类车都将 `lcKeepRight` 设为 0。公交通过 `departLane="0"` 发车，车型本身关闭主动换道，普通车道的准入权限也仅允许 `passenger`。社会车辆使用显式的 `departLane="1"` 或 `departLane="2"`，公交道开放给社会车辆后，发车位置仍由这里的车道号决定。

发车时段为仿真开始后的 900 s。三类社会车的输入流量分别为「社会车辆总流量 × 该类占比」。生成器将每类社会车辆交替安排在车道 1、2 发车，并错开各车型的计划发车时间。当前三类各 300 辆/h，公交为独立的 60 辆/h。有限时段内的发车数为整数，调整比例后按实际仿真记录统计。

修改需求时，运行以下命令重新生成 `demand.rou.xml`。比例顺序为 CAV、CHV、HV，支持分数或小数，三项之和须为 1。

```powershell
python .\generate_demand.py --social-vph 900 --ratios 1/3 1/3 1/3 --bus-vph 60
python .\run_traci.py --gui
```
