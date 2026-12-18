from scheduler import srtf, summary, per_process_table
from helpers import P, gantt
from test_fcfs import TEXTBOOK


def test_classic_preemption():
    r = srtf(P(("P1", 0, 7, 1), ("P2", 2, 4, 1), ("P3", 4, 1, 1), ("P4", 5, 4, 1)))
    assert gantt(r) == [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 5), ("P2", 5, 7),
                        ("P4", 7, 11), ("P1", 11, 16)]
    t = per_process_table(r).set_index("PID")
    assert t["Waiting"].to_dict() == {"P1": 9, "P2": 1, "P3": 0, "P4": 2}
    assert t["Response"].to_dict() == {"P1": 0, "P2": 0, "P3": 0, "P4": 2}
    assert summary(r)["Context Switches"] == 5


def test_textbook():
    r = srtf(TEXTBOOK)
    assert gantt(r) == [("P1", 0, 1), ("P2", 1, 5), ("P5", 5, 7), ("P4", 7, 12),
                        ("P1", 12, 19), ("P3", 19, 28)]
    assert summary(r)["Avg Waiting"] == 6.6


def test_equal_remaining_time_does_not_preempt():
    r = srtf(P(("P1", 0, 4, 1), ("P2", 1, 3, 1)))   # at t=1 both have 3 left
    assert gantt(r) == [("P1", 0, 4), ("P2", 4, 7)]


def test_idle_before_first_arrival():
    r = srtf(P(("P1", 3, 2, 1)))
    assert gantt(r) == [("IDLE", 0, 3), ("P1", 3, 5)]
