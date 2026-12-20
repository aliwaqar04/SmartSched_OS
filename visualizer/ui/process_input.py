"""Workload workspace: edit, add, generate, load presets, and exchange CSV data."""
import pandas as pd
import streamlit as st

from utils.validation import REQUIRED_COLUMNS, processes_to_df, validate_workload
from utils.workload_generator import PRESETS, preset, random_workload


def init_state():
    if "editor_base" not in st.session_state:
        initial = preset("Classic textbook (5 processes)")
        st.session_state.editor_base = processes_to_df(initial)
        st.session_state.editor_version = 0
        st.session_state.processes = initial
        st.session_state.workload_errors = []


def set_workload(df: pd.DataFrame, message: str = ""):
    """Replace the workload and keep the editor and simulator state in sync."""
    st.session_state.editor_base = df.reset_index(drop=True)
    st.session_state.editor_version += 1
    procs, errors = validate_workload(df)
    st.session_state.processes = procs
    st.session_state.workload_errors = errors
    if message:
        st.session_state.flash = message


def current_df() -> pd.DataFrame:
    if st.session_state.processes:
        return processes_to_df(st.session_state.processes)
    return st.session_state.editor_base


def _section_heading(kicker: str, title: str, description: str):
    st.markdown(
        f"<div class='ss-eyebrow'>{kicker}</div><h1 style='margin-bottom:.25rem'>{title}</h1>"
        f"<p class='ss-subtitle'>{description}</p>",
        unsafe_allow_html=True,
    )


