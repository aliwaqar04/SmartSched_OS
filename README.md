<h1 align="center">SmartSched</h1>
<p align="center"><b>CPU Scheduling &amp; Performance Analysis Simulator in C</b><br>
FCFS · SJF · SRTF · Round Robin · Priority (+ aging) · MLFQ — interactive Gantt charts, metrics and algorithm comparison</p>

<p align="center">
<img alt="C11" src="https://img.shields.io/badge/C-C11-blue">
<img alt="Build" src="https://img.shields.io/badge/build-gcc%20%2B%20make-green">
<img alt="Platform" src="https://img.shields.io/badge/platform-Ubuntu%2022.04%2B-orange">
<img alt="Tests" src="https://img.shields.io/badge/tests-432%20checks%20%2B%2016%20golden-brightgreen">
</p>

<p align="center"><img src="docs/images/simulate.png" width="820" alt="SmartSched visualizer showing a CPU Gantt chart and performance metrics"></p>

---

## About

A CPU can run only one process at a time, so the operating system must decide **which ready process runs next**. SmartSched simulates that decision. Give it a workload (arrival time, burst time and priority for each process), run classic scheduling algorithms, inspect the **Gantt chart**, and compare standard **performance metrics** on exactly the same input.

- **Scheduling engine in C** (`src/`, `include/`), built with `gcc` and `make`.
- **Shared CPU model** — algorithms follow consistent rules for idle time, ties, context switches and optional overhead.
- **Interactive Python visualizer** — edit and validate workloads, run simulations, compare algorithms, and explore starvation and aging.

| | |
|---|---|
| Course | Operating Systems Lab — BSCS 5C, Bahria University Islamabad |
| Instructor | Sabira Feroz |
| Members | **Ali Waqar Zafar** (01-134232-268) · Ali Sher (01-134242-018) |

## Features

| Area | Features |
|---|---|
| **Algorithms** | FCFS · SJF · SRTF · Round Robin (configurable quantum) · Priority (preemptive / non-preemptive, optional aging) · MLFQ (configurable quanta and boost) |
| **Metrics** | Completion, turnaround, waiting and response time per process; averages; CPU utilisation; throughput; busy / idle time; context switches |
| **Context switches** | Counted consistently; optional switch overhead appears as `CS` blocks |
| **Input** | CSV workload with validation for duplicate PIDs, negative/zero values and malformed rows |
| **CLI output** | ASCII Gantt chart, tables and JSON (`-j`) |
| **Workload editor** | Edit processes, add or remove rows, load presets, generate random workloads, import CSV and export CSV |
| **Simulation** | Interactive Gantt chart, separate process rows, process-level results and performance explanations |
| **Algorithm Battle** | Winner snapshot, metric charts, numerical comparison, algorithm insights and Gantt timelines |
| **Starvation & Aging** | Compare priority scheduling with and without aging; adjust the aging interval and inspect waiting-time changes |
| **Learn** | Searchable scheduling concepts and a concise viva quick reference |

## Quick start (Ubuntu)

```bash
sudo apt update && sudo apt install build-essential git
git clone https://github.com/aliwaqar04/SmartSched_OS.git
cd SmartSched_OS
make
make test
./bin/smartsched -a all samples/textbook.csv
```

## Command-line usage

```bash
./bin/smartsched [options] <workload.csv | ->
```

| Option | Meaning |
|---|---|
| `-a ALGO` | `fcfs`, `sjf`, `srtf`, `rr`, `priority`, `mlfq` or `all` (default `all`) |
| `-q N` | Round Robin time quantum (default 2) |
| `-p` | Use preemptive priority scheduling |
| `-g K` | Aging: priority improves by 1 every K waiting units (`0` = off) |
| `-o N` | Context-switch overhead in time units |
| `-m LIST` | MLFQ quanta, e.g. `4,8` (last queue is FCFS) |
| `-b N` | MLFQ priority boost period (`0` = off) |
| `-x` | With `-a all`, also run MLFQ |
| `-j` | JSON output |

**Examples**

```bash
./bin/smartsched -a srtf samples/textbook.csv
./bin/smartsched -a rr -q 4 -o 1 samples/textbook.csv
./bin/smartsched -a priority -g 1 samples/starvation.csv
./bin/smartsched -a all -x samples/convoy.csv
```

