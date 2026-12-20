# SmartSched — System design

## 1. Architecture

SmartSched separates scheduling decisions from the shared CPU simulation model. The C program is the source of truth for scheduling behaviour and metrics; the optional Streamlit interface provides workload controls and visual analysis.

```text
 CSV workload
     |
     v
 workload.c  -- parse + validate --> Process[]
     |
     v
 main.c -- command-line options --> scheduler.c: run_algorithm()
                                      |
                +---------------------+----------------------+
                |          |          |          |            |
               fcfs.c     sjf.c      srtf.c   round_robin.c priority.c mlfq.c
                +---------------------+----------------------+
                                      |
                                      v
                           cpu.c -- shared CPU model
                                      |
                         +------------+------------+
                         |                         |
                      metrics.c                 output.c
                         |                    text / JSON
                         +------------+------------+
                                      |
                               JSON output (-j)
                                      |
                                      v
                    Python scheduler adapter + Streamlit UI
                    Workload editor / Gantt / comparisons /
                    starvation & aging / learning reference
```

### Main layers

| Layer | Responsibility |
|---|---|
| Input and validation | Read CSV rows, validate process data and report invalid rows. |
| Algorithm policies | Choose the next ready process and the amount of CPU time to allocate. |
| Shared CPU model | Advance time, record execution segments, idle periods, switches and overhead. |
| Metrics and output | Calculate per-process and aggregate metrics; format text or JSON. |
| Visualizer | Build/edit workloads, invoke the scheduling adapter, and present interactive charts and explanations. |

## 2. Data structures (`include/`)

- `Process { pid, arrival, burst, priority }`
- `Segment { proc, start, end }` — one Gantt block; `proc` is a process index, `SEG_IDLE` or `SEG_CS`. Adjacent blocks for the same process are merged where applicable.
- `CPU { time, remaining[], first_start[], completion[], segs[], last, context_switches, overhead }`
- `Schedule { name, note, CPU }`, `ProcMetrics`, `Summary`, `Options`

## 3. Shared CPU model (`src/cpu.c`)

| Function | Meaning |
|---|---|
| `cpu_idle_until(t)` | Add an IDLE block until time `t`. |
| `cpu_dispatch(i)` | If `i` differs from the last process that ran, count a context switch and add a CS block when overhead is configured. |
| `cpu_run(i, d)` | Run process `i` for the permitted duration, bounded by its remaining burst; record first start and completion. |

Algorithms decide **which process runs and for how long**. The shared CPU model applies consistent rules for time, idle periods, switches and overhead.

## 4. Scheduling policies

| Algorithm | Selection rule | CPU allocation |
|---|---|---|
| FCFS | Earliest-arrived ready process | Runs to completion. |
| SJF | Shortest burst among arrived processes | Runs to completion. |
| SRTF | Shortest remaining burst among arrived processes | Reconsidered every time unit. |
| Round Robin | Front of the FIFO ready queue | Up to the configured quantum or remaining burst. |
| Priority (NP / P) | Highest effective priority; lower number means higher priority | Whole burst / reconsidered every time unit. |
| MLFQ | Front of the highest-priority non-empty queue | Time-sliced; demotion and periodic boost follow configured queue rules. |

**Tie-breaking:** earlier arrival, then input order. The implementation preserves input order by scanning with a strict comparison.

**Aging:** the effective priority improves as a process waits. The documented model is `effective priority = original priority − floor(waited time / k)`, where `k` is the aging interval and waited time excludes CPU execution.

## 5. Typical non-preemptive decision loop

```text
while not all processes are complete:
    choose the best arrived, unfinished process
    if none is ready:
        advance CPU to the next arrival (IDLE)
    else:
        dispatch process (count switch / optional overhead)
        run it for its permitted duration
```

## 6. Error handling

- Invalid CSV rows are reported with row numbers on stderr; the program exits with code 2.
- Invalid command-line options exit with code 1.
- The visualizer validates workload edits/imports before running a simulation and displays validation feedback in the interface.

## 7. Visualizer structure

| File | Role |
|---|---|
| `visualizer/app.py` | Streamlit entry point, theme, navigation and shared configuration. |
| `visualizer/scheduler/` | Python adapter for invoking the C engine and preparing results. |
| `visualizer/ui/process_input.py` | Workload editor, process creation, presets, random generation and CSV import/export. |
| `visualizer/ui/dashboard.py` | Simulation, algorithm comparison, starvation/aging and learning pages. |
| `visualizer/ui/gantt_chart.py` | Interactive Gantt chart construction. |
| `visualizer/ui/comparison.py` | Metric comparison and winner highlighting. |
| `visualizer/ui/insights.py` | Result-based observations and concept explanations. |

The visualizer is an analysis and interaction layer; scheduling policies remain implemented in C.
