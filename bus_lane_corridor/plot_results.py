"""Plot queues and mean speeds from run_traci.py output."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties


SCENARIO_DIR = Path(__file__).resolve().parent
DEFAULT_CSV = SCENARIO_DIR / "outputs" / "traci_timeseries.csv"
DEFAULT_PNG = SCENARIO_DIR / "outputs" / "corridor_timeseries.png"


def chinese_font() -> FontProperties | None:
    """Use a common Windows CJK font when it is available."""
    font_path = Path(r"C:\Windows\Fonts\NotoSansSC-VF.ttf")
    return FontProperties(fname=font_path) if font_path.exists() else None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--output", type=Path, default=DEFAULT_PNG)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cjk_font = chinese_font()
    if not args.input.exists():
        raise FileNotFoundError(f"Missing {args.input}. Run run_traci.py first.")

    with args.input.open(encoding="utf-8", newline="") as csv_file:
        rows = list(csv.DictReader(csv_file))

    time_s = [float(row["time_s"]) for row in rows]
    queue_columns = {
        "公交专用道": "bus_lane_queue",
        "普通车道 1": "normal_lane_1_queue",
        "普通车道 2": "normal_lane_2_queue",
    }
    speed_columns = {
        "公交专用道": "bus_lane_mean_speed_mps",
        "普通车道 1": "normal_lane_1_mean_speed_mps",
        "普通车道 2": "normal_lane_2_mean_speed_mps",
    }

    fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True, constrained_layout=True)
    for label, column in queue_columns.items():
        axes[0].plot(time_s, [float(row[column]) for row in rows], label=label)
    axes[0].set_ylabel("末端 100 m 排队车辆数", fontproperties=cjk_font)
    axes[0].set_title("公交专用道走廊运行状态", fontproperties=cjk_font)
    axes[0].grid(alpha=0.3)
    axes[0].legend(prop=cjk_font)

    for label, column in speed_columns.items():
        speeds_kmh = [float(row[column]) * 3.6 for row in rows]
        axes[1].plot(time_s, speeds_kmh, label=label)
    axes[1].set_xlabel("仿真时间 (s)", fontproperties=cjk_font)
    axes[1].set_ylabel("末端 100 m 平均速度 (km/h)", fontproperties=cjk_font)
    axes[1].grid(alpha=0.3)
    axes[1].legend(prop=cjk_font)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=160)
    print(f"Saved plot to: {args.output}")


if __name__ == "__main__":
    main()
