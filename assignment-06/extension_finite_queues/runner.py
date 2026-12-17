#!/usr/bin/env python3
"""
Finite-capacity extension: the same study as ../runner.py, but every queue
holds at most queue_capacity = 10 parts.

Configurations:
  * shared oven with FIFO and with priority repair (the 18 runs of the main
    study, now with finite queues),
  * dual oven with FIFO repair (9 runs), to see whether it still helps.

Besides flow time and queue lengths it records where work in progress is
lost or blocked: emissions dropped at queues 1 and 2, parts discarded after
blocking too long, and the time each station spends blocked.

Run from this folder:
    python runner.py
    cd assignment_output && gnuplot plot.gnuplot
"""

import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# this folder first (its own atomicdevs.py and system.py), then the parent
# folder for the unchanged environment.py and plot_template.py
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from pypdevs.simulator import Simulator

from atomicdevs import RepairPolicy
from plot_template import (
    make_plot_box_script,
    make_plot_frequency_script,
    make_plot_products_script,
)
from system import ProductionLine

## Parameters ##

target_num = 500
seed = 0
arrival_rate = 1.0 / 600.0  # one A and one B every 10 minutes, on average
oven_time = 3 * 60.0
process_time = 5 * 60.0
combine_time = 4 * 60.0
repair_time = 10 * 60.0
rest_delay = 1.0
queue_capacity = 10
spoil_after_oven = 5 * 60.0     # longest a blocked oven keeps its part
spoil_after_process = 7 * 60.0  # longest a blocked process A/B keeps its part

repairmen_counts = [1, 2, 4]
# (dual oven?, policy, file label, plot title)
configurations = [
    (False, RepairPolicy.FIFO, "finite_fifo", "finite queues, FIFO"),
    (False, RepairPolicy.PRIORITY, "finite_priority", "finite queues, priority"),
    (True, RepairPolicy.FIFO, "finite_dualoven_fifo", "finite queues, dual oven, FIFO"),
]

# One CSV per breakdown rate and configuration. Rate is in breakdowns per second.
break_rates = [
    (0.0, "0", "0"),
    (1.0 / 600.0, "1over600", "1/600"),
    (1.0 / 180.0, "1over180", "1/180"),
]

outdir = "assignment_output"
ALL_STATIONS = ("oven", "ovenA", "ovenB", "processA", "processB", "combiner")
QUEUE_NAMES = ("1", "2", "3", "4", "5", "6", "7")


def run_once(break_rate, num_repairmen, repair_policy, dual_oven):
    model = ProductionLine(
        seed=seed,
        target_num=target_num,
        arrival_rate=arrival_rate,
        oven_time=oven_time,
        process_time=process_time,
        combine_time=combine_time,
        repair_time=repair_time,
        rest_delay=rest_delay,
        break_rate=break_rate,
        num_repairmen=num_repairmen,
        repair_policy=repair_policy,
        queue_capacity=queue_capacity,
        spoil_after_oven=spoil_after_oven,
        spoil_after_process=spoil_after_process,
        dual_oven=dual_oven,
    )
    sim = Simulator(model)
    sim.setClassicDEVS()
    # sim.setVerbose()
    sim.setTerminationCondition(lambda time, m: m.sink.termination_condition())
    sim.simulate()

    products = model.sink.state.products
    if len(products) < target_num:
        raise RuntimeError(
            f"Sink collected {len(products)} products, expected {target_num}."
        )
    simulation_time = model.sink.state.current_time
    flows = [product.flow_time for product in products]
    mean_flow = sum(flows) / len(flows)
    throughput = target_num / (simulation_time / 3600.0)
    print(
        f"  shipped {len(products)} in {simulation_time / 60:.1f} min "
        f"({throughput:.2f} per hour), mean flow {mean_flow / 60:.2f} min"
    )
    queue_averages = {}
    for name in QUEUE_NAMES:
        queue_averages[name] = model.queues[name].get_average_length(simulation_time)
    print("  average queue lengths: " + ", ".join(
        f"Q{name} {queue_averages[name]:.2f}" for name in QUEUE_NAMES))

    # where work in progress is lost
    dropped = {
        "A": model.queues["1"].state.discarded,
        "B": model.queues["2"].state.discarded,
    }
    print(f"  emissions dropped at full queue 1/2: A {dropped['A']}, B {dropped['B']}")

    station_stats = {}
    for name, station in model.stations.items():
        stats = station.get_statistics(simulation_time)
        stats["time_blocked"] = station.state.time_blocked
        if station.state.phase == "blocked":  # blocked interval still open
            stats["time_blocked"] += simulation_time - station.state.current_time
        stats["discarded"] = sum(station.state.discarded.values())
        station_stats[name] = stats
        print(
            f"  {name}: completed {stats['num_completed']}, "
            f"breakdowns {stats['num_breakdowns']}, "
            f"utilization {stats['utilization'] * 100:.1f}%, "
            f"blocked {stats['time_blocked'] / simulation_time * 100:.1f}%, "
            f"discarded after blocking {stats['discarded']}"
        )
    return flows, simulation_time, mean_flow, throughput, queue_averages, dropped, station_stats


