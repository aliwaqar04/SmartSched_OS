"""Interactive Plotly Gantt chart built from real ScheduleResult segments."""
import plotly.graph_objects as go
from scheduler.common import CONTEXT_SWITCH, IDLE, ScheduleResult

PALETTE = ["#4C9BE8", "#F2A541", "#5CC08A", "#E5626B", "#A57BE0", "#3EC5C9", "#E07BB5",
           "#B6C24A", "#E8875A", "#7C8FE8", "#56B4A0", "#D9A3E6"]
IDLE_COLOR = "#3A3F4B"
CS_COLOR = "#8A6D3B"


def color_map(pids):
    return {pid: PALETTE[i % len(PALETTE)] for i, pid in enumerate(pids)}


def gantt_figure(result: ScheduleResult, per_process_rows: bool = False) -> go.Figure:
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
            row = seg.pid if seg.pid not in (IDLE, CONTEXT_SWITCH) else ("Idle" if seg.pid == IDLE else "Switch")
        else:
            row = "CPU"
        fig.add_trace(go.Bar(
            x=[seg.duration], base=[seg.start], y=[row], orientation="h",
            marker=dict(color=color, line=dict(color="#0E1117", width=1.5),
                        pattern=dict(shape="/" if seg.pid in (IDLE, CONTEXT_SWITCH) else "")),
            name=name, legendgroup=name, showlegend=name not in shown,
            text=label if seg.duration > 0 else "", textposition="inside",
            insidetextanchor="middle", textfont=dict(color="white", size=13),
            customdata=[[seg.start, seg.end, seg.duration]],
            hovertemplate=(f"<b>{label}</b><br>Start: %{{customdata[0]}}<br>End: %{{customdata[1]}}"
                           "<br>Duration: %{customdata[2]}<extra></extra>"),
        ))
        shown.add(name)

    total = max((s.end for s in result.segments), default=0)
    # tick at every segment boundary (like a textbook Gantt chart), thinned if crowded
    ticks = sorted({0, *(s.start for s in result.segments), *(s.end for s in result.segments)})
    if len(ticks) > 40:
        step = max(1, total // 20)
        ticks = list(range(0, total + 1, step))
    if per_process_rows:
        order = [p for p in pids] + ["Idle", "Switch"]
        used = {t.y[0] for t in fig.data}
        categories = [r for r in order if r in used]
    else:
        categories = ["CPU"]
    fig.update_layout(
        barmode="overlay", bargap=0.25,
        height=170 if not per_process_rows else 90 + 38 * len(categories),
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(title="Time", tickmode="array", tickvals=ticks, range=[0, max(total, 1)],
                   showgrid=True, gridcolor="rgba(255,255,255,0.08)", zeroline=False),
        yaxis=dict(categoryorder="array", categoryarray=categories[::-1], title=None),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor="#1E2230"),
    )
    return fig
