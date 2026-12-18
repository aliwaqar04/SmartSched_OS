"""Expected values below were calculated by hand, not taken from the program."""
from scheduler import fcfs, summary, per_process_table
from helpers import P, gantt

TEXTBOOK = P(("P1", 0, 8, 3), ("P2", 1, 4, 1), ("P3", 2, 9, 4), ("P4", 3, 5, 2), ("P5", 4, 2, 5))


def test_textbook_order_and_times():
    r = fcfs(TEXTBOOK)
    assert gantt(r) == [("P1", 0, 8), ("P2", 8, 12), ("P3", 12, 21), ("P4", 21, 26), ("P5", 26, 28)]
    t = per_process_table(r).set_index("PID")
    assert t["Completion"].to_dict() == {"P1": 8, "P2": 12, "P3": 21, "P4": 26, "P5": 28}
    assert t["Waiting"].to_dict() == {"P1": 0, "P2": 7, "P3": 10, "P4": 18, "P5": 22}
    s = summary(r)
    assert s["Avg Waiting"] == 11.4 and s["Avg Turnaround"] == 17.0
    assert s["Context Switches"] == 4


def test_idle_before_first_arrival_and_between_jobs():
    r = fcfs(P(("P1", 2, 3, 1), ("P2", 10, 2, 1)))
    assert gantt(r) == [("IDLE", 0, 2), ("P1", 2, 5), ("IDLE", 5, 10), ("P2", 10, 12)]
    s = summary(r)
    assert s["Total Time"] == 12 and s["Busy Time"] == 5 and s["Idle Time"] == 7
    assert s["CPU Utilization %"] == 41.67
    assert s["Throughput"] == round(2 / 12, 4)
    assert s["Avg Waiting"] == 0 and s["Avg Response"] == 0
    assert s["Context Switches"] == 1      # P1 -> idle -> P2 counts once


def test_single_process():
    r = fcfs(P(("A", 0, 5, 1)))
    assert gantt(r) == [("A", 0, 5)]
    assert summary(r)["Context Switches"] == 0


def test_simultaneous_arrival_uses_input_order():
    r = fcfs(P(("B", 0, 2, 1), ("A", 0, 2, 1)))
    assert [s.pid for s in r.segments] == ["B", "A"]


def test_overhead_shifts_times():
    r = fcfs(P(("P1", 0, 2, 1), ("P2", 0, 3, 1)), cs_overhead=1)
    assert gantt(r) == [("P1", 0, 2), ("CS", 2, 3), ("P2", 3, 6)]
    s = summary(r)
    assert s["Busy Time"] == 5 and s["Overhead Time"] == 1 and s["Idle Time"] == 0
    assert s["Avg Waiting"] == 1.5     # P1: 0, P2: 6-0-3 = 3
