"""Property tests: rules that must hold for EVERY algorithm of the C engine on ANY workload."""
import pytest
from scheduler import EngineError, IDLE, CONTEXT_SWITCH, fcfs, per_process_table, run_all, summary
from scheduler.common import Process
from utils.workload_generator import random_workload


def check_invariants(result):
    procs = {p.pid: p for p in result.processes}
    segs = result.segments
    assert segs[0].start == 0
    for a, b in zip(segs, segs[1:]):
        assert a.end == b.start                       # no gaps, no overlaps
    executed = {pid: 0 for pid in procs}
    for s in segs:
        if s.pid in (IDLE, CONTEXT_SWITCH):
            continue
        assert s.start >= procs[s.pid].arrival        # never before arrival
        executed[s.pid] += s.duration
    assert executed == {pid: p.burst for pid, p in procs.items()}
    t = per_process_table(result)
    assert (t["Waiting"] >= 0).all()
    assert (t["Response"] <= t["Waiting"]).all()
    assert (t["Turnaround"] == t["Completion"] - t["Arrival"]).all()
    assert (t["Waiting"] == t["Turnaround"] - t["Burst"]).all()
    s = summary(result)
    assert s["Busy Time"] + s["Idle Time"] + s["Overhead Time"] == s["Total Time"]
    assert s["Busy Time"] == sum(p.burst for p in procs.values())
    runs = [x.pid for x in segs if x.pid not in (IDLE, CONTEXT_SWITCH)]
    assert s["Context Switches"] == sum(1 for a, b in zip(runs, runs[1:]) if a != b)
    assert s["CPU Utilization %"] == round(s["Busy Time"] / s["Total Time"] * 100, 2)


@pytest.mark.parametrize("seed", range(15))
@pytest.mark.parametrize("overhead", [0, 1])
def test_random_workloads_all_algorithms(seed, overhead):
    wl = random_workload(12, (0, 30), (1, 12), (1, 5), seed=seed)
    for r in run_all(wl, quantum=3, cs_overhead=overhead, include_mlfq=True, mlfq_boost=10):
        check_invariants(r)
    for r in run_all(wl, quantum=1, priority_preemptive=True, aging_interval=2):
        check_invariants(r)


def test_large_workload():
    wl = random_workload(150, (0, 200), (1, 20), (1, 10), seed=7)
    for r in run_all(wl, quantum=4, include_mlfq=True):
        check_invariants(r)
        assert len(r.completion) == 150


def test_engine_rejects_invalid_workload():
    with pytest.raises(EngineError):
        fcfs([Process("P1", 0, 3, 1), Process("P1", 1, 2, 1)])     # duplicate PID
    with pytest.raises(EngineError):
        fcfs([Process("P1", 0, 0, 1)])                              # zero burst
