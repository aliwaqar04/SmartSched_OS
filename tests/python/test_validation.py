import pandas as pd
import pytest
from utils.validation import validate_workload, validate_positive_int
from utils.workload_generator import random_workload, PRESETS, preset


def df(rows):
    return pd.DataFrame(rows, columns=["PID", "Arrival", "Burst", "Priority"])


def test_valid():
    procs, errs = validate_workload(df([["P1", 0, 3, 1], ["P2", 2, 4, 2]]))
    assert errs == [] and len(procs) == 2


@pytest.mark.parametrize("rows", [
    [["P1", 0, 3, 1], ["P1", 1, 2, 1]],       # duplicate PID
    [["P1", -1, 3, 1]],                       # negative arrival
    [["P1", 0, 0, 1]],                        # zero burst
    [["P1", 0, -2, 1]],                       # negative burst
    [["P1", 0, 2.5, 1]],                      # non-integer
    [["P1", "x", 2, 1]],                      # not a number
    [["", 0, 2, 1]],                          # empty PID
    [["IDLE", 0, 2, 1]],                      # reserved PID
    [["P1", 0, 2, -1]],                       # negative priority
])
def test_invalid(rows):
    procs, errs = validate_workload(df(rows))
    assert procs == [] and errs


def test_empty_and_missing_columns():
    assert validate_workload(df([]))[1]
    assert validate_workload(pd.DataFrame({"PID": ["P1"]}))[1]


def test_quantum_validation():
    assert validate_positive_int(2, "Quantum") == []
    assert validate_positive_int(0, "Quantum") and validate_positive_int("a", "Quantum")


def test_random_generator_respects_ranges():
    wl = random_workload(50, (5, 9), (2, 4), (1, 3), seed=1)
    assert all(5 <= p.arrival <= 9 and 2 <= p.burst <= 4 and 1 <= p.priority <= 3 for p in wl)
    with pytest.raises(ValueError):
        random_workload(5, burst_range=(0, 3))


def test_presets_are_valid():
    for name in PRESETS:
        assert preset(name)
