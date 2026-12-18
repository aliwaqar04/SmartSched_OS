"""Simulate, Algorithm Battle, Starvation and Learn pages."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from scheduler import (fcfs, mlfq, per_process_table, priority_scheduling, round_robin, run_all,
                       sjf, srtf, summary)
from ui.comparison import METRICS, best_algorithms, metric_bar
from ui.gantt_chart import gantt_figure
from ui.insights import CONCEPTS, battle_insights, single_insights


def _need_workload() -> bool:
    if not st.session_state.processes:
        st.info("No valid workload yet. Go to **📋 Workload** to add processes or load a preset.")
        if st.session_state.workload_errors:
            st.error(st.session_state.workload_errors[0])
        return False
    return True


def _metric_cards(s):
    c = st.columns(5)
    c[0].metric("Avg Waiting", s["Avg Waiting"])
    c[1].metric("Avg Turnaround", s["Avg Turnaround"])
    c[2].metric("Avg Response", s["Avg Response"])
    c[3].metric("CPU Utilization", f"{s['CPU Utilization %']}%")
    c[4].metric("Throughput", f"{s['Throughput']}/unit")
    c = st.columns(5)
    c[0].metric("Total Time", s["Total Time"])
    c[1].metric("Busy Time", s["Busy Time"])
    c[2].metric("Idle Time", s["Idle Time"])
    c[3].metric("Context Switches", s["Context Switches"])
    c[4].metric("Switch Overhead", s["Overhead Time"])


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


def simulate_page(cfg):
    st.header("▶ Simulate one algorithm")
    if not _need_workload():
        return
    procs = st.session_state.processes
    algo = st.selectbox("Algorithm", ["FCFS", "SJF (non-preemptive)", "SRTF (preemptive SJF)",
                                      "Round Robin", "Priority", "MLFQ (extension)"])
    st.caption(f"Settings now: quantum = {cfg['quantum']}, priority = "
               f"{'preemptive' if cfg['preemptive'] else 'non-preemptive'}, aging = {cfg['aging']}, "
               f"overhead = {cfg['overhead']}. Change them with the sliders in the left sidebar (scroll down).")
    result = run_selected(algo, cfg, procs)
    s = summary(result)

    st.subheader(f"Gantt chart — {result.algorithm}")
    per_row = st.toggle("Show one row per process", value=False)
    st.plotly_chart(gantt_figure(result, per_row), width="stretch")

    st.subheader("Performance")
    _metric_cards(s)

    st.subheader("Per-process results")
    t = per_process_table(result)
    st.dataframe(t, width="stretch", hide_index=True)
    st.caption("TAT = Completion − Arrival · WT = TAT − Burst · RT = First start − Arrival")
    with st.expander("Execution sequence (Gantt segments)"):
        st.dataframe(pd.DataFrame([{"Block": sg.pid, "Start": sg.start, "End": sg.end, "Duration": sg.duration}
                                   for sg in result.segments]), hide_index=True, width="stretch")
    st.subheader("Observations")
    for line in single_insights(result, s) + result.notes:
        st.markdown(f"- {line}")


def battle_page(cfg):
    st.header("⚔ Algorithm Battle")
    st.write("All algorithms run on the **same workload** with the settings from the sidebar.")
    st.caption(f"Settings now: quantum = {cfg['quantum']}, priority = "
               f"{'preemptive' if cfg['preemptive'] else 'non-preemptive'}, aging = {cfg['aging']}, "
               f"overhead = {cfg['overhead']}. Change them with the sliders in the left sidebar (scroll down).")
    if not _need_workload():
        return
    procs = st.session_state.processes
    include_mlfq = st.checkbox("Include MLFQ (extension)", value=False)
    results = run_all(procs, cfg["quantum"], cfg["preemptive"], cfg["aging"], cfg["overhead"],
                      include_mlfq, cfg["mlfq_quanta"], cfg["mlfq_boost"])
    df = pd.DataFrame([summary(r) for r in results])

    st.subheader("Winners by metric")
    cols = st.columns(3)
    for i, m in enumerate(["Avg Waiting", "Avg Turnaround", "Avg Response",
                           "CPU Utilization %", "Throughput", "Context Switches"]):
        w = best_algorithms(df, m)
        cols[i % 3].metric(m, ", ".join(w) if w else "Tie (all equal)",
                           help="Lowest is best" if METRICS[m] else "Highest is best")

    st.subheader("Comparison table")
    st.dataframe(df, width="stretch", hide_index=True)

    st.subheader("Charts")
    st.caption("Green bars = best value for that metric.")
    metrics = ["Avg Waiting", "Avg Turnaround", "Avg Response", "CPU Utilization %", "Throughput",
               "Context Switches", "Idle Time"]
    for i in range(0, len(metrics), 2):
        c = st.columns(2)
        for j, m in enumerate(metrics[i:i + 2]):
            c[j].plotly_chart(metric_bar(df, m), width="stretch")

    st.subheader("Interpretation")
    for line in battle_insights(df, results, cfg["quantum"]):
        st.markdown(f"- {line}")

    st.subheader("Gantt charts side by side")
    for r in results:
        st.markdown(f"**{r.algorithm}**")
        st.plotly_chart(gantt_figure(r), width="stretch", key=f"g_{r.algorithm}")


def starvation_page(cfg):
    st.header("🍽 Starvation & Aging")
    st.write("Priority scheduling always picks the highest-priority ready process (lowest number). "
             "If high-priority work keeps arriving, low-priority processes can wait for a very long time. "
             "**Aging** improves a waiting process's priority by 1 for every *k* time units it waits.")
    st.info("Tip: load the **Starvation (priority)** preset on the Workload page for a clear demonstration.")
    if not _need_workload():
        return
    procs = st.session_state.processes
    c1, c2 = st.columns(2)
    preemptive = c1.toggle("Preemptive priority", value=cfg["preemptive"])
    k = c2.slider("Aging interval k (time units per +1 priority)", 1, 20, max(cfg["aging"], 1))
    without = priority_scheduling(procs, preemptive, 0, cfg["overhead"])
    with_aging = priority_scheduling(procs, preemptive, k, cfg["overhead"])
    t0 = per_process_table(without)
    t1 = per_process_table(with_aging)

    comp = t0[["PID", "Priority", "Arrival", "Burst"]].copy()
    comp["Waiting (no aging)"] = t0["Waiting"]
    comp["Waiting (aging)"] = t1["Waiting"]
    comp["Change"] = comp["Waiting (aging)"] - comp["Waiting (no aging)"]
    st.dataframe(comp, hide_index=True, width="stretch")

    fig = go.Figure([
        go.Bar(name="Without aging", x=comp["PID"], y=comp["Waiting (no aging)"], marker_color="#E5626B"),
        go.Bar(name=f"With aging (k={k})", x=comp["PID"], y=comp["Waiting (aging)"], marker_color="#5CC08A"),
    ])
    fig.update_layout(barmode="group", height=340, title="Waiting time per process",
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                      yaxis=dict(gridcolor="rgba(255,255,255,0.08)"), margin=dict(t=50, l=10, r=10, b=10))
    st.plotly_chart(fig, width="stretch")

    worst = t0.loc[t0["Waiting"].idxmax()]
    after = int(t1.set_index("PID").loc[worst["PID"], "Waiting"])
    st.markdown(f"- Without aging, **{worst['PID']}** (priority {worst['Priority']}) waits the longest: "
                f"**{worst['Waiting']}** units.")
    st.markdown(f"- With aging every {k} unit(s), its waiting time becomes **{after}** units.")
    st.markdown(f"- Max waiting time: {t0['Waiting'].max()} → {t1['Waiting'].max()}; "
                f"average: {t0['Waiting'].mean():.2f} → {t1['Waiting'].mean():.2f}. Aging trades a little "
                "average performance for fairness.")
    st.markdown("**Without aging**")
    st.plotly_chart(gantt_figure(without), width="stretch", key="starv_a")
    st.markdown(f"**With aging (k={k})**")
    st.plotly_chart(gantt_figure(with_aging), width="stretch", key="starv_b")


def learn_page():
    st.header("📘 Learn")
    st.write("Short explanations of the concepts behind the simulator. Each one can be checked live on the "
             "Simulate and Algorithm Battle pages.")
    for title, text in CONCEPTS.items():
        with st.expander(title):
            st.markdown(text)
    with st.expander("Rules used by SmartSched (for the viva)"):
        st.markdown("""
- **Time** is in whole units starting at 0.
- **Priority:** lower number = higher priority.
- **Ties:** earlier arrival wins, then the order in the input table.
- **SRTF / preemptive priority** re-decide after every time unit; an equal newcomer does **not** preempt.
- **Round Robin:** processes arriving during a slice join the queue **before** the preempted process.
- **Context switch:** counted when the CPU starts a process different from the last one that ran.
  The first dispatch is not counted. Idle gaps are ignored: P1→idle→P2 = 1, P1→idle→P1 = 0.
- **Overhead (optional):** each switch inserts a "CS" block; it is neither busy nor idle time.
- **Total time** runs from t = 0 to the last completion, so idle time before the first arrival counts.
- **Utilization** = busy / total × 100 · **Throughput** = processes / total time.
""")
