"""Random workloads and ready-made demo presets."""
import random
from typing import Dict, List, Optional
from scheduler.common import Process


def random_workload(n: int, arrival_range=(0, 10), burst_range=(1, 10),
                    priority_range=(1, 5), seed: Optional[int] = None) -> List[Process]:
    if n <= 0:
        raise ValueError("Number of processes must be positive.")
    if burst_range[0] < 1:
        raise ValueError("Minimum burst time must be at least 1.")
    for lo, hi in (arrival_range, burst_range, priority_range):
        if lo > hi:
            raise ValueError("Each range minimum must be <= its maximum.")
    rng = random.Random(seed)
    procs = [Process(f"P{i}", rng.randint(*arrival_range), rng.randint(*burst_range),
                     rng.randint(*priority_range)) for i in range(1, n + 1)]
    return procs


PRESETS: Dict[str, Dict] = {
    "Classic textbook (5 processes)": {
        "description": "Standard mixed workload used in most OS textbooks.",
        "processes": [("P1", 0, 8, 3), ("P2", 1, 4, 1), ("P3", 2, 9, 4),
                      ("P4", 3, 5, 2), ("P5", 4, 2, 5)],
    },
    "Convoy effect": {
        "description": "One long job arrives first; short jobs wait behind it under FCFS.",
        "processes": [("P1", 0, 20, 3), ("P2", 1, 2, 1), ("P3", 1, 2, 2),
                      ("P4", 2, 1, 2), ("P5", 2, 3, 1)],
    },
    "Starvation (priority)": {
        "description": "A low-priority job keeps getting pushed back by a stream of high-priority jobs.",
        "processes": [("Low", 0, 4, 9), ("H1", 0, 3, 1), ("H2", 2, 3, 1), ("H3", 5, 3, 1),
                      ("H4", 8, 3, 1), ("H5", 11, 3, 1), ("H6", 14, 3, 1)],
    },
    "Idle gaps": {
        "description": "CPU is idle before the first arrival and between jobs.",
        "processes": [("P1", 3, 2, 2), ("P2", 4, 3, 1), ("P3", 12, 4, 3), ("P4", 13, 1, 1)],
    },
    "Interactive vs batch (RR)": {
        "description": "Many short interactive jobs and two long batch jobs – good for Round Robin and MLFQ.",
        "processes": [("Batch1", 0, 15, 4), ("Batch2", 0, 12, 4), ("I1", 2, 2, 2), ("I2", 4, 1, 2),
                      ("I3", 6, 2, 2), ("I4", 9, 1, 2), ("I5", 12, 2, 2)],
    },
}


def preset(name: str) -> List[Process]:
    return [Process(*t) for t in PRESETS[name]["processes"]]
