"""
ui_components.py
----------------
Small reusable pieces of user interface: HTML cards, badges, icons and Plotly charts.
"""

from html import escape

import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def html_block(markup):
    """Render HTML in Streamlit. Leading spaces / blank lines are removed so Markdown
    does not mistake the HTML for a code block."""
    lines = [ln.strip() for ln in markup.strip().splitlines() if ln.strip()]
    st.markdown("\n".join(lines), unsafe_allow_html=True)


def show_chart(fig):
    """Display a Plotly chart (works on old and new Streamlit versions)."""
    cfg = {"displayModeBar": False}
    try:
        st.plotly_chart(fig, width="stretch", config=cfg)
    except TypeError:   # older Streamlit versions
        st.plotly_chart(fig, use_container_width=True, config=cfg)


_ICONS = {  # simple outline icons (24x24)
    "logo": '<path d="M12 2 4 6v6c0 5 3.4 8.4 8 10 4.6-1.6 8-5 8-10V6l-8-4z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
    "upload": '<path d="M12 16V4m0 0-4 4m4-4 4 4"/><path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    "brain": '<path d="M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 6 1V4a3 3 0 0 0-3 0z"/><path d="M15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-6 1"/>',
    "chart": '<path d="M4 20V10m6 10V4m6 16v-7m4 7H2"/>',
    "file": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
    "shield": '<path d="M12 2 4 6v6c0 5 3.4 8.4 8 10 4.6-1.6 8-5 8-10V6l-8-4z"/>',
    "layers": '<path d="m12 3 9 5-9 5-9-5 9-5z"/><path d="m3 13 9 5 9-5"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>',
    "route": '<circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M8 19h7a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h7"/>',
    "list": '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
}


def icon(name, size=22):
    """Return an inline SVG icon inside a rounded gradient box."""
    return (f'<span class="sh-icon"><svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="#9CC0FF" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{_ICONS[name]}</svg></span>')


def logo_svg(size=24):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{_ICONS["logo"]}</svg>')


def badge(text, kind="neutral"):
    return f'<span class="sh-badge {kind}">{escape(str(text))}</span>'


def badges(items, kind="neutral", empty="None"):
    if not items:
        return f'<span class="sh-badge neutral">{escape(empty)}</span>'
    return "".join(badge(i, kind) for i in items)


def card(icon_name, title, body_html):
    return f'<div class="sh-card">{icon(icon_name)}<h4>{escape(title)}</h4><p>{body_html}</p></div>'


def page_title(title, subtitle):
    html_block(f'<div class="sh-page-title"><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>')


def metric_grid(items):
    """items: list of (value, label, colour_or_None)"""
    cells = ""
    for value, label, color in items:
        style = f' style="color:{color}"' if color else ""
        cells += f'<div class="sh-metric"><div class="v"{style}>{escape(str(value))}</div><div class="l">{escape(label)}</div></div>'
    html_block(f'<div class="sh-metrics">{cells}</div>')


def pipeline(steps):
    """steps: list of (title, description)"""
    parts = ""
    for i, (t, d) in enumerate(steps, 1):
        parts += f'<div class="sh-step"><div class="n">{i}</div><div class="t">{escape(t)}</div><div class="d">{escape(d)}</div></div>'
    html_block(f'<div class="sh-flow">{parts}</div>')


def footer():
    html_block("""
    <div class="sh-footer">
    <b>SmartHire</b> &middot; Smarter Screening. Better Opportunities.<br>
    Manav Rachna University &middot; Artificial Intelligence Mini Project<br>
    Educational rule-based expert system &mdash; not an automated hiring or rejection tool.
    </div>""")


def rule_card(rule):
    cls = "fired" if rule["fired"] else "idle"
    status = badge("Fired", "ok") if rule["fired"] else badge("Not triggered", "neutral")
    html_block(f"""
    <div class="sh-rule {cls}">
    <div class="h">{escape(rule['id'])} &middot; {escape(rule['name'])} {status}</div>
    <div class="c"><b>IF</b> {escape(rule['if'])}<br><b>THEN</b> {escape(rule['then'])}</div>
    <div class="r">&rarr; {escape(rule['detail'])}</div>
    </div>""")


# ---------------------------------------------------------------------------
# Plotly charts (dark theme, transparent background)
# ---------------------------------------------------------------------------
_FONT = dict(family="Inter, Segoe UI, sans-serif", color="#E8ECF8")
GREEN, AMBER, RED, BLUE, VIOLET = "#22C55E", "#F59E0B", "#EF4444", "#4F8CFF", "#8B5CF6"


