"""Simulate, Algorithm Battle, Starvation and Learn pages."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from scheduler import (
    fcfs, mlfq, per_process_table, priority_scheduling, round_robin,
    run_all, sjf, srtf, summary,
)
from ui.comparison import METRICS, best_algorithms, metric_bar
from ui.gantt_chart import gantt_figure
from ui.insights import CONCEPTS, battle_insights, single_insights


ALGORITHMS = [
    "FCFS",
    "SJF (non-preemptive)",
    "SRTF (preemptive SJF)",
    "Round Robin",
    "Priority",
    "MLFQ (extension)",
]


def _need_workload() -> bool:
    if not st.session_state.processes:
        st.info("No valid workload yet. Go to **📋 Workload** to add processes or load a preset.")
        if st.session_state.workload_errors:
            st.error(st.session_state.workload_errors[0])
        return False
    return True


def _metric_cards(s):
    """Present key scheduling metrics first, followed by diagnostic metrics."""
    primary = [
        ("Avg waiting", s["Avg Waiting"], "Average time spent waiting in the ready queue."),
        ("Avg turnaround", s["Avg Turnaround"], "Average time from arrival to completion."),
        ("Avg response", s["Avg Response"], "Average time until each process first gets the CPU."),
        ("CPU utilisation", f'{s["CPU Utilization %"]}%', "Busy CPU time divided by total elapsed time."),
        ("Throughput", f'{s["Throughput"]}/unit', "Processes completed per time unit."),
    ]
    cols = st.columns(5)
    for col, (label, value, help_text) in zip(cols, primary):
        col.metric(label, value, help=help_text)

    with st.expander("More performance details"):
        secondary = [
            ("Total time", s["Total Time"]),
            ("Busy time", s["Busy Time"]),
            ("Idle time", s["Idle Time"]),
            ("Context switches", s["Context Switches"]),
            ("Switch overhead", s["Overhead Time"]),
        ]
        cols = st.columns(5)
        for col, (label, value) in zip(cols, secondary):
            col.metric(label, value)


def run_selected(name, cfg, procs):
    if name == "FCFS":
        return fcfs(procs, cfg["overhead"])
    if name == "SJF (non-preemptive)":
        return sjf(procs, cfg["overhead"])
    if name == "SRTF (preemptive SJF)":
        return srtf(procs, cfg["overhead"])
    if name == "Round Robin":
        return round_robin(procs, cfg["quantum"], cfg["overhead"])
    if name == "Priority":
        return priority_scheduling(procs, cfg["preemptive"], cfg["aging"], cfg["overhead"])
    return mlfq(procs, cfg["mlfq_quanta"], cfg["mlfq_boost"], cfg["overhead"])


def _settings_summary(cfg):
    priority_mode = "Preemptive" if cfg["preemptive"] else "Non-preemptive"
    return (
        f'Quantum **{cfg["quantum"]}**  ·  Priority **{priority_mode}**  ·  '
        f'Aging **{cfg["aging"]}**  ·  Context-switch overhead **{cfg["overhead"]}**'
    )


def simulate_page(cfg):
    st.header("▶ Simulate")
    st.caption("Run one scheduling algorithm and inspect its timeline and performance.")
    if not _need_workload():
        return

    procs = st.session_state.processes
    with st.container(border=True):
        st.markdown("#### Simulation setup")
        left, right = st.columns([1, 1.5])
        algo = left.selectbox(
            "Scheduling algorithm", ALGORITHMS,
            help="Choose the policy used to decide which ready process runs next.",
        )
        right.markdown("**Active configuration**")
        right.markdown(_settings_summary(cfg))
        right.caption("Adjust quantum, priority mode, aging and overhead in the left sidebar.")

    result = run_selected(algo, cfg, procs)
    s = summary(result)

    st.markdown("### CPU timeline")
    st.caption("Each block shows which process owns the CPU over that interval. Hover over a block for exact times.")
    chart_col, info_col = st.columns([3, 1])
    with info_col:
        per_row = st.toggle(
            "Separate process rows", value=False,
            help="Show each process, idle time and context switches on separate rows.",
        )
        st.markdown("**Timeline key**")
        st.markdown("🟩 Process execution  \n⬜ CPU idle  \n🟧 Context-switch overhead")
        st.caption(f"{len(result.segments)} timeline segments · {len(procs)} processes")
    with chart_col:
        st.plotly_chart(
            gantt_figure(result, per_row), width="stretch",
            key="single_simulation_gantt",
        )

    st.markdown("### Performance overview")
    _metric_cards(s)

    st.markdown("### Process-by-process results")
    table = per_process_table(result)
    st.dataframe(table, width="stretch", hide_index=True)
    st.caption("TAT = Completion − Arrival  ·  WT = TAT − Burst  ·  RT = First start − Arrival")

    with st.expander("Inspect execution sequence"):
        segments = pd.DataFrame([
            {"Process / block": sg.pid, "Start": sg.start, "End": sg.end, "Duration": sg.duration}
            for sg in result.segments
        ])
        st.dataframe(segments, hide_index=True, width="stretch")

    observations = single_insights(result, s) + result.notes
    if observations:
        st.markdown("### What happened?")
        for line in observations:
            st.markdown(f"- {line}")


def battle_page(cfg):
    st.header("⚔ Algorithm Battle")
    st.caption("Run every scheduling policy against the same workload, then compare what each one optimises.")
    if not _need_workload():
        return

    with st.container(border=True):
        st.markdown("#### Battle configuration")
        st.markdown(_settings_summary(cfg))
        include_mlfq = st.toggle(
            "Include MLFQ extension", value=False,
            help="MLFQ is an additional algorithm and is excluded by default.",
        )
        st.caption("All algorithms use the same processes and the active settings shown above.")

    procs = st.session_state.processes
    results = run_all(
        procs, cfg["quantum"], cfg["preemptive"], cfg["aging"], cfg["overhead"],
        include_mlfq, cfg["mlfq_quanta"], cfg["mlfq_boost"],
    )
    df = pd.DataFrame([summary(r) for r in results])

    st.markdown("### Winner snapshot")
    st.caption("Best result for each metric. A tie is shown when all algorithms produce the same value.")
    winner_metrics = [
        ("Avg Waiting", "Lower is better"),
        ("Avg Turnaround", "Lower is better"),
        ("Avg Response", "Lower is better"),
        ("CPU Utilization %", "Higher is better"),
        ("Throughput", "Higher is better"),
        ("Context Switches", "Lower is better"),
    ]
    for row_start in (0, 3):
        cols = st.columns(3)
        for col, (metric_name, direction) in zip(cols, winner_metrics[row_start:row_start + 3]):
            winners = best_algorithms(df, metric_name)
            if winners:
                winning_value = df.loc[df["Algorithm"].isin(winners), metric_name].iloc[0]
                winner_text = ", ".join(winners)
                value_text = f"{winning_value:g}"
            else:
                winner_text = "All tied"
                values = pd.to_numeric(df[metric_name], errors="coerce")
                value_text = f"{values.iloc[0]:g}" if len(values) and values.nunique() == 1 else "—"
            with col.container(border=True):
                st.caption(metric_name)
                st.markdown(f"**{winner_text}**")
                st.metric("Best value", value_text, help=direction)

    st.markdown("### Performance comparison")
    st.caption("Green bars highlight the best-performing algorithm for that metric.")
    chart_metrics = [
        "Avg Waiting", "Avg Turnaround", "Avg Response", "CPU Utilization %",
        "Throughput", "Context Switches", "Idle Time",
    ]
    for i in range(0, len(chart_metrics), 2):
        cols = st.columns(2)
        for col, metric_name in zip(cols, chart_metrics[i:i + 2]):
            with col:
                safe_key = metric_name.replace(" ", "_").replace("%", "pct")
                st.plotly_chart(
                    metric_bar(df, metric_name), width="stretch",
                    key=f"battle_metric_{safe_key}",
                )

    with st.expander("View full numerical comparison"):
        display_cols = [
            c for c in [
                "Algorithm", "Avg Waiting", "Avg Turnaround", "Avg Response",
                "CPU Utilization %", "Throughput", "Context Switches", "Total Time",
                "Busy Time", "Idle Time", "Overhead Time",
            ] if c in df.columns
        ]
        st.dataframe(df[display_cols], width="stretch", hide_index=True)
        st.caption("Compare the same metric across rows; each row represents one scheduling policy.")

    st.markdown("### What the results tell us")
    observations = battle_insights(df, results, cfg["quantum"])
    if observations:
        for line in observations:
            st.markdown(f"- {line}")
    else:
        st.info("No major differences were detected for this workload. Try another preset or change the process arrival and burst times.")

    with st.expander("Inspect each algorithm's CPU timeline"):
        for result in results:
            st.markdown(f"**{result.algorithm}**")
            st.plotly_chart(
                gantt_figure(result), width="stretch",
                key=f"battle_gantt_{result.algorithm}",
            )


def starvation_page(cfg):
    st.header("◷ Starvation & Aging")
    st.caption("See how priority scheduling can leave a process waiting—and how aging can improve fairness.")

    with st.container(border=True):
        st.markdown("#### The idea")
        st.markdown(
            "Priority scheduling selects the **highest-priority ready process**. In SmartSched, "
            "a **smaller priority number means higher priority**. If higher-priority work keeps "
            "arriving, a low-priority process may wait for a long time. **Aging** gradually "
            "improves a waiting process's effective priority so it has a better chance to run."
        )
        st.info("For a clear demonstration, open **Workload** and load the **Starvation (priority)** preset.")

    if not _need_workload():
        return

    left, right = st.columns(2)
    with left:
        preemptive = st.toggle("Use preemptive priority", value=cfg["preemptive"])
    with right:
        k = st.slider(
            "Aging interval (k)", min_value=1, max_value=20,
            value=max(1, min(20, int(cfg["aging"] or 1))),
            help="A waiting process improves its effective priority by one level for every k waiting time units.",
        )

    procs = st.session_state.processes
    without = priority_scheduling(procs, preemptive, 0, cfg["overhead"])
    with_aging = priority_scheduling(procs, preemptive, k, cfg["overhead"])
    t0 = per_process_table(without)
    t1 = per_process_table(with_aging)

    waiting_before = float(t0["Waiting"].mean())
    waiting_after = float(t1["Waiting"].mean())
    max_before = int(t0["Waiting"].max())
    max_after = int(t1["Waiting"].max())

    st.markdown("### Impact at a glance")
    metric_cols = st.columns(4)
    metric_cols[0].metric("Average wait · no aging", f"{waiting_before:.2f}")
    metric_cols[1].metric("Average wait · with aging", f"{waiting_after:.2f}", f"{waiting_after - waiting_before:+.2f}")
    metric_cols[2].metric("Longest wait · no aging", max_before)
    metric_cols[3].metric("Longest wait · with aging", max_after, f"{max_after - max_before:+d}")

    st.markdown("### Waiting time by process")
    comp = t0[["PID", "Priority", "Arrival", "Burst"]].copy()
    comp["Waiting · no aging"] = t0["Waiting"].values
    comp["Waiting · with aging"] = t1["Waiting"].values
    comp["Change"] = comp["Waiting · with aging"] - comp["Waiting · no aging"]

    fig = go.Figure([
        go.Bar(
            name="Without aging", x=comp["PID"], y=comp["Waiting · no aging"],
            marker_color="#E87979",
        ),
        go.Bar(
            name=f"With aging (k={k})", x=comp["PID"], y=comp["Waiting · with aging"],
            marker_color="#84CC16",
        ),
    ])
    fig.update_layout(
        barmode="group", height=360, title="Waiting time comparison",
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(title="Waiting time (units)", gridcolor="#E5EDE0", rangemode="tozero"),
        xaxis=dict(title="Process"), margin=dict(t=55, l=12, r=12, b=12),
        legend=dict(orientation="h", y=1.12, x=0),
        font=dict(family="DM Sans, sans-serif", color="#344234"),
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(comp, hide_index=True, width="stretch")

    worst = t0.loc[t0["Waiting"].idxmax()]
    matching = t1.loc[t1["PID"] == worst["PID"], "Waiting"]
    after = int(matching.iloc[0]) if not matching.empty else int(worst["Waiting"])
    st.markdown("### Interpretation")
    st.markdown(
        f"- Without aging, **{worst['PID']}** (original priority {worst['Priority']}) "
        f"has the longest wait: **{int(worst['Waiting'])}** time units."
    )
    st.markdown(
        f"- With aging every **{k}** waiting unit(s), that process waits **{after}** time units."
    )
    st.markdown(
        f"- Average waiting time changes from **{waiting_before:.2f}** to **{waiting_after:.2f}**; "
        f"the maximum changes from **{max_before}** to **{max_after}**."
    )
    st.caption(
        "Aging is a fairness mechanism, not a promise that every metric improves. "
        "Its effect depends on the arrival times, bursts, priorities and aging interval."
    )

    with st.expander("Compare CPU timelines"):
        st.markdown("**Without aging**")
        st.plotly_chart(gantt_figure(without), width="stretch", key="starvation_without_aging")
        st.markdown(f"**With aging (k={k})**")
        st.plotly_chart(gantt_figure(with_aging), width="stretch", key="starvation_with_aging")


def learn_page():
    st.header("✳ Learn")
    st.caption("A compact guide to CPU scheduling, performance metrics and the rules implemented in SmartSched.")

    concepts = list(CONCEPTS.items())
    st.markdown("### Explore the concepts")
    search = st.text_input(
        "Find a concept", placeholder="Search: Round Robin, starvation, context switch…",
        label_visibility="collapsed",
    )
    filtered = [
        (title, body) for title, body in concepts
        if search.strip().lower() in (title + " " + body).lower()
    ] if search.strip() else concepts

    if not filtered:
        st.info("No matching concept. Try a different keyword.")
    else:
        st.caption(f"Showing {len(filtered)} of {len(concepts)} topics")
        for title, body in filtered:
            with st.expander(title):
                st.markdown(body)

    st.markdown("### SmartSched rules · viva quick reference")
    rules = [
        ("Time model", "Time uses whole-number units and starts at 0."),
        ("Priority", "A smaller priority number represents a higher priority."),
        ("Tie-breaking", "Earlier arrival wins; if arrivals tie, input order is preserved."),
        ("Preemption", "SRTF and preemptive priority reconsider the running process at each time unit. An equal-priority/equal-remaining-time newcomer does not preempt."),
        ("Round Robin", "Processes arriving during a time slice join the ready queue before the preempted process is returned to the queue."),
        ("Context switches", "A switch is counted when execution moves to a different process. The first dispatch is not counted. An idle gap does not reset the last process: P1 → idle → P2 counts as a switch."),
        ("Switch overhead", "When configured, each context switch inserts a CS segment. This overhead is separate from busy and idle CPU time."),
        ("Total time", "Elapsed time is measured from time 0 to the last completion, so an initial idle period is included."),
        ("Utilisation", "CPU utilisation = busy time ÷ total time × 100."),
        ("Throughput", "Throughput = completed processes ÷ total time."),
        ("Waiting time", "Waiting time = turnaround time − CPU burst time."),
        ("Turnaround time", "Turnaround time = completion time − arrival time."),
        ("Response time", "Response time = first CPU start − arrival time."),
        ("Aging", "Aging gradually improves a waiting process's effective priority to reduce the risk of starvation."),
    ]
    cols = st.columns(2)
    for index, (heading, explanation) in enumerate(rules):
        with cols[index % 2].container(border=True):
            st.markdown(f"**{heading}**")
            st.write(explanation)

    st.markdown("### Test it in the simulator")
    st.markdown(
        "1. Build or load a workload on **Workload**.  \n"
        "2. Use **Simulate** to inspect one algorithm's Gantt chart and process metrics.  \n"
        "3. Open **Algorithm Battle** to compare policies on the same workload.  \n"
        "4. Use **Starvation & Aging** to compare priority scheduling with and without aging."
    )
