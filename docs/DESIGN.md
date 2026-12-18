# SmartSched – System design

## Architecture
```
 workload.csv ──> workload.c (parse + validate) ──> Process[]
                                                        │
                       main.c (options) ──> scheduler.c: run_algorithm()
                                                        │ calls one of
                 fcfs.c  sjf.c  srtf.c  round_robin.c  priority.c  mlfq.c
                                                        │ all drive
                                       cpu.c (clock, Gantt, switches, overhead)
                                                        │
                                  metrics.c ──> output.c (text / JSON)
                                                        │ JSON (-j)
                          visualizer/ (Python, Streamlit + Plotly) – charts only
```

## Data structures (include/)
- `Process { pid, arrival, burst, priority }`
- `Segment { proc, start, end }` – one Gantt block; `proc` is a process index, `SEG_IDLE` or `SEG_CS`.
  Adjacent blocks of the same process are merged.
- `CPU { time, remaining[], first_start[], completion[], segs[], last, context_switches, overhead }`
- `Schedule { name, note, CPU }`, `ProcMetrics`, `Summary`, `Options`

## CPU model (src/cpu.c)
| Function | Meaning |
|---|---|
| `cpu_idle_until(t)` | add an IDLE block until time t |
| `cpu_dispatch(i)` | if i differs from the last process that ran: +1 context switch, add CS block if overhead > 0 |
| `cpu_run(i, d)` | run i for min(d, remaining); record first start and completion |

The algorithms only decide *which* process runs and *for how long*; the CPU model applies the same
rules to all of them.

## Algorithms
| Algorithm | Decision | Runs for |
|---|---|---|
| FCFS | earliest arrival | whole burst |
| SJF | shortest burst among arrived | whole burst |
| SRTF | shortest remaining among arrived | 1 unit, then decide again |
| RR | front of FIFO queue (circular buffer) | min(quantum, remaining) |
| Priority NP / P | lowest effective priority | whole burst / 1 unit |
| MLFQ | front of highest non-empty queue | 1 unit; demote after a full quantum |

Ties: earlier arrival, then input order (achieved by scanning in input order with a strict `<`).
Aging: `effective = priority − waited / k`, `waited = now − arrival − executed`.

## Flow of one non-preemptive decision
```
while not all done:
    choose best arrived, unfinished process
    if none: idle until next arrival
    else:    dispatch (count switch / overhead) → run whole burst
```

## Error handling
Invalid CSV rows are reported with row numbers on stderr and the program exits with code 2;
invalid options exit with code 1.