def render():
    _section_heading(
        "WORKSPACE / INPUT",
        "Build your workload",
        "Create a process set once and use the same workload across every scheduling algorithm.",
    )
    st.markdown("<br>", unsafe_allow_html=True)

    if msg := st.session_state.pop("flash", None):
        st.success(msg)

    data = current_df()
    valid_count = len(st.session_state.processes)
    total_burst = int(data["Burst"].sum()) if not data.empty and "Burst" in data else 0
    avg_burst = (total_burst / valid_count) if valid_count else 0
    c = st.columns(4)
    c[0].metric("Processes", valid_count)
    c[1].metric("Total CPU burst", total_burst)
    c[2].metric("Average burst", f"{avg_burst:.1f}")
    c[3].metric("Workload status", "Ready" if valid_count and not st.session_state.workload_errors else "Needs input")

    if st.session_state.workload_errors:
        with st.container(border=True):
            st.error("The workload needs attention before it can be simulated.")
            for error in st.session_state.workload_errors[:8]:
                st.markdown(f"- {error}")
    else:
        st.caption("✓ Workload is valid and available on the Simulate, Algorithm Battle, and Starvation pages.")

    st.markdown("### Manage processes")
    tabs = st.tabs(["✎ Edit table", "＋ Add process", "⚙ Generate", "▤ Presets", "⇅ CSV"])

    with tabs[0]:
        st.markdown("**Edit your process list**")
        st.caption("Double-click a cell to edit. Use the empty row to add a process, or the row selector to delete one.")
        edited = st.data_editor(
            st.session_state.editor_base,
            key=f"editor_{st.session_state.editor_version}",
            num_rows="dynamic",
            width="stretch",
            hide_index=True,
            column_config={
                "PID": st.column_config.TextColumn("Process ID", help="Unique ID, e.g. P1", required=True),
                "Arrival": st.column_config.NumberColumn("Arrival time", help="Must be a whole number ≥ 0", format="%d"),
                "Burst": st.column_config.NumberColumn("CPU burst", help="Must be a whole number ≥ 1", format="%d"),
                "Priority": st.column_config.NumberColumn("Priority", help="Lower number means higher priority", format="%d"),
            },
        )
        procs, errors = validate_workload(edited)
        st.session_state.processes = procs
        st.session_state.workload_errors = errors
        if errors:
            st.error("Please correct the following: " + " · ".join(errors[:5]))
        else:
            st.success(f"{len(procs)} process(es) ready for simulation.")
        left, right = st.columns(2)
        if left.button("Clear workload", use_container_width=True):
            set_workload(pd.DataFrame(columns=REQUIRED_COLUMNS), "Workload cleared.")
            st.rerun()
        if right.button("Restore example", use_container_width=True):
            set_workload(processes_to_df(preset("Classic textbook (5 processes)")), "Classic example restored.")
            st.rerun()

    with tabs[1]:
        st.markdown("**Add a process**")
        st.caption("All values are whole time units. Process IDs must be unique.")
        with st.form("add_form_stage2", clear_on_submit=True):
            base = current_df()
            a, b = st.columns(2)
            pid = a.text_input("Process ID", value=f"P{len(base) + 1}")
            arrival = b.number_input("Arrival time", min_value=0, value=0, step=1)
            c, d = st.columns(2)
            burst = c.number_input("CPU burst", min_value=1, value=3, step=1)
            priority = d.number_input("Priority", min_value=0, value=1, step=1)
            submitted = st.form_submit_button("Add process", type="primary", use_container_width=True)
        if submitted:
            new_df = pd.concat(
                [current_df(), pd.DataFrame([[pid.strip(), arrival, burst, priority]], columns=REQUIRED_COLUMNS)],
                ignore_index=True,
            )
            _, errors = validate_workload(new_df)
            if errors:
                st.error(errors[0])
            else:
                set_workload(new_df, f"Added {pid.strip()} to the workload.")
                st.rerun()

    with tabs[2]:
        st.markdown("**Generate a random workload**")
        st.caption("Use a seed to reproduce the exact same generated process set later.")
        a, b = st.columns(2)
        count = a.number_input("Number of processes", min_value=1, max_value=100, value=6, step=1)
        seed_text = b.text_input("Random seed (optional)", placeholder="e.g. 42")
        arrival_range = st.slider("Arrival time range", 0, 100, (0, 10))
        burst_range = st.slider("CPU burst range", 1, 50, (1, 10))
        priority_range = st.slider("Priority range", 0, 20, (1, 5))
        if st.button("Generate workload", type="primary", use_container_width=True):
            seed = int(seed_text) if seed_text.strip().lstrip("-").isdigit() else None
            try:
                generated = random_workload(int(count), arrival_range, burst_range, priority_range, seed)
                set_workload(processes_to_df(generated), f"Generated {count} processes.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    with tabs[3]:
        st.markdown("**Start with a ready-made example**")
        for name, info in PRESETS.items():
            with st.container(border=True):
                left, right = st.columns([4, 1])
                left.markdown(f"**{name}**")
                left.caption(info["description"])
                if right.button("Load", key=f"preset_stage2_{name}", use_container_width=True):
                    set_workload(processes_to_df(preset(name)), f"Loaded preset: {name}")
                    st.rerun()

    with tabs[4]:
        st.markdown("**Import or export a workload**")
        st.caption("CSV header must contain PID, Arrival, Burst, and Priority. Header matching is case-insensitive.")
        upload = st.file_uploader("Choose a CSV file", type=["csv"], key="workload_csv_stage2")
        if upload is not None and st.button("Import workload", type="primary"):
            try:
                frame = pd.read_csv(upload)
                normalized = {str(col).strip().lower(): col for col in frame.columns}
                missing = [col for col in REQUIRED_COLUMNS if col.lower() not in normalized]
                if missing:
                    st.error("Missing CSV column(s): " + ", ".join(missing))
                else:
                    frame = frame[[normalized[col.lower()] for col in REQUIRED_COLUMNS]].copy()
                    frame.columns = REQUIRED_COLUMNS
                    _, errors = validate_workload(frame)
                    if errors:
                        st.error("CSV was not imported: " + " · ".join(errors[:5]))
                    else:
                        set_workload(frame, f"Imported {len(frame)} processes from CSV.")
                        st.rerun()
            except Exception as exc:
                st.error(f"Could not read the CSV file: {exc}")
        export_df = current_df()
        st.download_button(
            "Download current workload (.csv)",
            export_df.to_csv(index=False),
            file_name="smartsched_workload.csv",
            mime="text/csv",
            disabled=not st.session_state.processes,
            use_container_width=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        "<div class='ss-panel'><div class='ss-eyebrow'>INPUT RULES</div>"
        "<b>Arrival ≥ 0</b> &nbsp; · &nbsp; <b>Burst ≥ 1</b> &nbsp; · &nbsp; "
        "<b>Priority ≥ 0</b><br><span style='color:#667366'>Use a unique process ID. A lower priority value means a higher scheduling priority.</span></div>",
        unsafe_allow_html=True,
    )
