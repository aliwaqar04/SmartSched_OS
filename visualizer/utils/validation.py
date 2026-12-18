"""Input validation for workloads and parameters."""
import re
from typing import List, Tuple
import pandas as pd
from scheduler.common import Process

REQUIRED_COLUMNS = ["PID", "Arrival", "Burst", "Priority"]
MAX_PROCESSES = 200      # same limits as the C engine (include/process.h, src/workload.c)
MAX_VALUE = 10000
PID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,31}$")


def _is_whole_number(value) -> bool:
    try:
        f = float(value)
    except (TypeError, ValueError):
        return False
    return f == int(f)


def validate_workload(df: pd.DataFrame) -> Tuple[List[Process], List[str]]:
    """
    Check a workload table. Returns (processes, errors).
    If errors is non-empty, processes is an empty list.
    """
    errors: List[str] = []
    if df is None or df.empty:
        return [], ["The workload is empty. Add at least one process."]

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return [], [f"Missing column(s): {', '.join(missing)}. Required: {', '.join(REQUIRED_COLUMNS)}."]

    df = df.dropna(how="all")
    if len(df) > MAX_PROCESSES:
        errors.append(f"Too many processes ({len(df)}). Maximum is {MAX_PROCESSES}.")

    processes: List[Process] = []
    seen = set()
    for i, row in enumerate(df.itertuples(index=False), start=1):
        pid = "" if pd.isna(row.PID) else str(row.PID).strip()
        if not pid:
            errors.append(f"Row {i}: PID is empty.")
            continue
        if not PID_PATTERN.match(pid):
            errors.append(f"Row {i}: PID '{pid}' must be 1-31 letters, digits, '_' or '-'.")
        if pid.upper() in ("IDLE", "CS"):
            errors.append(f"Row {i}: '{pid}' is reserved; choose another PID.")
        if pid in seen:
            errors.append(f"Row {i}: duplicate PID '{pid}'.")
        seen.add(pid)

        ok = True
        for col, minimum in (("Arrival", 0), ("Burst", 1), ("Priority", 0)):
            val = getattr(row, col)
            if not _is_whole_number(val):
                errors.append(f"Row {i} ({pid}): {col} must be a whole number.")
                ok = False
            elif int(float(val)) < minimum:
                rule = "greater than 0" if minimum == 1 else "0 or more"
                errors.append(f"Row {i} ({pid}): {col} must be {rule}.")
                ok = False
            elif int(float(val)) > MAX_VALUE:
                errors.append(f"Row {i} ({pid}): {col} must be at most {MAX_VALUE}.")
                ok = False
        if ok:
            processes.append(Process(pid, int(float(row.Arrival)), int(float(row.Burst)),
                                     int(float(row.Priority))))

    if errors:
        return [], errors
    return processes, []


def validate_positive_int(value, name: str) -> List[str]:
    if not _is_whole_number(value) or int(float(value)) <= 0:
        return [f"{name} must be a positive whole number."]
    return []


def processes_to_df(processes: List[Process]) -> pd.DataFrame:
    return pd.DataFrame([{"PID": p.pid, "Arrival": p.arrival, "Burst": p.burst,
                          "Priority": p.priority} for p in processes],
                        columns=REQUIRED_COLUMNS)
