"""Charts and winner logic for the Algorithm Battle page."""
from typing import List

import pandas as pd
import plotly.graph_objects as go

# True means lower is better, False means higher is better, None means
# the metric is descriptive rather than a direct competition metric.
METRICS = {
    "Avg Waiting": True,
    "Avg Turnaround": True,
    "Avg Response": True,
    "CPU Utilization %": False,
    "Throughput": False,
    "Context Switches": True,
    "Busy Time": None,
    "Idle Time": True,
}

GREEN = "#84CC16"
DARK_GREEN = "#3F6212"
MUTED = "#A8B5A0"
GRID = "#E5EDE0"


def best_algorithms(df: pd.DataFrame, metric: str) -> List[str]:
    """Return the algorithm(s) with the best value for a known metric."""
    if metric not in METRICS or METRICS[metric] is None or df.empty or metric not in df:
        return []
    values = pd.to_numeric(df[metric], errors="coerce").dropna()
    if values.empty:
        return []
    target = values.min() if METRICS[metric] else values.max()
    winners = df.loc[pd.to_numeric(df[metric], errors="coerce") == target, "Algorithm"].tolist()
    # An all-algorithm tie is not especially useful to display as a winner.
    return [] if len(winners) == len(values) else winners


def metric_bar(df: pd.DataFrame, metric: str) -> go.Figure:
    """Build a consistent, clearly labelled comparison chart."""
    winners = set(best_algorithms(df, metric))
    values = pd.to_numeric(df[metric], errors="coerce")
    colors = [GREEN if name in winners else MUTED for name in df["Algorithm"]]
    lower = METRICS.get(metric)
    hint = "lower is better" if lower is True else (
        "higher is better" if lower is False else "descriptive metric"
    )

    fig = go.Figure(go.Bar(
        x=df["Algorithm"],
        y=values,
        marker=dict(color=colors, line=dict(color="#FFFFFF", width=1)),
        text=["—" if pd.isna(v) else f"{v:g}" for v in values],
        textposition="outside",
        cliponaxis=False,
        hovertemplate="<b>%{x}</b><br>" + metric + ": %{y}<extra></extra>",
    ))
    max_value = float(values.max()) if values.notna().any() else 1.0
    fig.update_layout(
        title=dict(text=f"{metric} <span style='font-size:11px;color:#71806E'>· {hint}</span>", x=0),
        height=310,
        margin=dict(l=12, r=18, t=58, b=76),
        yaxis=dict(gridcolor=GRID, rangemode="tozero", title=None, zeroline=False),
        xaxis=dict(tickangle=-18, title=None),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans, sans-serif", color="#344234"),
        showlegend=False,
    )
    fig.update_yaxes(range=[0, max(max_value * 1.2, 1)])
    return fig
