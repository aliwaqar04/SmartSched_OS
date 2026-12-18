"""Charts and winner logic for the Algorithm Battle."""
from typing import Dict, List
import pandas as pd
import plotly.graph_objects as go

# metric -> True if lower is better
METRICS = {
    "Avg Waiting": True,
    "Avg Turnaround": True,
    "Avg Response": True,
    "CPU Utilization %": False,
    "Throughput": False,
    "Context Switches": True,
    "Busy Time": None,       # identical for every algorithm (no ranking)
    "Idle Time": True,
}


def best_algorithms(df: pd.DataFrame, metric: str) -> List[str]:
    lower = METRICS[metric]
    if lower is None:
        return []
    target = df[metric].min() if lower else df[metric].max()
    winners = df.loc[df[metric] == target, "Algorithm"].tolist()
    return [] if len(winners) == len(df) else winners      # all tied -> no winner


def metric_bar(df: pd.DataFrame, metric: str) -> go.Figure:
    winners = set(best_algorithms(df, metric))
    colors = ["#5CC08A" if a in winners else "#4C9BE8" for a in df["Algorithm"]]
    fig = go.Figure(go.Bar(
        x=df["Algorithm"], y=df[metric], marker_color=colors,
        text=[f"{v:g}" for v in df[metric]], textposition="outside",
        hovertemplate="%{x}<br>" + metric + ": %{y}<extra></extra>",
    ))
    lower = METRICS[metric]
    hint = "lower is better" if lower else ("higher is better" if lower is False else "same for all")
    fig.update_layout(
        title=dict(text=f"{metric} <span style='font-size:12px;color:#9AA0AA'>({hint})</span>", x=0),
        height=320, margin=dict(l=10, r=10, t=50, b=10),
        yaxis=dict(gridcolor="rgba(255,255,255,0.08)", rangemode="tozero"),
        xaxis=dict(tickangle=-20), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_yaxes(range=[0, (df[metric].max() or 1) * 1.2])
    return fig
