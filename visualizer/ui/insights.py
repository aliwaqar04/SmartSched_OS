"""
Plain-language observations generated from the ACTUAL simulation numbers.
Rule-based text – no AI service is used.
"""
from typing import Dict, List
import pandas as pd
from scheduler import ScheduleResult, per_process_table


def battle_insights(summaries: pd.DataFrame, results: List[ScheduleResult], quantum: int) -> List[str]:
    out: List[str] = []
    by = {r.algorithm: r for r in results}
    s = summaries.set_index("Algorithm")
    procs = results[0].processes
    bursts = [p.burst for p in procs]
    avg_burst = sum(bursts) / len(bursts)

    # convoy effect
    fcfs_wt = s.loc["FCFS", "Avg Waiting"]
    sjf_wt = s.loc["SJF", "Avg Waiting"]
    first = min(procs, key=lambda p: p.arrival)
    if fcfs_wt > sjf_wt and first.burst > 1.5 * avg_burst:
        out.append(f"**Convoy effect:** {first.pid} (burst {first.burst}) arrives first and is much longer than "
                   f"the average burst ({avg_burst:.1f}). Under FCFS everyone waits behind it, so FCFS average "
                   f"waiting time is {fcfs_wt} vs {sjf_wt} for SJF.")
    elif fcfs_wt > sjf_wt:
        out.append(f"SJF reduced average waiting time from {fcfs_wt} (FCFS) to {sjf_wt} by running short "
                   "jobs first – short jobs stop waiting behind long ones.")

    srtf_wt = s.loc["SRTF", "Avg Waiting"]
    if srtf_wt < sjf_wt:
        out.append(f"SRTF ({srtf_wt}) beat SJF ({sjf_wt}) on waiting time because it can **preempt** a running "
                   "job when a shorter one arrives. The cost: "
                   f"{int(s.loc['SRTF', 'Context Switches'])} context switches vs {int(s.loc['SJF', 'Context Switches'])}.")
    elif srtf_wt == sjf_wt:
        out.append("SRTF and SJF gave the same waiting time: no arriving job was ever shorter than the "
                   "remaining time of the running job at the right moment, so preemption never helped.")

    rr_name = next(a for a in s.index if a.startswith("Round Robin"))
    rr_rt = s.loc[rr_name, "Avg Response"]
    non_preemptive_rt = min(s.loc["FCFS", "Avg Response"], s.loc["SJF", "Avg Response"])
    out.append(f"Round Robin's average response time is {rr_rt}, compared with {non_preemptive_rt} for the "
               "best non-preemptive algorithm (FCFS/SJF). Time slicing gives every process the CPU early, which "
               f"is why RR suits interactive systems – but it made {int(s.loc[rr_name, 'Context Switches'])} "
               "context switches.")
    if quantum >= max(bursts):
        out.append(f"The quantum ({quantum}) is ≥ the longest burst ({max(bursts)}), so Round Robin behaves "
                   "exactly like FCFS. Try a smaller quantum.")
    elif quantum <= 1:
        out.append("A quantum of 1 gives the fastest response but the most context switches – with real "
                   "switching overhead this wastes CPU time.")

    pr_name = next(a for a in s.index if a.startswith("Priority"))
    t = per_process_table(by[pr_name])
    worst = t.loc[t["Waiting"].idxmax()]
    if worst["Priority"] == t["Priority"].max() and worst["Waiting"] > t["Waiting"].mean() * 1.5:
        out.append(f"Under {pr_name}, **{worst['PID']}** has the lowest priority ({worst['Priority']}) and waited "
                   f"{worst['Waiting']} units – {worst['Waiting'] / max(t['Waiting'].mean(), 1e-9):.1f}× the average. "
                   "This is the beginning of starvation; aging would fix it.")

    idle = s["Idle Time"].iloc[0]
    if idle > 0:
        out.append(f"The CPU was idle for {idle} units because no process had arrived yet. Idle time is a "
                   "property of the workload: every non-overhead algorithm has the same idle and busy time here, "
                   "so CPU utilization and throughput are equal across them.")
    out.append("No algorithm is universally best: the winner depends on the workload (burst lengths, "
               "arrival pattern, priorities) and on which metric you care about.")
    return out


def single_insights(result: ScheduleResult, summary: Dict) -> List[str]:
    t = per_process_table(result)
    worst = t.loc[t["Waiting"].idxmax()]
    lines = [f"**{worst['PID']}** waited the longest ({worst['Waiting']} units).",
             f"The CPU was busy {summary['Busy Time']} of {summary['Total Time']} units "
             f"({summary['CPU Utilization %']}% utilization) and switched context {summary['Context Switches']} time(s)."]
    if summary["Overhead Time"]:
        lines.append(f"Context-switch overhead consumed {summary['Overhead Time']} units – time the CPU did no useful work.")
    return lines


CONCEPTS = {
    "FCFS & the convoy effect": "FCFS runs processes in arrival order and never preempts. It is simple and fair "
        "in order, but if a long job arrives first, every short job behind it waits – like cars stuck behind a "
        "slow truck. That is the **convoy effect**, and it inflates average waiting time.",
    "Why SJF lowers waiting time": "Running the shortest available job first means fewer processes are kept "
        "waiting for long periods. For a set of jobs that are all available, SJF gives the minimum possible "
        "average waiting time. Its weaknesses: burst times must be known (or predicted), and long jobs can starve.",
    "SRTF vs SJF": "SRTF is the **preemptive** version of SJF. At every moment it runs the job with the least "
        "remaining time, so a short newcomer can interrupt a long job. It usually gives lower waiting time than "
        "SJF but causes more context switches.",
    "Round Robin & responsiveness": "Each process gets a fixed time slice (quantum) in turn. Nobody waits more "
        "than (n−1)×q before getting the CPU, so response time is good – ideal for time-sharing systems.",
    "Choosing the time quantum": "A very large quantum makes RR behave like FCFS. A very small quantum gives "
        "great response time but many context switches – with real overhead, the CPU spends more time switching "
        "than working. A common rule: most bursts should finish within one quantum.",
    "Priority scheduling": "Each process has a priority; the CPU goes to the highest-priority ready process. "
        "In SmartSched a **lower number means higher priority**. Non-preemptive: a running process keeps the CPU. "
        "Preemptive: a newly arrived higher-priority process takes the CPU immediately.",
    "Starvation & aging": "If high-priority processes keep arriving, a low-priority process may wait "
        "indefinitely – **starvation**. **Aging** gradually raises the priority of processes that have waited a "
        "long time, so they eventually run.",
    "Preemption": "Preemptive algorithms (SRTF, RR, preemptive priority, MLFQ) can take the CPU away from a "
        "running process. This improves responsiveness and lets urgent work run sooner, at the cost of more "
        "context switches.",
    "Why context switches matter": "A context switch saves the state (registers, program counter, etc.) of one "
        "process and loads another. During that time the CPU does no useful work. More switches = more overhead. "
        "Enable the overhead setting to see its effect on completion times and utilization.",
    "MLFQ": "Multilevel Feedback Queue uses several queues with different priorities and quanta. New processes "
        "start in the top queue; a process that uses its whole quantum is demoted. Short / interactive jobs "
        "finish quickly near the top, while CPU-heavy jobs sink down. A periodic boost prevents starvation.",
    "Why workloads change the winner": "SJF shines with mixed burst lengths, RR with many short interactive jobs, "
        "FCFS when jobs are similar in length. Always compare algorithms on the same workload and state which "
        "metric you are optimising.",
}
