# CMPG 324 CPU SCHEDULING SIMULATOR - Group 12
# This simulator simulates and compares performance of 3 CPU scheduling algorithms 
# for an audio-and-video system with mutliple processes

import argparse
import copy
import csv
import json
import math
import os
import random
from collections import deque
from dataclasses import dataclass, asdict, field

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch


#######################################################
# PROCESS CREATION
#######################################################
@dataclass
class Process:
    pid: str
    arrival_time: int
    burst_time: int
    priority: int
    time_quantum: int
    profile: str           # "Audio" or "Video"
    remaining_time: int = field(init=False)
    start_time: int = field(init=False, default=None)
    completion_time: int = field(init=False, default=None)
    waiting_time: int = field(init=False, default=0)
    response_time: int = field(init=False, default=0)
    turnaround_time: int = field(init=False, default=0)

    def __post_init__(self):
        self.remaining_time = self.burst_time

def generateProcesses(
    num_processes: int,
    max_arrival_gap: int = 5,
    seed: int = None,
) -> list:
    # Audio Processes: short burst, high priority (1-2), small quantum.
    # Video Processes: long burst, low priority (4-5), bigger quantum.

    if seed is not None:
        random.seed(seed)

    processes = []
    current_arrival = 0

    for i in range(1, num_processes + 1):
        if i > 1:
            current_arrival += random.randint(1, max_arrival_gap)

        profile_type = random.choice(["Audio", "Video"])

        if profile_type == "Audio":
            burst_time = random.randint(1, 3)
            priority = random.choice([1, 2])
            time_quantum = random.randint(2, 3)
        else:
            burst_time = random.randint(15, 30)
            priority = random.choice([4, 5])
            time_quantum = random.randint(5, 8)

        processes.append(Process(
            pid=f"P{i}",
            arrival_time=current_arrival,
            burst_time=burst_time,
            priority=priority,
            time_quantum=time_quantum,
            profile=profile_type,
        ))
    return processes

def processesSavedCsv(processes: list, filepath: str) -> None:
    with open(filepath, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(asdict(processes[0]).keys()))
        writer.writeheader()
        for p in processes:
            writer.writerow(asdict(p))

def processesSavedJson(processes: list, filepath: str) -> None:
    with open(filepath, "w") as f:
        json.dump([asdict(p) for p in processes], f, indent=2)


#######################################################
# SHEDULING ALGORITHMS
#######################################################
@dataclass
class SimResult:
    gantt: list       # list of (pid, start, end). "CS" indicates a context switch
    jobs: list        # finished processes (With their timings)
    total_cycles: int # total simalution time
    idle_cycles: int  # nothing to run
    cs_cycles: int    # lost cycles due to context switching
    switches: int     # number of context switches

# Adding one executed cycle to the Gantt chart.
# If same process continues, it is merged with the previous block.
def recordGantt(gantt, pid, start, end):
    if gantt and gantt[-1][0] == pid and gantt[-1][2] == start:
        gantt[-1] = (pid, gantt[-1][1], end)
    else:
        gantt.append((pid, start, end))

def finish(p, current_time):
    p.completion_time = current_time
    p.turnaround_time = p.completion_time - p.arrival_time
    p.waiting_time = p.turnaround_time - p.burst_time


# Non-Preemptive FCFS (Priority is the tie-breaker)
def fcfsAlgo(processes, cs_cost=1):
    n = len(processes)
    jobs = copy.deepcopy(processes)
    t, completed, idle, cs, switches = 0, 0, 0, 0, 0
    gantt, current, last_pid = [], None, None

    while completed < n:
        if current is None:
            available = [p for p in jobs if p.arrival_time <= t and p.remaining_time > 0]
            if not available:
                idle += 1
                t += 1
                continue
            # Standard FCFS: arrival_time first, priority is only a tie-breaker
            current = min(available, key=lambda p: (p.arrival_time, p.priority))
            if last_pid is not None and current.pid != last_pid and cs_cost > 0:
                recordGantt(gantt, "CS", t, t + cs_cost)
                t += cs_cost
                cs += cs_cost
                switches += 1
            if current.start_time is None:
                current.start_time = t
                current.response_time = t - current.arrival_time

        current.remaining_time -= 1
        t += 1
        last_pid = current.pid
        recordGantt(gantt, current.pid, t - 1, t)

        if current.remaining_time == 0:
            finish(current, t)
            completed += 1
            current = None

    return SimResult(gantt, jobs, t, idle, cs, switches)


