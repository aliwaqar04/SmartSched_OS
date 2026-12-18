"""
Python bridge to the C scheduling engine (bin/smartsched).

All scheduling and every metric are computed by the C program. This module
only sends the workload to it (CSV on standard input), asks for JSON output
(-j) and converts the JSON into Python objects for the charts and tables.
"""
import json
import subprocess
from pathlib import Path
from typing import List, Optional

import pandas as pd

from .common import CONTEXT_SWITCH, IDLE, Process, ScheduleResult, Segment

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "bin" / "smartsched"


class EngineError(ValueError):
    """The C engine rejected the input or is missing."""


def engine_available() -> bool:
    return ENGINE.is_file()


def _to_csv(processes: List[Process]) -> str:
    lines = ["PID,Arrival,Burst,Priority"]
    lines += [f"{p.pid},{p.arrival},{p.burst},{p.priority}" for p in processes]
    return "\n".join(lines) + "\n"


def _call(args: List[str], processes: List[Process]) -> List[ScheduleResult]:
    if not engine_available():
        raise EngineError(f"C engine not found at {ENGINE}. Run 'make' in the project folder first.")
    proc = subprocess.run([str(ENGINE), "-j", *args, "-"], input=_to_csv(processes),
                          capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        raise EngineError(proc.stderr.strip() or f"engine exited with code {proc.returncode}")
    data = json.loads(proc.stdout)
    items = data if isinstance(data, list) else [data]
    return [_result(item, processes) for item in items]


def _result(d: dict, processes: List[Process]) -> ScheduleResult:
    return ScheduleResult(
        algorithm=d["algorithm"],
        processes=processes,
        segments=[Segment(s["pid"], s["start"], s["end"]) for s in d["segments"]],
        completion={p["pid"]: p["completion"] for p in d["processes"]},
        first_start={p["pid"]: p["start"] for p in d["processes"]},
        context_switches=d["summary"]["context_switches"],
        table=d["processes"],
        metrics=d["summary"],
        notes=[d["note"]] if d["note"] else [],
    )


def _common_args(quantum=2, preemptive=False, aging=0, overhead=0, quanta=None, boost=0) -> List[str]:
    if quantum <= 0:
        raise ValueError("Time quantum must be a positive integer.")
    args = ["-q", str(quantum), "-g", str(aging), "-o", str(overhead), "-b", str(boost)]
    if preemptive:
        args.append("-p")
    if quanta:
        args += ["-m", ",".join(str(q) for q in quanta)]
    return args


# ---- one function per algorithm (same names as the earlier pure-Python version) ----
def fcfs(processes, cs_overhead=0):
    return _call(["-a", "fcfs", *_common_args(overhead=cs_overhead)], processes)[0]


def sjf(processes, cs_overhead=0):
    return _call(["-a", "sjf", *_common_args(overhead=cs_overhead)], processes)[0]


def srtf(processes, cs_overhead=0):
    return _call(["-a", "srtf", *_common_args(overhead=cs_overhead)], processes)[0]


def round_robin(processes, quantum=2, cs_overhead=0):
    return _call(["-a", "rr", *_common_args(quantum, overhead=cs_overhead)], processes)[0]


def priority_scheduling(processes, preemptive=False, aging_interval=0, cs_overhead=0):
    return _call(["-a", "priority", *_common_args(preemptive=preemptive, aging=aging_interval,
                                                  overhead=cs_overhead)], processes)[0]


def mlfq(processes, quanta: Optional[List[int]] = None, boost_interval=0, cs_overhead=0):
    return _call(["-a", "mlfq", *_common_args(quanta=quanta or [4, 8], boost=boost_interval,
                                              overhead=cs_overhead)], processes)[0]


def run_all(processes, quantum=2, priority_preemptive=False, aging_interval=0, cs_overhead=0,
            include_mlfq=False, mlfq_quanta=None, mlfq_boost=0):
    """All algorithms on the SAME workload, in one call to the engine."""
    args = ["-a", "all", *_common_args(quantum, priority_preemptive, aging_interval, cs_overhead,
                                        mlfq_quanta or [4, 8], mlfq_boost)]
    if include_mlfq:
        args.append("-x")
    return _call(args, processes)


# ---- tables for the UI (values come straight from the C engine) ----
def per_process_table(result: ScheduleResult) -> pd.DataFrame:
    return pd.DataFrame([{
        "PID": r["pid"], "Arrival": r["arrival"], "Burst": r["burst"], "Priority": r["priority"],
        "Start": r["start"], "Completion": r["completion"], "Turnaround": r["turnaround"],
        "Waiting": r["waiting"], "Response": r["response"],
    } for r in result.table])


def summary(result: ScheduleResult) -> dict:
    m = result.metrics
    return {
        "Algorithm": result.algorithm,
        "Avg Waiting": m["avg_waiting"],
        "Avg Turnaround": m["avg_turnaround"],
        "Avg Response": m["avg_response"],
        "CPU Utilization %": m["utilization"],
        "Throughput": m["throughput"],
        "Total Time": m["total_time"],
        "Busy Time": m["busy_time"],
        "Idle Time": m["idle_time"],
        "Overhead Time": m["overhead_time"],
        "Context Switches": m["context_switches"],
    }
