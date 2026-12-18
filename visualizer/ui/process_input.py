"""Workload page: manual entry, table editing, presets, random generation, CSV import/export."""
import pandas as pd
import streamlit as st
from utils.validation import REQUIRED_COLUMNS, processes_to_df, validate_workload
from utils.workload_generator import PRESETS, preset, random_workload


def init_state():
    if "editor_base" not in st.session_state:
        st.session_state.editor_base = processes_to_df(preset("Classic textbook (5 processes)"))
        st.session_state.editor_version = 0
        st.session_state.processes = preset("Classic textbook (5 processes)")
        st.session_state.workload_errors = []


def set_workload(df: pd.DataFrame, message: str = ""):
    """Replace the whole workload (used by presets, random, CSV, add, delete, reset)."""
    st.session_state.editor_base = df.reset_index(drop=True)
    st.session_state.editor_version += 1
    procs, errors = validate_workload(df)
    st.session_state.processes = procs
    st.session_state.workload_errors = errors
    if message:
        st.session_state.flash = message


def current_df() -> pd.DataFrame:
    return processes_to_df(st.session_state.processes) if st.session_state.processes \
        else st.session_state.editor_base


def render():
    st.header("📋 Process Workload")
    st.caption("Priority convention: **lower number = higher priority**. Times are whole time units.")
    if msg := st.session_state.pop("flash", None):
        st.success(msg)

    tab_table, tab_add, tab_random, tab_presets, tab_csv = st.tabs(
        ["Edit table", "Add process", "Random workload", "Presets", "CSV import / export"])

    with tab_table:
        st.write("Double-click a cell to edit it, type the new value and press **Enter**. Use the **+** row "
                 "at the bottom to add, or tick rows on the left and press the trash icon to delete.")
        edited = st.data_editor(
            st.session_state.editor_base, key=f"editor_{st.session_state.editor_version}",
            num_rows="dynamic", width="stretch", hide_index=True,
            column_config={
                "PID": st.column_config.TextColumn("PID", help="Unique process name, e.g. P1", required=True),
                # No min/max here on purpose: any value can be typed, and the validator
                # below explains what is wrong (e.g. Burst = 0) instead of silently refusing it.
                "Arrival": st.column_config.NumberColumn("Arrival", help="Arrival time (≥ 0)"),
                "Burst": st.column_config.NumberColumn("Burst", help="CPU burst (≥ 1)"),
                "Priority": st.column_config.NumberColumn("Priority", help="Lower number = higher priority"),
            })
        procs, errors = validate_workload(edited)
        st.session_state.processes = procs
        st.session_state.workload_errors = errors
        if errors:
            st.error("Fix these problems before simulating:\n\n" + "\n".join(f"- {e}" for e in errors[:10]))
        else:
            st.success(f"✔ Valid workload: {len(procs)} process(es). It is used on every page.")
        c1, c2 = st.columns(2)
        if c1.button("🗑 Clear all processes", width="stretch"):
            set_workload(pd.DataFrame(columns=REQUIRED_COLUMNS), "Workload cleared.")
            st.rerun()
        if c2.button("↺ Reset to default example", width="stretch"):
            set_workload(processes_to_df(preset("Classic textbook (5 processes)")), "Workload reset.")
            st.rerun()

    with tab_add:
        with st.form("add_form", clear_on_submit=True):
            c1, c2, c3, c4 = st.columns(4)
            base = st.session_state.editor_base
            pid = c1.text_input("PID", value=f"P{len(base) + 1}")
            arr = c2.number_input("Arrival", min_value=0, value=0, step=1)
            bur = c3.number_input("Burst", min_value=1, value=3, step=1)
            pri = c4.number_input("Priority", min_value=0, value=1, step=1)
            if st.form_submit_button("➕ Add process", type="primary"):
                new = pd.concat([current_df(), pd.DataFrame([[pid.strip(), arr, bur, pri]],
                                                            columns=REQUIRED_COLUMNS)], ignore_index=True)
                _, errs = validate_workload(new)
                if errs:
                    st.error(errs[0])
                else:
                    set_workload(new, f"Added {pid}.")
                    st.rerun()

    with tab_random:
        c1, c2 = st.columns(2)
        n = c1.number_input("Number of processes", 1, 100, 6)
        seed_txt = c2.text_input("Seed (optional – same seed gives same workload)", "")
        a = st.slider("Arrival time range", 0, 100, (0, 10))
        b = st.slider("Burst time range", 1, 50, (1, 10))
        p = st.slider("Priority range", 0, 20, (1, 5))
        if st.button("🎲 Generate", type="primary"):
            seed = int(seed_txt) if seed_txt.strip().lstrip("-").isdigit() else None
            set_workload(processes_to_df(random_workload(int(n), a, b, p, seed)),
                         f"Generated {n} random processes.")
            st.rerun()

    with tab_presets:
        for name, info in PRESETS.items():
            c1, c2 = st.columns([4, 1])
            c1.markdown(f"**{name}** — {info['description']}")
            if c2.button("Load", key=f"preset_{name}", width="stretch"):
                set_workload(processes_to_df(preset(name)), f"Loaded preset: {name}")
                st.rerun()

    with tab_csv:
        st.write("CSV must have columns: `PID, Arrival, Burst, Priority` (header names are case-insensitive).")
        up = st.file_uploader("Import CSV", type=["csv"])
        if up is not None and st.button("Load this CSV", type="primary"):
            try:
                df = pd.read_csv(up)
                df.columns = [c.strip().capitalize() if c.strip().lower() != "pid" else "PID" for c in df.columns]
                _, errs = validate_workload(df)
                if errs:
                    st.error("CSV rejected:\n\n" + "\n".join(f"- {e}" for e in errs[:10]))
                else:
                    set_workload(df[REQUIRED_COLUMNS], f"Imported {len(df)} processes from CSV.")
                    st.rerun()
            except Exception as exc:          # malformed file
                st.error(f"Could not read the CSV file: {exc}")
        st.download_button("⬇ Export current workload as CSV", current_df().to_csv(index=False),
                           "smartsched_workload.csv", "text/csv",
                           disabled=not st.session_state.processes)
