#!/usr/bin/env python3
"""
Dual-oven extension: run the breakdown-rate and repair-crew study with two
dedicated ovens and FIFO repair.

Same parameters and output format as ../runner.py, so the results can be
compared with the shared-oven study in ../assignment_output/.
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

repairmen_counts = [1, 2, 4]
# The assignment compares dual oven + FIFO with the shared-oven study.
policies = [
    (RepairPolicy.FIFO, "dualoven_fifo", "dual oven, FIFO"),
]

# One pair of CSVs per breakdown rate. Rate is in breakdowns per second.
break_rates = [
    (0.0, "0", "0"),
    (1.0 / 600.0, "1over600", "1/600"),
    (1.0 / 180.0, "1over180", "1/180"),
]

outdir = "assignment_output"
STATION_NAMES = ("ovenA", "ovenB", "processA", "processB", "combiner")
QUEUE_NAMES = ("1", "2", "3", "4", "5", "6", "7")


def run_once(break_rate, num_repairmen, repair_policy):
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
    print(
        f"  shipped {len(products)} in {simulation_time / 60:.1f} min, "
        f"mean flow {mean_flow / 60:.2f} min"
    )
    queue_averages = {}
    for name in QUEUE_NAMES:
        queue_averages[name] = model.queues[name].get_average_length(simulation_time)
        print(f"  Queue {name}: average length {queue_averages[name]:.2f}")
    station_stats = {}
    for name in STATION_NAMES:
        stats = model.stations[name].get_statistics(simulation_time)
        station_stats[name] = stats
        print(
            f"  {name}: completed {stats['num_completed']}, "
            f"breakdowns {stats['num_breakdowns']}, "
            f"utilization {stats['utilization'] * 100:.1f}%"
        )
    return flows, simulation_time, mean_flow, queue_averages, station_stats


def main():
    os.makedirs(outdir, exist_ok=True)
    plots_products = []
    plots_box = []
    plots_freq = []
    summary_path = os.path.join(outdir, "summary.csv")
    with open(summary_path, "w", newline="") as summary_file:
        header = [
            "break_rate",
            "policy",
            "repairmen",
            "sim_minutes",
            "mean_flow_minutes",
            "max_flow_minutes",
        ]
        header += [f"queue_{name}" for name in QUEUE_NAMES]
        for name in STATION_NAMES:
            header += [f"{name}_completed", f"{name}_breakdowns", f"{name}_utilization"]
        writer = csv.DictWriter(summary_file, fieldnames=header)
        writer.writeheader()

        for break_rate, label, title in break_rates:
            for policy, policy_label, policy_title in policies:
                columns = []
                for num_repairmen in repairmen_counts:
                    print(
                        f"Run simulation: break_rate={title}, "
                        f"policy={policy_label}, repairmen={num_repairmen}"
                    )
                    flows, simulation_time, mean_flow, queue_averages, station_stats = run_once(
                        break_rate, num_repairmen, policy
                    )
                    columns.append(flows)
                    row = {
                        "break_rate": title,
                        "policy": policy_label,
                        "repairmen": num_repairmen,
                        "sim_minutes": f"{simulation_time / 60:.6f}",
                        "mean_flow_minutes": f"{mean_flow / 60:.6f}",
                        "max_flow_minutes": f"{max(flows) / 60:.6f}",
                    }
                    for name in QUEUE_NAMES:
                        row[f"queue_{name}"] = f"{queue_averages[name]:.6f}"
                    for name in STATION_NAMES:
                        stats = station_stats[name]
                        row[f"{name}_completed"] = stats["num_completed"]
                        row[f"{name}_breakdowns"] = stats["num_breakdowns"]
                        row[f"{name}_utilization"] = f"{stats['utilization']:.6f}"
                    writer.writerow(row)
                    summary_file.flush()

                filename = os.path.join(outdir, f"output_{label}_{policy_label}.csv")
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
                        maker(label, title, policy_label, policy_title, repairmen_counts, target_num)
                    )

    with open(os.path.join(outdir, "plot.gnuplot"), "w") as handle:
        handle.write("\n\n".join(plots_products + plots_box + plots_freq))
        handle.write("\n")

    print(f"\nResults saved to {outdir}/")
    print(f"To generate plots, run: cd {outdir} && gnuplot plot.gnuplot")


if __name__ == "__main__":
    main()
