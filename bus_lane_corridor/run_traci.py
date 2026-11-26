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


def main() -> None:
    args = parse_args()
    traci = import_traci()
    OUTPUT_DIR.mkdir(exist_ok=True)

    sumo_binary = args.sumo_binary or ("sumo-gui" if args.gui else "sumo")
    command = [
        sumo_binary,
        "-c",
        str(SCENARIO_DIR / "scenario.sumocfg"),
        "--start",
        "--quit-on-end",
    ]

    csv_path = OUTPUT_DIR / "traci_timeseries.csv"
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

    print(f"Saved TraCI time series to: {csv_path}")


if __name__ == "__main__":
    main()
