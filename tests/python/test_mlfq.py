import pytest
from scheduler import mlfq, summary
from helpers import P, gantt
from test_fcfs import TEXTBOOK


def test_textbook_demotion():
    r = mlfq(TEXTBOOK, quanta=[4, 8])
    assert gantt(r) == [("P1", 0, 4), ("P2", 4, 8), ("P3", 8, 12), ("P4", 12, 16),
                        ("P5", 16, 18), ("P1", 18, 22), ("P3", 22, 27), ("P4", 27, 28)]


def test_higher_queue_arrival_preempts_lower_queue():
    # A is demoted after 2 units; B arrives at 3 in queue 0 and preempts A.
    r = mlfq(P(("A", 0, 6, 1), ("B", 3, 1, 1)), quanta=[2, 4])
    assert gantt(r) == [("A", 0, 3), ("B", 3, 4), ("A", 4, 7)]


def test_invalid_quanta():
    with pytest.raises(ValueError):
        mlfq(P(("A", 0, 1, 1)), quanta=[2, 0])
