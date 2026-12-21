"""Interactive Plotly Gantt chart built from real ScheduleResult segments."""
import plotly.graph_objects as go
from scheduler.common import CONTEXT_SWITCH, IDLE, ScheduleResult

# A repeatable palette keeps a process the same colour across all charts.
PALETTE = [
    "#84CC16", "#0F766E", "#65A30D", "#0891B2", "#A3A3A3", "#4D7C0F",
    "#14B8A6", "#64748B", "#A3E635", "#0D9488", "#78716C", "#3F6212",
]
IDLE_COLOR = "#EEF2EA"
CS_COLOR = "#F59E0B"
TEXT_COLOR = "#263326"
GRID_COLOR = "#E7EDE3"


def color_map(pids):
    return {pid: PALETTE[i % len(PALETTE)] for i, pid in enumerate(pids)}


def gantt_figure(result: ScheduleResult, per_process_rows: bool = False) -> go.Figure:
    """Build a timeline from scheduler segments without changing scheduling data."""
    pids = [p.pid for p in result.processes]
    colors = color_map(pids)
    fig = go.Figure()
    shown = set()

    for seg in result.segments:
        if seg.pid == IDLE:
            color, name, label = IDLE_COLOR, "Idle", "Idle"
        elif seg.pid == CONTEXT_SWITCH:
            color, name, label = CS_COLOR, "Context switch", "CS"
        else:
            color, name, label = colors[seg.pid], seg.pid, seg.pid

        if per_process_rows:
            row = "Idle" if seg.pid == IDLE else "Switch" if seg.pid == CONTEXT_SWITCH else seg.pid
        else:
            row = "CPU"

        # Keep short segments legible: their label remains available in the hover card.
        inside_label = label if seg.duration >= 2 else ""
        fig.add_trace(go.Bar(
            x=[seg.duration],
            base=[seg.start],
            y=[row],
            orientation="h",
            marker=dict(color=color, line=dict(color="#FFFFFF", width=1.2)),
            name=name,
            legendgroup=name,
            showlegend=name not in shown,
            text=inside_label,
            textposition="inside",
            insidetextanchor="middle",
            textfont=dict(color=TEXT_COLOR, size=12),
            customdata=[[seg.start, seg.end, seg.duration]],
            hovertemplate=(
                f"<b>{label}</b><br>Start: %{{customdata[0]}}"
                "<br>End: %{customdata[1]}<br>Duration: %{customdata[2]}"
                "<extra></extra>"
            ),
        ))
        shown.add(name)

    total = max((segment.end for segment in result.segments), default=0)
    boundaries = sorted({0, *(s.start for s in result.segments), *(s.end for s in result.segments)})
    if len(boundaries) > 36:
        step = max(1, total // 18)
        boundaries = list(range(0, total + 1, step))
        if total not in boundaries:
            boundaries.append(total)

    if per_process_rows:
        desired_order = pids + ["Idle", "Switch"]
        used_rows = {trace.y[0] for trace in fig.data}
        categories = [row for row in desired_order if row in used_rows]
        height = max(220, 100 + 42 * len(categories))
    else:
        categories = ["CPU"]
        height = 210

    fig.update_layout(
        barmode="overlay",
        bargap=0.32,
        height=height,
        margin=dict(l=18, r=18, t=42, b=42),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        xaxis=dict(
            title=dict(text="Time units", font=dict(size=12)),
            tickmode="array",
            tickvals=boundaries,
            range=[0, max(total, 1)],
            showgrid=True,
            gridcolor=GRID_COLOR,
            zeroline=False,
            fixedrange=False,
        ),
        yaxis=dict(
            categoryorder="array",
            categoryarray=categories[::-1],
            title=None,
            showgrid=False,
            automargin=True,
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None),
        font=dict(family="DM Sans, sans-serif", color="#344234", size=12),
        hoverlabel=dict(bgcolor="#FFFFFF", font_color="#1F2937", bordercolor=GRID_COLOR),
    )
    return fig
