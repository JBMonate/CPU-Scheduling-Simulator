# CPU Scheduling Simulator – Group 12

## Project Overview

This project is a CPU Scheduling Simulator developed for CMPG324 (Operating Systems).

The simulator compares three CPU scheduling algorithms using an audio and video processing workload. It evaluates how each algorithm handles multiple processes and measures their performance using different scheduling metrics.

The purpose of the project is to understand how CPU scheduling algorithms affect system performance and resource utilisation.

## Scheduling Algorithms

The simulator implements three CPU scheduling algorithms:

- **First Come First Served (FCFS):** Processes are executed according to their arrival time. Priority is used as a tie-breaker.
- **Shortest Remaining Time First (SRTF):** The process with the shortest remaining execution time is selected.
- **Round Robin (RR):** Processes take turns using individual time quanta.

## Workload Generation

The simulator generates two types of processes:

- **Audio processes:** Short execution times, higher priority and smaller time quanta.
- **Video processes:** Longer execution times, lower priority and larger time quanta.

The same generated workloads are used to compare the scheduling algorithms fairly.

## Performance Metrics

The simulator evaluates the algorithms using the following metrics:

- Average Turnaround Time
- Average Waiting Time
- Average Response Time
- Audio Response Time
- Video Response Time
- CPU Utilisation
- Throughput Per Cycle
- Context Switches

## Technologies Used

- Python
- Pandas
- Matplotlib
- CSV
- JSON

## Project Structure

```text
Simulator/
│
├── CMPG324_CPU_SS_GROUP12.py
│
└── results/
    ├── charts/
    │   ├── gantt_chart.png
    │   ├── CPU_Utilization.png
    │   ├── Average_Response_Time.png
    │   ├── Average_Waiting_Time.png
    │   ├── Average_Turnaround_Time.png
    │   ├── Audio_Response_Time.png
    │   ├── Video_Response_Time.png
    │   ├── Context_Switches.png
    │   └── Throughput_Per_Cycle.png
    │
    └── spreadsheets/
        ├── all_runs.csv
        ├── summary.csv
        ├── winners.csv
        ├── run_win_share.csv
        ├── sample_workload.csv
        └── sample_workload.json
```

## How to Run the Project

### 1. Install Python

Make sure Python is installed on your computer.

### 2. Install the required libraries

Open Command Prompt or the terminal and run:

```bash
pip install pandas matplotlib
```

### 3. Run the simulator

Navigate to the project folder and execute:

```bash
python CMPG324_CPU_SS_GROUP12.py
```

### 4. Run with custom settings

The simulator also supports custom configurations:

```bash
python CMPG324_CPU_SS_GROUP12.py --interactive
```

You can configure:

- Number of processes
- Number of simulation runs
- Context switching cost
- Random seed

By default, the simulator tests workloads of 10, 20, 30, 40 and 50 processes, with 30 runs per workload size.

## Results and Analysis

After execution, the simulator generates:

- Gantt charts showing process execution and context switches.
- Performance comparison charts for all three algorithms.
- CSV files containing simulation results and performance summaries.
- A comparison of which algorithm performs best for each metric.

## Project Purpose

This project provided practical experience in operating system concepts, CPU scheduling, process management, performance measurement and data visualisation.

**Module:** CMPG324 – Operating Systems  
**Project:** CPU Scheduling Simulator  
**Group:** Group 12
