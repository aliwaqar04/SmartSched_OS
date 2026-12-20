"""Plain-language observations generated from actual simulation results.

Rule-based text only; no AI service is used.
"""
from typing import Dict, List

import pandas as pd

from scheduler import ScheduleResult, per_process_table


def battle_insights(summaries: pd.DataFrame, results: List[ScheduleResult], quantum: int) -> List[str]:
    """Explain meaningful differences found in a same-workload comparison."""
    if summaries.empty or not results:
        return ["Run a comparison with a valid workload to generate observations."]

    out: List[str] = []
    s = summaries.set_index("Algorithm")
    names = list(s.index)
    procs = results[0].processes
    bursts = [p.burst for p in procs]
    avg_burst = sum(bursts) / len(bursts) if bursts else 0

    def metric(algo: str, key: str):
        return s.loc[algo, key] if algo in s.index and key in s.columns else None

    # FCFS compared with SJF/SRTF.
    fcfs_wt, sjf_wt = metric("FCFS", "Avg Waiting"), metric("SJF", "Avg Waiting")
    if fcfs_wt is not None and sjf_wt is not None and fcfs_wt > sjf_wt:
        first = min(procs, key=lambda p: p.arrival) if procs else None
        if first and avg_burst and first.burst > 1.5 * avg_burst:
            out.append(
                f"**Convoy effect:** {first.pid} arrives first with a burst of {first.burst}, "
                f"well above the workload average ({avg_burst:.1f}). FCFS makes later jobs wait "
                f"behind it: average waiting is {fcfs_wt} versus {sjf_wt} for SJF."
            )
        else:
            out.append(
                f"SJF reduces average waiting from {fcfs_wt} (FCFS) to {sjf_wt} by prioritising "
                "shorter available jobs."
            )

    srtf_wt = metric("SRTF", "Avg Waiting")
    sjf_switches, srtf_switches = metric("SJF", "Context Switches"), metric("SRTF", "Context Switches")
    if srtf_wt is not None and sjf_wt is not None:
        if srtf_wt < sjf_wt:
            detail = ""
            if sjf_switches is not None and srtf_switches is not None:
                detail = f" It also makes {int(srtf_switches)} context switches versus {int(sjf_switches)} for SJF."
            out.append(
                f"SRTF achieves lower average waiting ({srtf_wt} versus {sjf_wt}) because it can "
                f"preempt a running job when a shorter one arrives.{detail}"
            )
        elif srtf_wt == sjf_wt:
            out.append("SRTF and SJF have the same average waiting time on this workload; preemption did not improve it.")

    rr_name = next((a for a in names if a.startswith("Round Robin")), None)
    if rr_name:
        rr_rt = metric(rr_name, "Avg Response")
        non_preemptive = [metric(a, "Avg Response") for a in ("FCFS", "SJF") if metric(a, "Avg Response") is not None]
        if rr_rt is not None and non_preemptive:
            best_np = min(non_preemptive)
            switches = metric(rr_name, "Context Switches")
            switch_text = f" It performs {int(switches)} context switches." if switches is not None else ""
            out.append(
                f"Round Robin's average response time is {rr_rt}; the best available non-preemptive "
                f"result is {best_np}. Its time slices give processes earlier CPU access, which is useful "
                f"for interactive workloads.{switch_text}"
            )
        if quantum >= max(bursts, default=0):
            out.append(f"The quantum ({quantum}) is at least as large as the longest CPU burst, so Round Robin behaves like FCFS for this workload.")
        elif quantum <= 1:
            out.append("A quantum of 1 is very small: it can improve responsiveness but may increase context-switch overhead.")

    priority_name = next((a for a in names if a.startswith("Priority")), None)
    if priority_name:
        priority_result = next((r for r in results if r.algorithm == priority_name), None)
        if priority_result:
            table = per_process_table(priority_result)
            if not table.empty and "Priority" in table and table["Waiting"].mean() > 0:
                worst = table.loc[table["Waiting"].idxmax()]
                if worst["Priority"] == table["Priority"].max() and worst["Waiting"] > table["Waiting"].mean() * 1.5:
                    out.append(
                        f"**Possible starvation:** {worst['PID']} has the lowest priority and waits "
                        f"{worst['Waiting']} units, noticeably longer than the workload average. "
                        "Priority aging can help waiting processes eventually get CPU time."
                    )

    idle = metric(names[0], "Idle Time")
    if idle is not None and idle > 0:
        out.append(
            f"The CPU is idle for {idle} time units because no process is ready. This is determined by "
            "the workload's arrival pattern, not by the scheduling policy."
        )

    if len(results) > 1:
        out.append("There is no universally best scheduler: the winner depends on the workload and whether you value waiting time, responsiveness, throughput, or fewer context switches.")
    return out


def single_insights(result: ScheduleResult, summary: Dict) -> List[str]:
    table = per_process_table(result)
    if table.empty:
        return ["No process results are available for this run."]
    worst = table.loc[table["Waiting"].idxmax()]
    lines = [
        f"**{worst['PID']}** waited the longest ({worst['Waiting']} time units).",
        f"The CPU was busy for {summary['Busy Time']} of {summary['Total Time']} time units "
        f"({summary['CPU Utilization %']}% utilisation) and made {summary['Context Switches']} context switch(es).",
    ]
    if summary["Overhead Time"]:
        lines.append(f"Context-switch overhead used {summary['Overhead Time']} time units in which no process did useful work.")
    return lines


CONCEPTS = {
    "FCFS & the convoy effect": "FCFS runs processes in arrival order and never preempts. It is simple and fair in order, but a long first job can make every short job behind it wait. This is the **convoy effect**.",
    "Why SJF lowers waiting time": "Shortest Job First runs the shortest available job. When all jobs are available together and burst lengths are known, it minimises average waiting time. Long jobs can still starve.",
    "SRTF vs SJF": "SRTF is the **preemptive** version of SJF. It runs the job with the least remaining time, allowing a shorter newcomer to interrupt. This can reduce waiting time but increase context switches.",
    "Round Robin & responsiveness": "Each ready process receives a fixed time slice (quantum) in turn. This gives processes regular CPU access and is useful for time-sharing and interactive systems.",
    "Choosing the time quantum": "A very large quantum makes Round Robin behave like FCFS. A very small quantum can improve response time but causes more context switches and overhead.",
    "Priority scheduling": "The CPU selects the highest-priority ready process. In SmartSched, a **lower number means higher priority**. Preemptive priority can interrupt a running process when a higher-priority process arrives.",
    "Starvation & aging": "A low-priority process may wait indefinitely if higher-priority work keeps arriving. **Aging** gradually improves the priority of waiting processes so they eventually get CPU time.",
    "Preemption": "Preemptive algorithms can take the CPU away from a running process. This improves responsiveness but can increase context switches.",
    "Why context switches matter": "A context switch saves one process's state and loads another's. The CPU does no useful process work during the switch. Enable overhead in the sidebar to see its effect.",
    "MLFQ": "Multilevel Feedback Queue uses several priority queues with different time quanta. CPU-heavy jobs can move down while interactive jobs stay near the top; periodic boosts help prevent starvation.",
    "Why workloads change the winner": "SJF often helps with mixed burst lengths, Round Robin helps interactive workloads, and FCFS can work well when jobs are similar. Compare policies on the same workload and identify the metric you care about.",
}