def main():
    os.makedirs(outdir, exist_ok=True)
    plots_products = []
    plots_box = []
    plots_freq = []
    summary_path = os.path.join(outdir, "summary.csv")
    with open(summary_path, "w", newline="") as summary_file:
        header = [
            "break_rate",
            "configuration",
            "repairmen",
            "sim_minutes",
            "throughput_per_hour",
            "mean_flow_minutes",
            "max_flow_minutes",
            "dropped_emissions_A",
            "dropped_emissions_B",
        ]
        header += [f"queue_{name}" for name in QUEUE_NAMES]
        for name in ALL_STATIONS:
            header += [f"{name}_completed", f"{name}_breakdowns", f"{name}_utilization",
                       f"{name}_blocked_fraction", f"{name}_discarded"]
        # stations that do not exist in a layout are left empty
        writer = csv.DictWriter(summary_file, fieldnames=header, restval="")
        writer.writeheader()

        for break_rate, label, title in break_rates:
            for dual_oven, policy, config_label, config_title in configurations:
                columns = []
                for num_repairmen in repairmen_counts:
                    print(
                        f"Run simulation: break_rate={title}, "
                        f"configuration={config_label}, repairmen={num_repairmen}"
                    )
                    (flows, simulation_time, mean_flow, throughput, queue_averages,
                     dropped, station_stats) = run_once(break_rate, num_repairmen, policy, dual_oven)
                    columns.append(flows)
                    row = {
                        "break_rate": title,
                        "configuration": config_label,
                        "repairmen": num_repairmen,
                        "sim_minutes": f"{simulation_time / 60:.6f}",
                        "throughput_per_hour": f"{throughput:.6f}",
                        "mean_flow_minutes": f"{mean_flow / 60:.6f}",
                        "max_flow_minutes": f"{max(flows) / 60:.6f}",
                        "dropped_emissions_A": dropped["A"],
                        "dropped_emissions_B": dropped["B"],
                    }
                    for name in QUEUE_NAMES:
                        row[f"queue_{name}"] = f"{queue_averages[name]:.6f}"
                    for name, stats in station_stats.items():
                        row[f"{name}_completed"] = stats["num_completed"]
                        row[f"{name}_breakdowns"] = stats["num_breakdowns"]
                        row[f"{name}_utilization"] = f"{stats['utilization']:.6f}"
                        row[f"{name}_blocked_fraction"] = f"{stats['time_blocked'] / simulation_time:.6f}"
                        row[f"{name}_discarded"] = stats["discarded"]
                    writer.writerow(row)
                    summary_file.flush()

                filename = os.path.join(outdir, f"output_{label}_{config_label}.csv")
                with open(filename, "w") as handle:
                    for index in range(target_num):
                        handle.write(str(index))
                        for column in columns:
                            handle.write(", %5f" % (column[index] / 60.0))
                        handle.write("\n")

                for maker, bucket in (
                    (make_plot_products_script, plots_products),
                    (make_plot_box_script, plots_box),
                    (make_plot_frequency_script, plots_freq),
                ):
                    bucket.append(
                        maker(label, title, config_label, config_title, repairmen_counts, target_num)
                    )

    with open(os.path.join(outdir, "plot.gnuplot"), "w") as handle:
        handle.write("\n\n".join(plots_products + plots_box + plots_freq))
        handle.write("\n")

    print(f"\nResults saved to {outdir}/")
    print(f"To generate plots, run: cd {outdir} && gnuplot plot.gnuplot")


if __name__ == "__main__":
    main()