**Input format** — CSV with a header. A lower priority number means higher priority:

```csv
PID,Arrival,Burst,Priority
P1,0,8,3
P2,1,4,1
```

<p align="center"><img src="docs/images/cli_srtf.png" width="720" alt="Command-line output for SRTF"></p>

## Interactive visualizer (optional)

The visualizer uses Streamlit and Plotly while keeping the scheduling engine in C.

```bash
sudo apt install python3-venv python3-pip
python3 -m venv .venv
source .venv/bin/activate
pip install -r visualizer/requirements.txt
make gui
```

Then open `http://localhost:8501`.

<p align="center"><img src="docs/images/battle.png" width="820" alt="Algorithm Battle page"></p>

### Visualizer pages

1. **Overview** — quick project summary and navigation.
2. **Workload** — edit process data, add processes, use presets, generate random workloads, and import/export CSV.
3. **Simulate** — run a selected algorithm, inspect the CPU timeline, and review process metrics and observations.
4. **Algorithm Battle** — compare algorithms with metric winners, charts, a numerical table and individual timelines.
5. **Starvation & Aging** — compare priority scheduling with and without aging and explore how the aging interval changes waiting time.
6. **Learn** — browse searchable concept explanations and SmartSched's implementation rules for viva preparation.

## Results

The following values are from the textbook workload:

<p align="center"><img src="docs/images/gantt_all.png" width="820" alt="Gantt charts of the scheduling algorithms"></p>

| Algorithm | Avg waiting | Avg turnaround | Avg response | Context switches |
|---|---:|---:|---:|---:|
| FCFS | 11.4 | 17.0 | 11.4 | 4 |
| SJF | 8.2 | 13.8 | 8.2 | 4 |
| **SRTF** | **6.6** | **12.2** | 4.4 | 5 |
| Round Robin (q=2) | 13.0 | 18.6 | **2.8** | 13 |
| Priority (non-preemptive) | 10.6 | 16.2 | 10.6 | 4 |
| MLFQ (4/8/FCFS) | 13.0 | 18.6 | 6.0 | 7 |

- **SRTF** gives the lowest average waiting time in the listed textbook results.
- **Round Robin** gives the best response time in this comparison, at the cost of more context switches.
- **Aging** can reduce long waits for low-priority processes; its impact depends on the workload and aging interval.

More detail is available in the [technical report](docs/OS_Project_GroupXX_Report.pdf).

## Testing

```bash
make test
make pytest
```

- **432 unit-test checks** (`tests/unit_tests.c`), including hand-calculated Gantt charts and metrics, edge cases and invariant checks.
- **16 golden tests** (`tests/cases.txt` and `tests/expected/`).
- **74 Python harness tests** (`tests/python/`).

## Project structure

```text
SmartSched_OS/
├── README.md
├── Makefile
├── src/          C source: CPU model, scheduling algorithms, metrics and output
├── include/      C header files
├── tests/        unit tests, golden tests and Python harness
├── docs/         report, slides, proposal, diagrams and demo plan
├── samples/      sample workloads and expected outputs
└── visualizer/   Streamlit + Plotly interface and Python adapter
```

## Project documents

| Deliverable | File |
|---|---|
| Proposal | [Project proposal](docs/OS_Project_GroupXX_Proposal.pdf) |
| Technical report | [Technical report](docs/OS_Project_GroupXX_Report.pdf) |
| Slides | [Presentation slides](docs/OS_Project_GroupXX_Slides.pdf) |
| Contribution form | [Contribution form](docs/OS_Project_GroupXX_Contribution.pdf) |
| Design notes | [System design](docs/DESIGN.md) |
| Demo guide | [Demo plan](docs/DEMO_PLAN.md) |

## Team

| Member | Roll no. | Role |
|---|---|---|
| **Ali Waqar Zafar** | 01-134232-268 | Project lead — design, C engine, Makefile, tests, visualizer and report |
| Ali Sher | 01-134242-018 | Test-case verification, sample workloads, slides and demo |

## Limitations

Single CPU, integer time units, no I/O bursts and burst times known in advance.
