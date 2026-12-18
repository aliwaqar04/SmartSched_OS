"""
SmartSched – CPU Scheduling & Performance Analysis Simulator
Run with:  streamlit run app.py
"""
import streamlit as st

st.set_page_config(page_title="SmartSched", page_icon="🧮", layout="wide")

from scheduler import ENGINE, engine_available  # noqa: E402
from ui import dashboard, process_input  # noqa: E402

st.markdown("""
<style>
.block-container {padding-top: 2rem; max-width: 1300px;}
[data-testid="stMetric"] {background: #161A23; border: 1px solid #262B36; border-radius: 10px; padding: 10px 14px;}
[data-testid="stMetricValue"] {font-size: 1.45rem;}
h1, h2, h3 {letter-spacing: -0.01em;}
</style>
""", unsafe_allow_html=True)

if not engine_available():
    st.error(f"The C scheduling engine was not found at `{ENGINE}`.\n\n"
             "Open a terminal in the SmartSched folder and run `make`, then refresh this page.")
    st.stop()

process_input.init_state()

with st.sidebar:
    st.title("🧮 SmartSched")
    st.caption("CPU Scheduling & Performance Analysis Simulator")
    st.caption("Engine: C (`bin/smartsched`) · Visualizer: Python")
    page = st.radio("Navigate", ["🏠 Overview", "📋 Workload", "▶ Simulate", "⚔ Algorithm Battle",
                                 "🍽 Starvation & Aging", "📘 Learn"], label_visibility="collapsed")
    st.divider()
    st.subheader("Algorithm settings")
    st.caption("Drag a slider to change a setting; every page updates immediately.")
    quantum = st.slider("Round Robin time quantum", min_value=1, max_value=20, value=2,
                        help="Time slice each process gets before going to the back of the queue.")
    preemptive = st.toggle("Preemptive priority", value=False,
                           help="If on, a newly arrived higher-priority process takes the CPU immediately.")
    aging = st.slider("Aging interval (0 = off)", min_value=0, max_value=20, value=0,
                      help="Every k waiting units improve a process's priority by 1.")
    overhead = st.slider("Context-switch overhead", min_value=0, max_value=5, value=0,
                         help="Time units spent on each context switch (0 = ideal, no overhead).")
    with st.expander("MLFQ settings (extension)"):
        q0 = st.slider("Queue 0 quantum", 1, 20, 4)
        q1 = st.slider("Queue 1 quantum", 1, 30, 8)
        boost = st.slider("Priority boost every (0 = off)", 0, 100, 0)
        st.caption("Queue 2 is FCFS.")
    st.divider()
    n = len(st.session_state.processes)
    st.caption(f"Current workload: **{n}** valid process(es)" if n else "⚠ No valid workload")

cfg = {"quantum": int(quantum), "preemptive": preemptive, "aging": int(aging), "overhead": int(overhead),
       "mlfq_quanta": [int(q0), int(q1)], "mlfq_boost": int(boost)}

if page == "🏠 Overview":
    st.title("SmartSched")
    st.subheader("CPU Scheduling & Performance Analysis Simulator")
    st.write("Create a process workload, run CPU scheduling algorithms, watch their execution on an "
             "interactive Gantt chart and compare their performance side by side.")
    c = st.columns(3)
    c[0].markdown("#### 1 · Build a workload\nAdd processes by hand, load a preset, generate a random set "
                  "or import a CSV on **📋 Workload**.")
    c[1].markdown("#### 2 · Simulate\nPick FCFS, SJF, SRTF, Round Robin, Priority or MLFQ on **▶ Simulate** "
                  "and inspect the Gantt chart and metrics.")
    c[2].markdown("#### 3 · Compare\nRun every algorithm on the same workload in **⚔ Algorithm Battle** and "
                  "read the interpretation.")
    st.divider()
    st.markdown("**Algorithms:** FCFS · SJF · SRTF · Round Robin · Priority (preemptive & non-preemptive, "
                "optional aging) · MLFQ (extension)  \n"
                "**Metrics:** CT · TAT · WT · RT · CPU utilization · throughput · busy/idle time · context switches")
    st.info("All scheduling and metrics are computed by the **C engine** (`bin/smartsched`). "
            "This Python dashboard only sends it the workload and draws the results.")
    st.caption("Bahria University Islamabad · BSCS 5C · Operating Systems Lab · "
               "Ali Waqar Zafar (01-134232-268) · Ali Sher (01-134242-018)")
elif page == "📋 Workload":
    process_input.render()
elif page == "▶ Simulate":
    dashboard.simulate_page(cfg)
elif page == "⚔ Algorithm Battle":
    dashboard.battle_page(cfg)
elif page == "🍽 Starvation & Aging":
    dashboard.starvation_page(cfg)
else:
    dashboard.learn_page()