# Preemptive SRTF (Priority is the tie-breaker)
def srtfAlgo(processes, cs_cost=1):
    n = len(processes)
    jobs = copy.deepcopy(processes)
    t, completed, idle, cs, switches = 0, 0, 0, 0, 0
    gantt, last_pid = [], None

    while completed < n:
        available = [p for p in jobs if p.arrival_time <= t and p.remaining_time > 0]
        if not available:
            idle += 1
            t += 1
            continue
            
        # Standard SRTF: remaining_time first, priority is only a tie-breaker
        current = min(available, key=lambda p: (p.remaining_time, p.priority))
            
        if last_pid is not None and current.pid != last_pid and cs_cost > 0:
            recordGantt(gantt, "CS", t, t + cs_cost)
            t += cs_cost
            cs += cs_cost
            switches += 1
                
        if current.start_time is None:
            current.start_time = t
            current.response_time = t - current.arrival_time

        current.remaining_time -= 1
        t += 1
        last_pid = current.pid
        recordGantt(gantt, current.pid, t - 1, t)

        if current.remaining_time == 0:
            finish(current, t)
            completed += 1
            
    return SimResult(gantt, jobs, t, idle, cs, switches)


# Preemptive Round-Robin (Random time quantum for each process)
def rrAlgo(processes, cs_cost=1, default_quantum=4):
    n = len(processes)
    jobs = sorted(copy.deepcopy(processes), key=lambda p: (p.arrival_time, p.priority))
    t, completed, idle, cs, switches = 0, 0, 0, 0, 0
    gantt, ready_queue = [], deque()
    job_index, current, quantume_left, last_pid = 0, None, 0, None

    def loadArrivals():
        nonlocal job_index
        arrivals = []
        while job_index < n and jobs[job_index].arrival_time <= t:
            arrivals.append(jobs[job_index])
            job_index += 1
        arrivals.sort(key=lambda p: p.priority)   # simultaneous arrivals follow the priority order
        ready_queue.extend(arrivals)

    while completed < n:
        loadArrivals()
        
        if current is None:
            if not ready_queue:
                idle += 1
                t += 1
                continue
            current = ready_queue.popleft()
            quantum_left = current.time_quantum if current.time_quantum > 0 else default_quantum
            if last_pid is not None and current.pid != last_pid and cs_cost > 0:
                recordGantt(gantt, "CS", t, t + cs_cost)
                t += cs_cost
                cs += cs_cost
                switches += 1
            if current.start_time is None:
                current.start_time = t
                current.response_time = t - current.arrival_time

        current.remaining_time -= 1 
        quantum_left -= 1
        t += 1
        last_pid = current.pid
        recordGantt(gantt, current.pid, t - 1, t)

        if current.remaining_time == 0:
            finish(current, t)
            completed += 1
            current = None
        elif quantum_left == 0:
            loadArrivals()      # New arrivals queue before the process (preempted)
            ready_queue.append(current)
            current = None

    return SimResult(gantt, jobs, t, idle, cs, switches)

ALGORITHMS = {"FCFS": fcfsAlgo, "SRTF": srtfAlgo, "Round Robin": rrAlgo}


#######################################################
# PERFORMANCE METRICS
#######################################################
# "min" = smaller is better, "max" = bigger is better
METRICS = {
    "Average Turnaround Time": "min",
    "Average Waiting Time": "min",
    "Average Response Time": "min",
    "Audio Response Time": "min",
    "Video Response Time": "min",
    "CPU Utilization": "max",
    "Throughput Per Cycle" : "max",
    "Context Switches": "min"
}

def schedulingMetrics(res: SimResult) -> dict:
    jobs = res.jobs
    n = len(jobs)
    avg_turn = sum(p.completion_time - p.arrival_time for p in jobs) / n
    avg_wait = sum((p.completion_time - p.arrival_time) - p.burst_time for p in jobs) / n
    avg_resp = sum(p.start_time - p.arrival_time for p in jobs) / n

   # Response time per process type (nan = workload has no process for the type) 
    audio = [p.start_time - p.arrival_time for p in jobs if p.profile == "Audio"]
    video = [p.start_time - p.arrival_time for p in jobs if p.profile == "Video"]

    # Useful work =  cycles spent running processes (they are not idle or switching)
    useful = res.total_cycles - res.idle_cycles - res.cs_cycles
    cpu_util = useful / res.total_cycles * 100
    throughput = n / res.total_cycles

    return {
        "Average Turnaround Time": avg_turn,
        "Average Waiting Time": avg_wait,
        "Average Response Time": avg_resp,
        "Audio Response Time": sum(audio) / len(audio) if audio else math.nan,
        "Video Response Time": sum(video) / len(video) if video else math.nan,
        "CPU Utilization": cpu_util,
        "Throughput Per Cycle" : throughput,
        "Context Switches": res.switches
    }


