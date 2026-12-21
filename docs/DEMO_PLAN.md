# SmartSched — Demo video plan

**Target length:** 6–8 minutes
**Format:** both team members speak; show the terminal and the Streamlit visualizer.

| Time | Speaker | Demonstration |
|---|---|---|
| 0:00–0:40 | Ali Waqar | Introduce the CPU scheduling problem, the six algorithms, the C engine and the Python visualizer. |
| 0:40–1:35 | Ali Sher | Build from source: clone the repository, run `make`, then `make test`. Briefly explain that the scheduling engine is written in C. |
| 1:35–2:35 | Ali Waqar | CLI examples: FCFS and SRTF on `samples/textbook.csv`; show Round Robin with two quantum values and explain the response-time/context-switch trade-off. |
| 2:35–3:20 | Ali Sher | Edge cases: `samples/idle_gaps.csv`, invalid input in `tests/cases/invalid.csv`, and a run with context-switch overhead (`-o 1`). |
| 3:20–4:35 | Ali Waqar | Start the visualizer with `make gui`. Show Overview, then Workload: edit a process, add one, load a preset, generate a workload, and import/export CSV. |
| 4:35–5:35 | Ali Sher | Show Simulate: choose an algorithm, inspect the Gantt chart, switch to separate process rows, and explain waiting/turnaround/response metrics. |
| 5:35–6:35 | Ali Waqar | Show Algorithm Battle: winner snapshot, metric charts, numerical comparison and algorithm timelines. Explain why there is no universal winner. |
| 6:35–7:25 | Ali Sher | Load the Starvation preset. Show Starvation & Aging with and without aging, adjust `k`, and explain the waiting-time comparison. Briefly show Learn and the viva quick reference. |
| 7:25–8:00 | Both | Summarise what was implemented, mention tests, limitations and the main learning outcomes. |

## Suggested terminal commands

```bash
git clone https://github.com/aliwaqar04/SmartSched_OS.git
cd SmartSched_OS
make
make test
make pytest
./bin/smartsched -a fcfs samples/textbook.csv
./bin/smartsched -a srtf samples/textbook.csv
./bin/smartsched -a rr -q 2 samples/textbook.csv
./bin/smartsched -a rr -q 4 samples/textbook.csv
./bin/smartsched -a priority -g 1 samples/starvation.csv
make gui
```

## Recording checklist

- Use the same repository revision for the terminal demo and visualizer demo.
- Load the relevant preset before opening the related analysis page.
- Keep the browser zoom comfortable and the terminal font readable.
- Avoid showing private tokens, passwords or unrelated desktop notifications.
- Record with SimpleScreenRecorder in the VM or OBS; export the final recording as MP4.
