"""Run the scenarios listed in experiments.csv and save one result folder per row."""

from __future__ import annotations

import csv
import io
import re
import sys
from argparse import ArgumentTypeError
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from statistics import fmean
from xml.etree import ElementTree as ET

from generate_demand import SOCIAL_TYPES, nonnegative_fraction, write_demand
from run_traci import OUTPUT_DIR, SCENARIO_DIR, run_scenario


SETTINGS_FILE = SCENARIO_DIR.parent / "experiments.csv"
RESULTS_DIR = OUTPUT_DIR / "experiments"
DEFAULT_SEED = 23423
WEIGHT_COLUMNS = ("cav_weight", "chv_weight", "hv_weight")
INPUT_COLUMNS = ("scenario", "social_vph", *WEIGHT_COLUMNS, "bus_vph")
VEHICLE_TYPES = (*SOCIAL_TYPES, "bus")
TRIP_METRICS = {
    "mean_travel_time_s": "duration",
    "mean_waiting_time_s": "waitingTime",
    "mean_depart_delay_s": "departDelay",
}
SUMMARY_COLUMNS = (
    "scenario", "status", "folder", "seed",
    "social_vph", "cav_vph", "chv_vph", "hv_vph", "bus_vph",
    "arrived", "cav_arrived", "chv_arrived", "hv_arrived", "bus_arrived",
    *(f"{group}_{metric}" for group in ("social", "bus") for metric in TRIP_METRICS),
    "error",
)


@dataclass(frozen=True)
class Experiment:
    name: str
    social_vph: Fraction
    ratios: tuple[Fraction, ...]
    bus_vph: Fraction
    seed: int


def parse_number(row: dict[str, str], column: str) -> Fraction:
    try:
        return nonnegative_fraction(row[column].strip())
    except ArgumentTypeError as exc:
        raise ValueError(f"{column} 须填写非负数。") from exc


def parse_experiments(settings: str) -> list[Experiment]:
    reader = csv.DictReader(io.StringIO(settings), strict=True)
    missing = [column for column in INPUT_COLUMNS if column not in (reader.fieldnames or [])]
    if missing:
        raise ValueError(f"缺少列 {', '.join(missing)}。请保存为逗号分隔的 CSV。")

    experiments = []
    for row in reader:
        try:
            if None in row or any(row[column] is None for column in INPUT_COLUMNS):
                raise ValueError("此行的列数与表头不一致。")
            if not any(value.strip() for value in row.values() if value is not None):
                continue

            name = row["scenario"].strip()
            if not name:
                raise ValueError("scenario 须填写场景名称。")
            social_vph = parse_number(row, "social_vph")
            bus_vph = parse_number(row, "bus_vph")
            weights = tuple(parse_number(row, column) for column in WEIGHT_COLUMNS)
            total_weight = sum(weights)
            if total_weight == 0 and social_vph != 0:
                raise ValueError("社会车流量大于零时，至少一类社会车的权重应大于零。")
            ratios = (
                tuple(weight / total_weight for weight in weights)
                if total_weight else (Fraction(1, 3),) * len(SOCIAL_TYPES)
            )
            try:
                seed = int((row.get("seed") or "").strip() or DEFAULT_SEED)
            except ValueError as exc:
                raise ValueError("seed 须填写整数。") from exc
            if not 0 <= seed <= 2_147_483_647:
                raise ValueError("seed 须在 0 至 2147483647 之间。")
        except ValueError as exc:
            raise ValueError(f"实验表第 {reader.line_num} 行，{exc}") from exc
        experiments.append(Experiment(name, social_vph, ratios, bus_vph, seed))

    if not experiments:
        raise ValueError("请在实验表中至少填写一组流量。")
    return experiments


def summarize_trips(trip_file: Path) -> dict[str, int | str]:
    trips = [trip for trip in ET.parse(trip_file).iter("tripinfo") if float(trip.attrib["arrival"]) >= 0]
    counts = Counter(trip.attrib["vType"] for trip in trips)
    metrics: dict[str, int | str] = {"arrived": len(trips)}
    for vehicle_type in VEHICLE_TYPES:
        metrics[f"{vehicle_type.lower()}_arrived"] = counts[vehicle_type]

    social_trips = [trip for trip in trips if trip.attrib["vType"] in SOCIAL_TYPES]
    bus_trips = [trip for trip in trips if trip.attrib["vType"] == "bus"]
    for group, group_trips in (("social", social_trips), ("bus", bus_trips)):
        if group_trips:
            for metric, attribute in TRIP_METRICS.items():
                mean = fmean(float(trip.attrib[attribute]) for trip in group_trips)
                metrics[f"{group}_{metric}"] = f"{mean:.3f}"
    return metrics


def main() -> int:
    try:
        settings = SETTINGS_FILE.read_text(encoding="utf-8-sig")
        experiments = parse_experiments(settings)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"无法读取 {SETTINGS_FILE.name}，{exc}", file=sys.stderr)
        return 1

    batch_dir = RESULTS_DIR / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    batch_dir.mkdir(parents=True)
    (batch_dir / SETTINGS_FILE.name).write_text(settings, encoding="utf-8-sig")
    summary_path = batch_dir / "batch_summary.csv"
    failures = 0
    with summary_path.open("w", encoding="utf-8-sig", newline="") as summary_file:
        writer = csv.DictWriter(summary_file, fieldnames=SUMMARY_COLUMNS)
        writer.writeheader()
        for index, experiment in enumerate(experiments, start=1):
            slug = re.sub(r"[^A-Za-z0-9_-]+", "_", experiment.name).strip("_")[:48]
            case_dir = batch_dir / (f"{index:02d}_{slug}" if slug else f"{index:02d}")
            row = {
                "scenario": experiment.name,
                "folder": case_dir.name,
                "seed": experiment.seed,
            }
            print(f"[{index}/{len(experiments)}] 正在运行 {experiment.name}", flush=True)
            try:
                row.update(social_vph=float(experiment.social_vph), bus_vph=float(experiment.bus_vph))
                case_dir.mkdir()
                demand_file = case_dir / "demand.rou.xml"
                rates = write_demand(
                    demand_file, social_vph=experiment.social_vph,
                    ratios=experiment.ratios, bus_vph=experiment.bus_vph,
                )
                row.update({f"{kind.lower()}_vph": float(rate) for kind, rate in rates.items()})
                run_scenario(demand_file=demand_file, output_dir=case_dir, seed=experiment.seed)
                row.update(summarize_trips(case_dir / "tripinfo.xml"))
                row["status"] = "ok"
                print(f"  完成，到达 {row['arrived']} 辆，已保存到 {case_dir.name}")
            except Exception as exc:
                failures += 1
                row.update(status="failed", error=str(exc))
                print(f"  运行失败，{exc}", file=sys.stderr)
            writer.writerow(row)
            summary_file.flush()

    print(f"批量实验完成，成功 {len(experiments) - failures} 组，失败 {failures} 组。")
    print(f"结果汇总位于 {summary_path}")
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
