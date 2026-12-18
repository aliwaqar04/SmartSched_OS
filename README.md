<h1 align="center">SmartSched</h1>
<p align="center"><b>CPU Scheduling &amp; Performance Analysis Simulator in C</b><br>
FCFS · SJF · SRTF · Round Robin · Priority (+ aging) · MLFQ — Gantt charts, metrics and side-by-side comparison</p>

<p align="center">
<img alt="C11" src="https://img.shields.io/badge/C-C11-blue">
<img alt="Build" src="https://img.shields.io/badge/build-gcc%20%2B%20make-green">
<img alt="Platform" src="https://img.shields.io/badge/platform-Ubuntu%2022.04%2B-orange">
<img alt="Tests" src="https://img.shields.io/badge/tests-432%20checks%20%2B%2016%20golden-brightgreen">
</p>

<p align="center"><img src="docs/images/simulate.png" width="820" alt="SmartSched visualizer showing an SRTF Gantt chart and metrics"></p>

---

## About

A CPU can run only one process at a time, so the operating system must decide **which ready process runs next**.
SmartSched simulates that decision. Give it a workload (arrival time, burst time, priority for each process) and it
runs the classic scheduling algorithms on it, draws the **Gantt chart** and computes every standard
**performance metric**, so the algorithms can be compared on exactly the same input.

- **Scheduling engine in C** (`src/`, `include/`), built with `gcc` and `make`
- **One shared CPU model** — every algorithm follows the same rules for idle time, ties and context switches
- **Optional Python visualizer** — interactive charts that display the C engine's output

| | |
|---|---|
| Course | Operating Systems Lab — BSCS 5C, Bahria University Islamabad |
| Instructor | Sabira Feroz |
| Members | **Ali Waqar Zafar** (01-134232-268) · Ali Sher (01-134242-018) |

## Features

| | |
|---|---|
| **Algorithms** | FCFS · SJF · SRTF · Round Robin (any quantum) · Priority (preemptive / non-preemptive, optional aging) · MLFQ (configurable quanta + boost) |
| **Metrics** | Completion, turnaround, waiting and response time per process; averages; CPU utilization; throughput; busy / idle time; context switches |
| **Context switches** | Counted consistently for every algorithm, with optional switch overhead shown as `CS` blocks |
| **Input** | CSV workload with full validation (duplicate PIDs, negative / zero values, bad rows reported by row number) |
| **Output** | ASCII Gantt chart and tables, or JSON (`-j`) |
| **Visualizer** | Workload editor, presets, random generator, CSV import/export, interactive Gantt chart, *Algorithm Battle*, starvation & aging demo |

## Quick start (Ubuntu)

```bash
sudo apt update && sudo apt install build-essential git
git clone https://github.com/aliwaqar04/SmartSched_OS.git
cd SmartSched_OS
make            # build bin/smartsched
make test       # run all tests
./bin/smartsched -a all samples/textbook.csv
```

## Usage

```bash
./bin/smartsched [options] <workload.csv | ->
```

| Option | Meaning |
|---|---|
| `-a ALGO` | `fcfs`, `sjf`, `srtf`, `rr`, `priority`, `mlfq` or `all` (default `all`) |
| `-q N` | Round Robin time quantum (default 2) |
| `-p` | preemptive priority |
| `-g K` | aging: priority improves by 1 every K waiting units (0 = off) |
| `-o N` | context-switch overhead in time units |
| `-m LIST` | MLFQ quanta, e.g. `4,8` (last queue is FCFS) |
| `-b N` | MLFQ priority boost period (0 = off) |
| `-x` | with `-a all`, also run MLFQ |
| `-j` | JSON output |

**Examples**

```bash
./bin/smartsched -a srtf samples/textbook.csv              # one algorithm
./bin/smartsched -a rr -q 4 -o 1 samples/textbook.csv      # Round Robin, q=4, overhead 1
./bin/smartsched -a priority -g 1 samples/starvation.csv   # priority with aging
./bin/smartsched -a all -x samples/convoy.csv              # compare everything
```

