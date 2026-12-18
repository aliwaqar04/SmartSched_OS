# Demo video plan (5–8 minutes, both members speak)

| Time | Speaker | What to show |
|---|---|---|
| 0:00–0:40 | Ali Waqar | Introduction: problem, the six algorithms, C engine + Python visualizer |
| 0:40–1:40 | Ali Sher | **Build from scratch:** `git clone https://github.com/aliwaqar04/SmartSched_OS.git`, `cd SmartSched_OS`, `make`, `make test` (all pass) |
| 1:40–3:00 | Ali Waqar | CLI: `./bin/smartsched -a fcfs samples/textbook.csv` (avg WT 11.4), `-a srtf` (P1 preempted at t=1, avg WT 6.6), `-a rr -q 1` vs `-q 4` (25 vs 8 switches) |
| 3:00–4:00 | Ali Sher | Edge cases: `samples/idle_gaps.csv` (idle CPU, 58.82 % utilization), `tests/cases/invalid.csv` (row errors), `-a rr -q 2 -o 1` (CS blocks, 68.29 % utilization) |
| 4:00–5:30 | Ali Waqar | Visualizer (`make gui`): Workload page (set a Burst to 0 → red error), Simulate (hover the Gantt chart), Algorithm Battle (winners, charts), quantum slider |
| 5:30–6:30 | Ali Sher | Starvation preset → Starvation & Aging page: Low waits 18 → aging slider 1 → 9. Convoy preset → Battle: FCFS 17.0 vs SRTF 3.2 |
| 6:30–7:00 | Both | Conclusion: no universal best algorithm; lessons learned |

Record with SimpleScreenRecorder in the VM (`sudo apt install simplescreenrecorder`) or OBS on Windows; export MP4.
