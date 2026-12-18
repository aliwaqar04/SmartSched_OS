from scheduler import sjf, summary, per_process_table
from helpers import P, gantt
from test_fcfs import TEXTBOOK


def test_textbook():
    r = sjf(TEXTBOOK)
    assert gantt(r) == [("P1", 0, 8), ("P5", 8, 10), ("P2", 10, 14), ("P4", 14, 19), ("P3", 19, 28)]
    assert summary(r)["Avg Waiting"] == 8.2


def test_does_not_pick_process_that_has_not_arrived():
    r = sjf(P(("P1", 0, 6, 1), ("P2", 2, 1, 1)))
    assert gantt(r) == [("P1", 0, 6), ("P2", 6, 7)]     # non-preemptive


def test_tie_on_burst_uses_arrival_then_input_order():
    r = sjf(P(("P1", 0, 5, 1), ("P2", 1, 2, 1), ("P3", 1, 2, 1)))
    assert gantt(r) == [("P1", 0, 5), ("P2", 5, 7), ("P3", 7, 9)]


def test_idle_gap():
    r = sjf(P(("P1", 0, 1, 1), ("P2", 4, 2, 1)))
    assert gantt(r) == [("P1", 0, 1), ("IDLE", 1, 4), ("P2", 4, 6)]
