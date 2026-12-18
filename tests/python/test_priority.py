from scheduler import priority_scheduling, per_process_table, summary
from utils.workload_generator import preset
from helpers import P, gantt
from test_fcfs import TEXTBOOK

WL = P(("P1", 0, 4, 3), ("P2", 1, 2, 1), ("P3", 2, 3, 2))


def test_non_preemptive():
    r = priority_scheduling(WL, preemptive=False)
    assert gantt(r) == [("P1", 0, 4), ("P2", 4, 6), ("P3", 6, 9)]


def test_preemptive():
    r = priority_scheduling(WL, preemptive=True)
    assert gantt(r) == [("P1", 0, 1), ("P2", 1, 3), ("P3", 3, 6), ("P1", 6, 9)]
    t = per_process_table(r).set_index("PID")
    assert t["Completion"].to_dict() == {"P1": 9, "P2": 3, "P3": 6}
    assert summary(r)["Context Switches"] == 3


def test_textbook_non_preemptive():
    r = priority_scheduling(TEXTBOOK)
    assert gantt(r) == [("P1", 0, 8), ("P2", 8, 12), ("P4", 12, 17), ("P3", 17, 26), ("P5", 26, 28)]
    assert summary(r)["Avg Waiting"] == 10.6


def test_priority_tie_uses_arrival_then_input_order():
    r = priority_scheduling(P(("B", 0, 2, 1), ("A", 0, 2, 1), ("C", 0, 2, 0)))
    assert [s.pid for s in r.segments] == ["C", "B", "A"]


def test_starvation_and_aging():
    wl = preset("Starvation (priority)")
    no_aging = per_process_table(priority_scheduling(wl)).set_index("PID")
    assert no_aging.loc["Low", "Waiting"] == 18          # runs last, 18 - 22
    aged = per_process_table(priority_scheduling(wl, aging_interval=1)).set_index("PID")
    assert aged.loc["Low", "Waiting"] == 9                # runs 9 - 13 after aging