#######################################################
# EXPERIMENT AND DATA ANALYSIS
#######################################################
def experimentRun(sizes, runs, base_seed, cs_cost):
    # Every workload is run with every algorithm (returns a table for all runs).
    rows, gantt_sample = [], {}
    for size in sizes:
        for r in range(runs):
            seed = base_seed + r
            workload = generateProcesses(size, seed=seed)
            for name, algo in ALGORITHMS.items():
                res = algo(copy.deepcopy(workload), cs_cost)
                rows.append({"Workload Size": size, "Seed": seed, "Algorithm": name,
                            **schedulingMetrics(res)})
                if r == 0:
                    gantt_sample.setdefault(size, {})[name] = res.gantt
    return pd.DataFrame(rows), gantt_sample

def analyse(df, runs):
    # Mean, s.d. and 95% CI per size and algorithm.
    metric_names = list(METRICS)
    grouped = df.groupby(["Workload Size", "Algorithm"])[metric_names]
    mean, std = grouped.mean(), grouped.std()
    ci95 = 1.96 * std / math.sqrt(runs)
    summary = mean.add_suffix(" (mean)").join(std.add_suffix(" (std)")).join(ci95.add_suffix(" (ci95)"))
    return summary.reset_index(), mean.reset_index(), ci95.reset_index()

def algoWinners(df, mean_table):
    # Winner per metric (by mean) and how often each algorithm won in a single run.
    win_rows = []
    for metric, direction in METRICS.items():
        for size, part in mean_table.groupby("Workload Size"):
            best = part.loc[part[metric].idxmin() if direction == "min" else part[metric].idxmax()]
            win_rows.append({"Metric": metric, "Workload Size": size, "Best Algorithm": best["Algorithm"],
                             "Best Mean Value": round(best[metric], 4)})
    winners = pd.DataFrame(win_rows)

    share_rows = []
    for metric, direction in METRICS.items():
        valid = df.dropna(subset=[metric])    # runs where this metric exists
        pick = valid.groupby(["Workload Size", "Seed"])[metric].idxmin() if direction == "min" \
            else valid.groupby(["Workload Size", "Seed"])[metric].idxmax()
        counts = valid.loc[pick]["Algorithm"].value_counts(normalize=True) * 100
        for algo in ALGORITHMS:
            share_rows.append({"Metric": metric, "Algorithm": algo, "Runs Won (%)": round(counts.get(algo, 0), 1)})
    return winners, pd.DataFrame(share_rows)


#######################################################
# VISUALISATION
#######################################################
# On the Gantt chart, we use one row per algorithm (all running the same workload)
def ganttPlot(gantt_by_algo, size, filepath, show=False):
    fig, axes = plt.subplots(len(gantt_by_algo), 1, figsize=(14, 2.4 * len(gantt_by_algo)), sharex=True)
    colours = plt.cm.tab20.colors

    def colour(pid):
        return "lightgrey" if pid == "CS" else colours[int(pid[1:]) % 20]

    for ax, (algoName, gantt) in zip (axes, gantt_by_algo.items()):
        for pid, start, end in gantt:
            ax.broken_barh([(start, end - start)], (0, 1), facecolors=colour(pid),
                           edgecolor="black", linewidth=0.5, hatch="//" if pid == "CS" else None)
            if pid!= "CS" and end - start >= 3:
                ax.text((start + end) / 2, 0.5, pid, ha="center", va="center", fontsize=7)
        ax.set_title(algoName, loc="left", fontsize=10)
        ax.set_yticks([])
        ax.set_ylim(0, 1)

    last_cycle = max(end for gantt in gantt_by_algo.values() for pid, start, end in gantt)
    axes[-1].set_xlim(0, last_cycle)
    pids = sorted({pid for g in gantt_by_algo.values() for pd, s, e in g if pid != "CS"}, key=lambda p: int(p[1:]))
    legend_items = [Patch(facecolor=colour(p), edgecolor="black", label=p) for p in pids]
    legend_items.append(Patch(facecolor="lightgrey", edgecolor="black", hatch="//", label="Context switch"))
    fig.legend(handles=legend_items, loc="lower center", ncol=len(legend_items), fontsize=8)

    axes[-1].set_xlabel("Time (cycles)")
    fig.suptitle(f"Gantt chart - {size} processes (seed 42)")
    plt.tight_layout(rect=[0, 0.06, 1, 0.96])
    plt.savefig(filepath, dpi=150)
    plt.show() if show else plt.close()

