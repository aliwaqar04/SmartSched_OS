"""SmartSched — CPU Scheduling & Performance Analysis Simulator."""
import streamlit as st

st.set_page_config(page_title="SmartSched | CPU Scheduler", page_icon="⚡", layout="wide", initial_sidebar_state="expanded")

from scheduler import ENGINE, engine_available, run_all, summary  # noqa: E402
from ui import dashboard, process_input  # noqa: E402

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
:root { --lime:#84CC16; --lime-dark:#3F6212; --ink:#17211B; --muted:#667366; --line:#E5EDE0; --soft:#F6F9F2; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; color:var(--ink); }
h1,h2,h3,h4 { font-family:'Space Grotesk',sans-serif !important; letter-spacing:-.035em; color:var(--ink); }
.block-container { max-width:1500px; padding-top:2.0rem; padding-bottom:3rem; }
[data-testid="stSidebar"] { background:#F7FAF4; border-right:1px solid var(--line); }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h1 { font-size:1.55rem; }
[data-testid="stSidebar"] [data-testid="stRadio"] label { padding: .55rem .7rem; border-radius:10px; font-weight:600; }
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background:#EAF4DF; }
[data-testid="stMetric"] { background:#FFFFFF; border:1px solid var(--line); border-radius:14px; padding:16px 18px; box-shadow:0 2px 8px rgba(25,50,20,.035); }
[data-testid="stMetricLabel"] { color:var(--muted); font-size:.86rem; font-weight:600; }
[data-testid="stMetricValue"] { color:var(--ink); font-family:'Space Grotesk',sans-serif; font-size:1.75rem; }
[data-testid="stMetricDelta"] { font-size:.78rem; }
.stButton>button, .stDownloadButton>button { border-radius:10px; font-weight:700; min-height:2.55rem; border:1px solid #D8E5CD; }
.stButton>button[kind="primary"] { background:var(--lime); color:#20310E; border:1px solid var(--lime); }
.stButton>button[kind="primary"]:hover { background:#A3E635; border-color:#A3E635; color:#20310E; }
[data-testid="stTabs"] button { font-weight:700; }
[data-testid="stDataFrame"], [data-testid="stDataEditor"] { border:1px solid var(--line); border-radius:12px; overflow:hidden; }
[data-testid="stExpander"] { border:1px solid var(--line); border-radius:12px; background:#fff; }
hr { border-color:var(--line); }
.ss-eyebrow { color:#5B7F2A; text-transform:uppercase; letter-spacing:.13em; font-size:.72rem; font-weight:800; margin-bottom:.35rem; }
.ss-subtitle { color:var(--muted); font-size:1.02rem; line-height:1.6; max-width:850px; }
.ss-panel { background:linear-gradient(135deg,#F7FAF3,#FFFFFF); border:1px solid var(--line); border-radius:18px; padding:22px 24px; }
.ss-pill { display:inline-block; background:#EAF5DA; color:#3F6212; border-radius:999px; padding:5px 11px; font-size:.75rem; font-weight:800; }
.ss-footer { color:#899588; font-size:.78rem; padding-top:1.2rem; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

if not engine_available():
    st.error(f"The C scheduling engine was not found at `{ENGINE}`. Open a terminal in the project folder, run `make`, then refresh this page.")
    st.stop()

process_input.init_state()
PAGES = {"Overview":"⌂", "Workload":"▦", "Simulate":"▶", "Algorithm Battle":"⚔", "Starvation & Aging":"◷", "Learn":"✳"}

with st.sidebar:
    st.markdown("<div style='padding:8px 4px 14px'><div style='font-size:2rem'>⚡</div><h1 style='margin:0'>SmartSched</h1><div style='color:#71806E;font-size:.78rem'>CPU SCHEDULING STUDIO</div></div>", unsafe_allow_html=True)
    st.markdown("<span class='ss-pill'>C ENGINE · LIVE SIMULATION</span>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("**WORKSPACE**")
    page = st.radio("Navigate", list(PAGES), format_func=lambda x: f"{PAGES[x]}   {x}", label_visibility="collapsed")
    st.divider()
    st.markdown("**SIMULATION SETTINGS**")
    quantum = st.slider("Round Robin quantum", 1, 20, 2, help="Time slice assigned to each process.")
    preemptive = st.toggle("Preemptive priority", value=False)
    aging = st.slider("Aging interval · 0 = off", 0, 20, 0)
    overhead = st.slider("Context-switch overhead", 0, 5, 0)
    with st.expander("MLFQ settings"):
        q0 = st.slider("Queue 0 quantum", 1, 20, 4)
        q1 = st.slider("Queue 1 quantum", 1, 30, 8)
        boost = st.slider("Priority boost · 0 = off", 0, 100, 0)
        st.caption("Queue 2 uses FCFS.")
    st.divider()
    count = len(st.session_state.processes)
    st.metric("Active processes", count)
    st.caption("Priority convention: lower number = higher priority.")

cfg = {"quantum":int(quantum), "preemptive":preemptive, "aging":int(aging), "overhead":int(overhead), "mlfq_quanta":[int(q0),int(q1)], "mlfq_boost":int(boost)}

if page == "Overview":
    st.markdown("<div class='ss-eyebrow'>OPERATING SYSTEMS · CPU SCHEDULING</div>", unsafe_allow_html=True)
    st.title("Scheduling, made visible.")
    st.markdown("<p class='ss-subtitle'>Build process workloads, simulate classic CPU scheduling algorithms, and compare performance with interactive timelines and clear metrics.</p>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    procs = st.session_state.processes
    if procs:
        results = run_all(procs, cfg["quantum"], cfg["preemptive"], cfg["aging"], cfg["overhead"], False, cfg["mlfq_quanta"], cfg["mlfq_boost"])
        rows = [summary(r) for r in results]
        best_wait = min(rows, key=lambda x:x["Avg Waiting"])
        best_response = min(rows, key=lambda x:x["Avg Response"])
        cards = st.columns(4)
        cards[0].metric("Processes in workload", len(procs))
        cards[1].metric("Algorithms ready", len(results))
        cards[2].metric("Lowest avg. waiting", f"{best_wait['Avg Waiting']}", best_wait["Algorithm"])
        cards[3].metric("Best response time", f"{best_response['Avg Response']}", best_response["Algorithm"])
        st.markdown("<br>", unsafe_allow_html=True)
    else:
        st.info("Your workload is empty. Open Workload to add processes or load a preset.")
    left,right = st.columns([1.15, .85], gap="large")
    with left:
        st.markdown("<div class='ss-panel'><div class='ss-eyebrow'>YOUR WORKFLOW</div><h3>From workload to insight</h3><p><b>01 · Build</b><br>Enter processes manually, generate a workload, use a preset, or import a CSV.</p><p><b>02 · Simulate</b><br>Run FCFS, SJF, SRTF, Round Robin, Priority, or MLFQ and inspect the Gantt timeline.</p><p><b>03 · Compare</b><br>Run algorithms against the same workload and see which performs best for each metric.</p></div>", unsafe_allow_html=True)
    with right:
        st.markdown("<div class='ss-panel'><div class='ss-eyebrow'>BUILT FOR EXPLORATION</div><h3>Scheduling toolkit</h3><p>✓ Six scheduling strategies</p><p>✓ Interactive Gantt charts</p><p>✓ Waiting, turnaround and response metrics</p><p>✓ Context-switch overhead modelling</p><p>✓ Priority aging and starvation analysis</p><p>✓ Workload presets and CSV support</p></div>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    st.caption("All scheduling decisions and performance metrics are computed by the C engine. Python handles input, visualization and interpretation.")
elif page == "Workload":
    process_input.render()
elif page == "Simulate":
    dashboard.simulate_page(cfg)
elif page == "Algorithm Battle":
    dashboard.battle_page(cfg)
elif page == "Starvation & Aging":
    dashboard.starvation_page(cfg)
else:
    dashboard.learn_page()

st.markdown("<div class='ss-footer'>SMARTSCHED · CPU SCHEDULING & PERFORMANCE ANALYSIS · BAHRIA UNIVERSITY ISLAMABAD</div>", unsafe_allow_html=True)