**Input format** — CSV with a header; a **lower priority number means higher priority**:

```csv
PID,Arrival,Burst,Priority
P1,0,8,3
P2,1,4,1
```

<p align="center"><img src="docs/images/cli_srtf.png" width="720" alt="Command-line output for SRTF"></p>

## Visualizer (optional)

```bash
sudo apt install python3-venv python3-pip
python3 -m venv .venv && source .venv/bin/activate
pip install -r visualizer/requirements.txt
make gui        # open http://localhost:8501
```

<p align="center"><img src="docs/images/battle.png" width="820" alt="Algorithm Battle page"></p>

## Results

All six algorithms on the textbook workload:

<p align="center"><img src="docs/images/gantt_all.png" width="820" alt="Gantt charts of all algorithms"></p>

| Algorithm | Avg waiting | Avg turnaround | Avg response | Context switches |
|---|---:|---:|---:|---:|
| FCFS | 11.4 | 17.0 | 11.4 | 4 |
| SJF | 8.2 | 13.8 | 8.2 | 4 |
| **SRTF** | **6.6** | **12.2** | 4.4 | 5 |
| Round Robin (q=2) | 13.0 | 18.6 | **2.8** | 13 |
| Priority (non-preemptive) | 10.6 | 16.2 | 10.6 | 4 |
| MLFQ (4/8/FCFS) | 13.0 | 18.6 | 6.0 | 7 |

- **SRTF** gives the lowest waiting time on every workload tested (3.2 vs 17.0 for FCFS on the convoy workload).
- **Round Robin** gives the best response time, at the cost of more context switches.
- **Aging** cuts the starved process's wait from 18 to 9 units.

More in the [technical report](docs/OS_Project_GroupXX_Report.pdf).

## Testing

```bash
make test       # C unit tests + golden output tests
make pytest     # Python harness (needs the venv)
```

- **432 unit-test checks** (`tests/unit_tests.c`) with hand-calculated expected Gantt charts and metrics, edge cases
  (idle CPU, ties, simultaneous arrivals, preemption, quantum expiry, starvation/aging, overhead, invalid CSV)
  and invariant checks on 60 random workloads
- **16 golden tests** (`tests/cases.txt` → `tests/expected/`)
- **74 harness tests** (`tests/python/`)

## Project structure

```
SmartSched_OS/
├── README.md
├── Makefile
├── src/          C source — main, cpu model, one file per algorithm, metrics, workload, output
├── include/      header files
├── tests/        unit tests, golden tests (inputs + expected outputs), Python harness
├── docs/         report, slides, proposal, contribution form, diagrams, demo plan, viva Q&A
├── samples/      sample workloads and their outputs
└── visualizer/   optional Streamlit + Plotly dashboard
```

## Documents

| Deliverable | File |
|---|---|
| Proposal | [docs/OS_Project_GroupXX_Proposal.pdf](docs/OS_Project_GroupXX_Proposal.pdf) |
| Technical report | [docs/OS_Project_GroupXX_Report.pdf](docs/OS_Project_GroupXX_Report.pdf) |
| Slides | [docs/OS_Project_GroupXX_Slides.pdf](docs/OS_Project_GroupXX_Slides.pdf) |
| Contribution form | [docs/OS_Project_GroupXX_Contribution.pdf](docs/OS_Project_GroupXX_Contribution.pdf) |
| Design notes · demo plan · viva Q&A | [docs/](docs/) |

## Team

| Member | Roll no. | Role |
|---|---|---|
| **Ali Waqar Zafar** | 01-134232-268 | Project lead — design, C engine, Makefile, tests, visualizer, report |
| Ali Sher | 01-134242-018 | Test-case verification, sample workloads, slides, demo |

## Limitations

Single CPU, integer time units, no I/O bursts, burst times known in advance.
