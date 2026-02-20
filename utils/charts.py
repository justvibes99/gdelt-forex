"""
Shared Plotly chart utilities.
"""

import plotly.graph_objects as go


def add_event_annotations(
    fig: go.Figure,
    events: list[dict],
    row: int = 1,
    opacity: float = 0.6,
) -> go.Figure:
    """
    Add vertical line annotations for macro events onto a Plotly figure.

    Uses add_shape + add_annotation instead of add_vline to avoid a Plotly
    bug where annotation_position fails to compute the midpoint of date strings.

    Args:
        fig:     Plotly figure (may have subplots)
        events:  List of event dicts from get_events_for_pair()
                 Each must have: date, label, color
        row:     Which subplot row the x-axis belongs to (1-indexed)
        opacity: Line opacity (0–1)

    Returns:
        The modified figure (in-place, also returned for chaining)
    """
    xref = "x" if row == 1 else f"x{row}"

    for event in events:
        x_val = str(event["date"])
        color = event.get("color", "#6b7280")
        label = event["label"]

        # Vertical dashed line spanning the full paper height
        fig.add_shape(
            type="line",
            x0=x_val,
            x1=x_val,
            y0=0,
            y1=1,
            xref=xref,
            yref="paper",
            line=dict(color=color, width=1, dash="dot"),
            opacity=opacity,
        )

        # Label rotated 90° at the top of the line
        fig.add_annotation(
            x=x_val,
            y=1.0,
            xref=xref,
            yref="paper",
            text=label,
            showarrow=False,
            font=dict(size=9, color=color),
            textangle=-90,
            xanchor="left",
            yanchor="top",
        )

    return fig
