import pytest
from scheduler import round_robin, summary
from helpers import P, gantt
from test_fcfs import TEXTBOOK


def test_textbook_q2():
    r = round_robin(TEXTBOOK, quantum=2)
    assert gantt(r) == [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 6), ("P1", 6, 8), ("P4", 8, 10),
                        ("P5", 10, 12), ("P2", 12, 14), ("P3", 14, 16), ("P1", 16, 18),
                        ("P4", 18, 20), ("P3", 20, 22), ("P1", 22, 24), ("P4", 24, 25),
                        ("P3", 25, 28)]
    s = summary(r)
    assert s["Avg Waiting"] == 13.0 and s["Avg Response"] == 2.8
    assert s["Context Switches"] == 13


def test_process_finishes_before_quantum_expires():
    r = round_robin(P(("P1", 0, 2, 1), ("P2", 0, 5, 1)), quantum=4)
    assert gantt(r) == [("P1", 0, 2), ("P2", 2, 7)]
    assert summary(r)["Context Switches"] == 1


def test_new_arrival_goes_before_preempted_process():
    r = round_robin(P(("P1", 0, 4, 1), ("P2", 2, 2, 1)), quantum=2)
    assert gantt(r) == [("P1", 0, 2), ("P2", 2, 4), ("P1", 4, 6)]


def test_idle_period():
    r = round_robin(P(("P1", 0, 1, 1), ("P2", 5, 2, 1)), quantum=2)
    assert gantt(r) == [("P1", 0, 1), ("IDLE", 1, 5), ("P2", 5, 7)]


@pytest.mark.parametrize("q", [0, -3])
def test_invalid_quantum(q):
    with pytest.raises(ValueError):
        round_robin(P(("P1", 0, 1, 1)), quantum=q)


def test_large_quantum_behaves_like_fcfs():
    from scheduler import fcfs
    assert gantt(round_robin(TEXTBOOK, quantum=100)) == gantt(fcfs(TEXTBOOK))
