"""Run the corridor through TraCI and export a one-second aggregate time series."""

from __future__ import annotations

import argparse
import csv
import os
import sys
from pathlib import Path


SCENARIO_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SCENARIO_DIR / "outputs"
LANE_IDS = ("main_0_0", "main_0_1", "main_0_2", "main_1_0", "main_1_1", "main_1_2")


def import_traci():
    """Import TraCI, adding SUMO's tools folder when SUMO_HOME is available."""
    try:
        import traci  # type: ignore

        return traci
    except ImportError:
        sumo_home = os.environ.get("SUMO_HOME")
        if sumo_home:
            tools_dir = Path(sumo_home) / "tools"
            sys.path.append(str(tools_dir))
            import traci  # type: ignore

            return traci
        raise RuntimeError(
            "Unable to import traci. Set SUMO_HOME or add <SUMO_HOME>/tools to PYTHONPATH."
        )


def mean_speed(traci, lane_id: str) -> float:
    vehicle_ids = traci.lane.getLastStepVehicleIDs(lane_id)
    if not vehicle_ids:
        return 0.0
    return sum(traci.vehicle.getSpeed(vehicle_id) for vehicle_id in vehicle_ids) / len(vehicle_ids)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gui", action="store_true", help="Run SUMO-GUI instead of SUMO.")
    parser.add_argument(
        "--sumo-binary",
        default=None,
        help="Path/name of SUMO binary. Defaults to sumo or sumo-gui.",
    )
    return parser.parse_args()


def run_scenario(
    *,
    demand_file: Path | None = None,
    output_dir: Path = OUTPUT_DIR,
    seed: int | None = None,
    gui: bool = False,
    sumo_binary: str | None = None,
) -> Path:
    """Run once with an optional scenario-specific demand, seed, and output location."""
    traci = import_traci()
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    command = [
        sumo_binary or ("sumo-gui" if gui else "sumo"),
        "-c",
        str(SCENARIO_DIR / "scenario.sumocfg"),
        "--start",
        "--quit-on-end",
    ]
    if demand_file is not None:
        command += ["--route-files", f"{SCENARIO_DIR / 'routes.rou.xml'},{demand_file.resolve()}"]
    if seed is not None:
        command += ["--seed", str(seed)]
    if output_dir != OUTPUT_DIR:
        command += [
            "--tripinfo-output", str(output_dir / "tripinfo.xml"),
            "--lanechange-output", str(output_dir / "lanechanges.xml"),
            "--fcd-output", str(output_dir / "fcd.xml"),
            "--summary-output", str(output_dir / "summary.xml"),
        ]

    csv_path = output_dir / "traci_timeseries.csv"
    traci.start(command)
    try:
        with csv_path.open("w", newline="", encoding="utf-8") as csv_file:
            columns = [
                "time_s",
                "signal_state",
                "vehicles_in_network",
                "bus_lane_queue",
                "normal_lane_1_queue",
                "normal_lane_2_queue",
                "bus_lane_mean_speed_mps",
                "normal_lane_1_mean_speed_mps",
                "normal_lane_2_mean_speed_mps",
            ]
            writer = csv.DictWriter(csv_file, fieldnames=columns)
            writer.writeheader()

            sample_time = traci.simulation.getTime() + 1
            while traci.simulation.getMinExpectedNumber() > 0:
                # SUMO advances its internal subsecond steps up to this sample.
                traci.simulationStep(sample_time)

                writer.writerow(
                    {
                        "time_s": int(traci.simulation.getTime()),
                        "signal_state": traci.trafficlight.getRedYellowGreenState("tls_end"),
                        "vehicles_in_network": len(traci.vehicle.getIDList()),
                        "bus_lane_queue": traci.lane.getLastStepHaltingNumber("main_1_0"),
                        "normal_lane_1_queue": traci.lane.getLastStepHaltingNumber("main_1_1"),
                        "normal_lane_2_queue": traci.lane.getLastStepHaltingNumber("main_1_2"),
                        "bus_lane_mean_speed_mps": round(mean_speed(traci, "main_1_0"), 3),
                        "normal_lane_1_mean_speed_mps": round(mean_speed(traci, "main_1_1"), 3),
                        "normal_lane_2_mean_speed_mps": round(mean_speed(traci, "main_1_2"), 3),
                    }
                )
                sample_time += 1
    finally:
        traci.close()

    return csv_path


def main() -> None:
    args = parse_args()
    csv_path = run_scenario(gui=args.gui, sumo_binary=args.sumo_binary)
    print(f"Saved TraCI time series to: {csv_path}")


if __name__ == "__main__":
    main()
