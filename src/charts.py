"""
charts.py  —  pure-SVG chart helpers, no JS library, no dependencies

Produces inline <svg>...</svg> strings ready to drop into HTML.
Designed for the FINANCIALS TREND card on the per-ticker detail page.
"""

from render_common import esc


def _fmt_b(v):
    """Compact magnitude formatter for axis labels."""
    if v is None:
        return "—"
    sign = "-" if v < 0 else ""
    a = abs(v)
    if a >= 1e12:
        return f"{sign}{a/1e12:.1f}T"
    if a >= 1e9:
        return f"{sign}{a/1e9:.1f}B"
    if a >= 1e6:
        return f"{sign}{a/1e6:.0f}M"
    if a >= 1e3:
        return f"{sign}{a/1e3:.0f}K"
    return f"{sign}{a:.0f}"


def bars(values, years, label, color, width=180, height=110):
    """One bar-chart panel: 4 bars + year labels + value labels."""
    clean = [(y, v) for y, v in zip(years, values) if v is not None]
    if not clean:
        return (f"<div class='chart-empty'>"
                f"<div class='chart-lbl'>{esc(label)}</div>"
                f"<div class='quiet'>no data</div></div>")

    vals = [v for _, v in clean]
    ymax = max(vals + [0])
    ymin = min(vals + [0])
    span = ymax - ymin or 1
    n = len(clean)

    pad_x, pad_y_top, pad_y_bot = 16, 18, 22
    avail_w = width - 2 * pad_x
    avail_h = height - pad_y_top - pad_y_bot
    bar_w = avail_w / n * 0.65
    gap = avail_w / n * 0.35

    # Zero line in SVG coordinates
    zero_y = pad_y_top + avail_h * (ymax / span)

    bars_svg = ""
    label_svg = ""
    for i, (yr, v) in enumerate(clean):
        x = pad_x + i * (bar_w + gap) + gap / 2
        bar_h = abs(v) / span * avail_h
        if v >= 0:
            y = zero_y - bar_h
        else:
            y = zero_y
        bars_svg += (f"<rect x='{x:.1f}' y='{y:.1f}' width='{bar_w:.1f}' "
                     f"height='{bar_h:.1f}' fill='{color}' rx='1'/>")
        # value label above (or below for negative)
        val_y = y - 4 if v >= 0 else y + bar_h + 11
        bars_svg += (f"<text x='{x + bar_w/2:.1f}' y='{val_y:.1f}' "
                     f"class='val'>{_fmt_b(v)}</text>")
        # year label at bottom
        label_svg += (f"<text x='{x + bar_w/2:.1f}' y='{height - 6}' "
                      f"class='yr'>{yr}</text>")

    zero_line = ""
    if ymin < 0:
        zero_line = (f"<line x1='{pad_x}' y1='{zero_y:.1f}' "
                     f"x2='{width - pad_x}' y2='{zero_y:.1f}' "
                     f"stroke='var(--line)' stroke-width='1' stroke-dasharray='2,2'/>")

    return f"""<svg viewBox='0 0 {width} {height}' class='chart' role='img' aria-label='{esc(label)}'>
  <text x='{width/2}' y='12' class='chart-title'>{esc(label)}</text>
  {zero_line}
  {bars_svg}
  {label_svg}
</svg>"""


def financials_strip(derived):
    """Three side-by-side bar charts: Revenue / Net Income / FCF."""
    if not derived:
        return "<p class='quiet'>Insufficient data to render charts.</p>"

    years = derived["years"]
    revenue_svg = bars(derived["revenue"], years, "REVENUE", "var(--blue)")
    ni_svg = bars(derived["net_income"], years, "NET INCOME", "var(--green)")
    fcf_svg = bars(derived["fcf"], years, "FREE CASH FLOW", "var(--orange)")

    return f"""<div class='chart-strip'>{revenue_svg}{ni_svg}{fcf_svg}</div>"""


CHART_CSS = """
.chart-strip{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:8px}
@media(max-width:760px){.chart-strip{grid-template-columns:1fr}}
.chart{width:100%;height:auto;background:var(--panel2);border-radius:6px;overflow:visible}
.chart-empty{background:var(--panel2);border-radius:6px;padding:30px 12px;text-align:center}
.chart-lbl{font-size:9px;letter-spacing:1px;color:var(--faint);margin-bottom:6px}
.chart .chart-title{font-size:9px;letter-spacing:1px;fill:var(--faint);text-anchor:middle}
.chart .val{font-size:9px;fill:var(--dim);text-anchor:middle;font-family:monospace}
.chart .yr{font-size:9px;fill:var(--faint);text-anchor:middle;font-family:monospace}
"""