def _base_layout(fig, height):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=_FONT,
                      height=height, margin=dict(l=10, r=10, t=40, b=10))
    return fig


def gauge_chart(score, color):
    """Large circular-style match score gauge."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=score, number={"suffix": "%", "font": {"size": 54, "color": "#FFFFFF"}, "valueformat": ".1f"},
        gauge={"axis": {"range": [0, 100], "tickcolor": "#6B7694", "tickwidth": 1},
               "bar": {"color": color, "thickness": 0.3}, "bgcolor": "rgba(255,255,255,0.05)", "borderwidth": 0,
               "steps": [{"range": [0, 40], "color": "rgba(239,68,68,0.16)"}, {"range": [40, 60], "color": "rgba(245,158,11,0.16)"},
                         {"range": [60, 80], "color": "rgba(79,140,255,0.16)"}, {"range": [80, 100], "color": "rgba(34,197,94,0.16)"}]}))
    return _base_layout(fig, 290)


def comparison_chart(wm):
    """Grouped bars: matched vs missing skills for required and preferred groups."""
    groups = ["Required skills"] + (["Preferred skills"] if wm.job["preferred"] else [])
    matched = [len(wm.matched_required)] + ([len(wm.matched_preferred)] if wm.job["preferred"] else [])
    missing = [len(wm.missing_required)] + ([len(wm.missing_preferred)] if wm.job["preferred"] else [])
    fig = go.Figure()
    fig.add_bar(name="Matched", x=groups, y=matched, marker_color=GREEN, text=matched, textposition="auto")
    fig.add_bar(name="Missing", x=groups, y=missing, marker_color=[RED] + [AMBER] * (len(groups) - 1), text=missing, textposition="auto")
    fig.update_layout(barmode="group", title=dict(text="Skill comparison", font=dict(size=15)),
                      legend=dict(orientation="h", y=1.15, x=1, xanchor="right"), bargap=0.35)
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.07)", dtick=1, rangemode="tozero")
    return _base_layout(fig, 300)


def skill_status_chart(wm):
    """One horizontal bar per job skill: green = matched, red = missing required, amber = missing preferred."""
    rows = [(s, "Required", s in wm.matched_required) for s in wm.job["required"]]
    rows += [(s, "Preferred", s in wm.matched_preferred) for s in wm.job["preferred"]]
    rows.reverse()
    names = [f"{s} ({kind[0]})" for s, kind, _ in rows]
    colors = [GREEN if ok else (RED if kind == "Required" else AMBER) for _, kind, ok in rows]
    labels = ["Matched" if ok else "Missing" for _, _, ok in rows]
    fig = go.Figure(go.Bar(x=[1] * len(rows), y=names, orientation="h", marker_color=colors, text=labels,
                           textposition="inside", hovertemplate="%{y}: %{text}<extra></extra>"))
    fig.update_layout(title=dict(text="Skill-by-skill status  (R = required, P = preferred)", font=dict(size=15)))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(tickfont=dict(size=12))
    return _base_layout(fig, max(300, 30 * len(rows) + 90))


def category_donut(groups):
    """Donut chart of detected skills per category. groups = {category: [skills]}"""
    labels = list(groups.keys())
    values = [len(v) for v in groups.values()]
    palette = [BLUE, VIOLET, GREEN, AMBER, "#06B6D4", "#EC4899", "#14B8A6", "#F97316", "#A3E635"]
    fig = go.Figure(go.Pie(labels=labels, values=values, hole=0.62, marker=dict(colors=palette[:len(labels)]),
                           textinfo="value", hovertemplate="%{label}: %{value} skill(s)<extra></extra>"))
    fig.update_layout(title=dict(text="Detected skills by category", font=dict(size=15)),
                      legend=dict(font=dict(size=11)))
    return _base_layout(fig, 320)


def alt_roles_chart(roles):
    """Horizontal bars of alternative roles. roles = [(name, score, label)]"""
    roles = list(reversed(roles))
    fig = go.Figure(go.Bar(x=[r[1] for r in roles], y=[r[0] for r in roles], orientation="h",
                           marker_color=BLUE, text=[f"{r[1]:.0f}%" for r in roles], textposition="auto"))
    fig.update_layout(title=dict(text="Alternative roles for your skills", font=dict(size=15)))
    fig.update_xaxes(range=[0, 100], gridcolor="rgba(255,255,255,0.07)")
    return _base_layout(fig, 240)