# Each metric has one line chart with x-axis=number of processes and error bars showing 95% CI
def MetricChartsPlot(mean_table, ci_table, sizes, folder, show=False):
    markers, linestyles = ["o", "s", "^"], ["-", "--", ":"]
    units = {"Average Turnaround Time": "cycles", "Average Waiting Time": "cycles",
             "Average Response Time": "cycles", "Audio Response Time": "cycles",
             "Video Response Time": "cycles", "CPU Utilization": "%",
             "Throughput Per Cycle": "processes per cycle", "Context Switches": "count"}

    for metric in METRICS:
        plt.figure(figsize=(8, 5))
        for i, algo in enumerate(ALGORITHMS):
            m = mean_table[mean_table["Algorithm"] == algo].sort_values("Workload Size")
            c = ci_table[ci_table["Algorithm"] == algo].sort_values("Workload Size")
            plt.errorbar(m["Workload Size"], m[metric], yerr=c[metric], marker=markers[i],
                         linestyle=linestyles[i], capsize=3, label=algo)
        plt.title(f"{metric} vs Number of Processes")
        plt.xlabel("Number of processes")
        plt.ylabel(f"{metric} ({units[metric]})")
        plt.xticks(sizes)
        plt.grid(True, alpha=0.3)
        plt.legend()
        plt.tight_layout()
        plt.savefig(os.path.join(folder, metric.replace(" ", "_") + ".png"), dpi=150)
        plt.show() if show else plt.close()


#######################################################
# PROGRAM RUNNER
#######################################################
def ask(prompt, default, cast=int):
    text = input(f"{prompt} [{default}]: ").strip()
    return cast(text) if text else default

def main():
    parser = argparse.ArgumentParser(description="CPU scheduling simulator (FCFS, SRTF, Round Robin)")
    parser.add_argument("--interactive", action="store_true", help="ask for the settings")
    parser.add_argument("--runs", type=int, default=30, help="repeats per workload size")
    parser.add_argument("--cs", type=int, default=1,  help="context switch cost in cycles")
    parser.add_argument("--seed", type=int, default=42, help="first random seed")
    parser.add_argument("--sizes", type=int, nargs="+", default=[10, 20, 30, 40, 50])
    parser.add_argument("--out", default="results", help="output folder")
    parser.add_argument("--show", action="store_true", help="show chart windows")
    args, _ = parser.parse_known_args()     # parse_known_arg keeps this working inside Colab/Jupyter

    if args.interactive:
        print("CPU SHEDULING SIMULATOR (press Enter to keep the default)")
        start = ask("Smallest workload size", args.sizes[0])
        stop = ask("Largest workload size", args.sizes[-1])
        step = ask("Step size", 10)
        args.sizes = list(range(start, stop + 1, step))
        args.runs = ask("Number of repeats per size", args.runs)
        args.cs = ask("Context switch cost (cycles)", args.cs)
        args.seed = ask("First random see", args.seed)

    if not args.show:
        plt.switch_backend("Agg")
    os.makedirs(args.out, exist_ok=True)
    charts = os.path.join(args.out, "charts")
    os.makedirs(charts, exist_ok=True)

    print(f"Sizes {args.sizes} | {args.runs} runs each | context switch cost {args.cs} cycles(s)")

    # One example workload to show the input data
    example = generateProcesses(args.sizes[0], seed=args.seed)
    processesSavedCsv(example, os.path.join(args.out, "sample_workload.csv"))
    processesSavedJson(example, os.path.join(args.out, "sample_workload.json"))

    df, gantt_sample = experimentRun(args.sizes, args.runs, args.seed, args.cs)
    summary, mean_table, ci_table = analyse(df, args.runs)
    winners, shares = algoWinners(df, mean_table)

    df.to_csv(os.path.join(args.out, "all_runs.csv"), index=False)
    summary.to_csv(os.path.join(args.out, "summary.csv"), index=False)
    winners.to_csv(os.path.join(args.out, "winners.csv"), index=False)
    shares.to_csv(os.path.join(args.out, "run_win_share.csv"), index=False)

    pd.set_option("display.width", 200)
    cols = ["Algorithm"] + list(METRICS)
    for size, part in mean_table.groupby("Workload Size"):
        print("\n" + "=" * 110)
        print(f"AVERAGE RESULTS FOR {size} PROCESSES ({args.runs} runs)")
        print("=" * 110)
        table = part[cols].round(2)
        table["Throughput Per Cycle"] = part["Throughput Per Cycle"].round(4)
        print(table.to_string(index=False))

    print("\nBEST ALGORITHM PER METRIC AND WORKLOAD SIZE (by mean)")
    print(winners.pivot(index="Metric", columns="Workload Size", values="Best Algorithm").to_string())
    print("\nSHARE OF INDIVIDUAL RUNS WON (%)")
    print(shares.pivot(index="Metric", columns="Algorithm", values="Runs Won (%)").to_string())

    ganttPlot(gantt_sample[args.sizes[0]], args.sizes[0], os.path.join(charts, "gantt_chart.png"), args.show)
    MetricChartsPlot(mean_table, ci_table, args.sizes, charts, args.show)
    print(f"\nFiles saved in the '{args.out}' folder (CSV tables and charts).")

if __name__ == "__main__":
    main()