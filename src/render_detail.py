"""
render_detail.py  —  STEP 4b: per-ticker deep-dive page

Sections:
  - Header: name, ticker, price, day move, key stats
  - Bull/Bear Claude frame (the headline differentiator)
  - News digest from Claude
  - Valuation flags
  - Key stats grid (PE, PB, margin, ROE, etc.)
  - Recent headlines list
  - Business summary
"""

from render_common import HEAD_CSS, fmt_money_compact, fmt_pct, color, esc
from charts import financials_strip, CHART_CSS


def _stat(label, value, value_color="var(--ink)"):
    if value in (None, "—"):
        return f"<div class='stat'><div class='lbl'>{esc(label)}</div><div class='val faint'>—</div></div>"
    return f"<div class='stat'><div class='lbl'>{esc(label)}</div><div class='val' style='color:{value_color}'>{esc(value)}</div></div>"


def _bull_bear_html(text):
    if not text or text.startswith("("):
        return f"<p class='quiet'>{esc(text or '(no analysis)')}</p>"
    # Convert simple **bold** markers (Claude uses them in the prompt format)
    parts = text.split("**")
    out = ""
    for i, p in enumerate(parts):
        if i % 2 == 1:
            out += f"<b>{esc(p)}</b>"
        else:
            out += esc(p)
    return f"<p>{out}</p>"


def _flag_chip(f):
    return f"<span class='flag {f['kind']}'>{esc(f['label'])}</span>"


def _news_list(news):
    if not news:
        return "<p class='quiet'>No recent headlines.</p>"
    items = ""
    for n in news[:8]:
        title = esc(n.get("title", ""))
        pub = esc(n.get("publisher", ""))
        link = n.get("link") or "#"
        link_esc = esc(link)
        if link and link != "#":
            items += f"<li><a href='{link_esc}' target='_blank' rel='noopener'>{title}</a> <span class='faint'>· {pub}</span></li>"
        else:
            items += f"<li>{title} <span class='faint'>· {pub}</span></li>"
    return f"<ul class='news'>{items}</ul>"


def _buffett_card(buffett, derived):
    """The Buffett-style read: 4 structured sub-sections + the prose take."""
    if not buffett:
        return ""

    def block(title, key, klass=""):
        body = buffett.get(key, "")
        if not body or body.startswith("("):
            body_html = f"<p class='quiet'>{esc(body or '(no analysis)')}</p>"
        else:
            paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
            body_html = "".join(f"<p>{esc(p)}</p>" for p in paragraphs) or f"<p>{esc(body)}</p>"
        return f"<div class='bf-block {klass}'><div class='bf-lbl'>{title}</div>{body_html}</div>"

    score_html = ""
    if derived and derived.get("score") is not None:
        s = derived["score"]
        klass = "score-good" if s >= 7 else ("score-ok" if s >= 4 else "score-weak")
        notes = " · ".join(derived.get("score_notes", []))
        score_html = (f"<div class='bf-score {klass}'>"
                      f"<div class='bf-score-num'>{s}/10</div>"
                      f"<div class='bf-score-notes'>{esc(notes) or 'no positive signals'}</div>"
                      f"</div>")

    return f"""<div class="card feature buffett-card">
      <h2>BUFFETT-STYLE READ</h2>
      {score_html}
      <div class="bf-grid">
        {block("MOAT", "MOAT")}
        {block("CAPITAL ALLOCATION", "CAPITAL ALLOCATION")}
        {block("RED FLAGS", "RED FLAGS")}
      </div>
      {block("BUFFETT'S TAKE", "BUFFETT'S TAKE", "bf-take")}
    </div>"""


def _financials_card(derived):
    if not derived:
        return ("<div class='card'><h2>FINANCIALS TREND</h2>"
                "<p class='quiet'>Insufficient financial data — likely an ETF or sparse coverage.</p></div>")

    def ratio_stat(label, val, unit=""):
        if val is None:
            return _stat(label, None)
        return _stat(label, f"{val:.1f}{unit}")

    return f"""<div class="card">
      <h2>FINANCIALS TREND (4y)</h2>
      {financials_strip(derived)}
      <div class="stats" style="margin-top:14px">
        {ratio_stat("ROE avg", derived.get("avg_roe"), "%")}
        {ratio_stat("Net margin avg", derived.get("avg_net_margin"), "%")}
        {ratio_stat("Gross margin avg", derived.get("avg_gross_margin"), "%")}
        {ratio_stat("FCF / NI avg", derived.get("avg_fcf_to_ni"))}
        {ratio_stat("Capex / NI avg", derived.get("avg_capex_to_ni"))}
        {ratio_stat("Debt / Equity (latest)", derived.get("last_debt_to_eq"))}
        {_stat("Revenue CAGR", f"{derived['revenue_cagr']*100:.1f}%" if derived.get("revenue_cagr") is not None else None)}
        {_stat("EPS CAGR", f"{derived['eps_cagr']*100:.1f}%" if derived.get("eps_cagr") is not None else None)}
      </div>
    </div>"""


def render(card, news, insights, cfg, generated_at, derived=None, buffett=None):
    flag_html = "".join(_flag_chip(f) for f in card["flags"]) or "<span class='faint'>none triggered</span>"

    bull_bear_html = _bull_bear_html(insights.get("bull_bear", ""))
    news_text = insights.get("news", "")
    news_summary_html = (f"<p>{esc(news_text)}</p>" if news_text and not news_text.startswith("(")
                        else f"<p class='quiet'>{esc(news_text or '(no summary)')}</p>")

    financials_card_html = _financials_card(derived)
    buffett_card_html = _buffett_card(buffett, derived)

    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(card['ticker'])} — {esc(card['name'])}</title>
<style>{HEAD_CSS}
.back{{display:inline-block;margin-bottom:8px;color:var(--faint);font-size:11px}}
.hero{{display:flex;justify-content:space-between;align-items:flex-end;gap:20px;flex-wrap:wrap}}
.hero .price{{font-size:32px;font-weight:600}}
.hero .day{{font-size:14px;margin-top:4px}}
.card{{background:var(--panel);border:1px solid var(--line);border-radius:10px;
  padding:18px 22px;margin-top:18px}}
.card.feature{{border-left:3px solid var(--orange)}}
.card h2{{font-size:11px;letter-spacing:1.5px;color:var(--dim);margin:0 0 12px;font-weight:500}}
.card.feature h2{{color:var(--orange)}}
.card p{{margin:0 0 8px;line-height:1.7}}
.card p:last-child{{margin-bottom:0}}
.stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:14px;margin-top:6px}}
.stat{{padding:8px 0}}
.stat .lbl{{font-size:10px;color:var(--faint);letter-spacing:.5px;margin-bottom:3px}}
.stat .val{{font-size:15px;font-weight:500;font-variant-numeric:tabular-nums}}
.flags{{display:flex;flex-wrap:wrap;gap:6px}}
.flag{{font-size:11px;padding:3px 8px;border-radius:3px}}
.flag.cheap{{background:#1a3d23;color:var(--green)}}
.flag.expensive{{background:#3d1a1a;color:var(--red)}}
.flag.near_low{{background:#3d2e1a;color:var(--amber)}}
.flag.near_high{{background:#1a2d3d;color:var(--blue)}}
.news{{margin:0;padding-left:18px}}
.news li{{margin:6px 0;font-size:13px}}
.summary{{color:var(--dim);font-size:13px;line-height:1.6}}
.quiet{{color:var(--faint);font-style:italic;font-size:12px}}
.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:18px}}
@media(max-width:760px){{.grid2{{grid-template-columns:1fr}}}}
{CHART_CSS}
.buffett-card .bf-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:8px}}
@media(max-width:880px){{.buffett-card .bf-grid{{grid-template-columns:1fr}}}}
.bf-block{{padding:10px 0}}
.bf-lbl{{font-size:9px;letter-spacing:1.2px;color:var(--dim);margin-bottom:6px;font-weight:600}}
.bf-block p{{font-size:13px;line-height:1.6;margin:0 0 6px}}
.bf-take{{margin-top:16px;padding-top:14px;border-top:1px solid var(--line)}}
.bf-take .bf-lbl{{color:var(--orange)}}
.bf-take p{{font-size:14px;font-style:italic;line-height:1.7}}
.bf-score{{display:flex;align-items:center;gap:14px;padding:10px 14px;border-radius:6px;
  background:var(--panel2);margin-bottom:14px}}
.bf-score-num{{font-size:24px;font-weight:600;font-variant-numeric:tabular-nums}}
.bf-score-notes{{font-size:11px;color:var(--dim)}}
.score-good .bf-score-num{{color:var(--green)}}
.score-ok .bf-score-num{{color:var(--amber)}}
.score-weak .bf-score-num{{color:var(--red)}}
</style></head><body><div class="wrap">
<a class="back" href="../index.html">← back to universe</a>
<header>
  <div>
    <h1>{esc(card['name'])} <span style="color:var(--faint);font-size:14px;letter-spacing:0">{esc(card['ticker'])}</span></h1>
    <div class="meta">{esc(card.get('sector') or '—')} · generated {esc(generated_at)}</div>
  </div>
  <div class="hero">
    <div>
      <div class="price">{fmt_money_compact(card.get('price'), card.get('currency'))}</div>
      <div class="day" style="color:{color(card.get('change_pct'))}">{fmt_pct(card.get('change_pct'))} today</div>
    </div>
  </div>
</header>

<div class="card feature">
  <h2>BULL / BEAR FRAME</h2>
  {bull_bear_html}
</div>

<div class="grid2">
  <div class="card">
    <h2>SCENARIO</h2>
    {news_summary_html}
  </div>
  <div class="card">
    <h2>VALUATION FLAGS</h2>
    <div class="flags">{flag_html}</div>
  </div>
</div>

{buffett_card_html}

{financials_card_html}

<div class="card">
  <h2>KEY STATS</h2>
  <div class="stats">
    {_stat("P/E (TTM)", f"{card['pe']:.1f}" if card.get('pe') else None)}
    {_stat("P/E (fwd)", f"{card['pe_forward']:.1f}" if card.get('pe_forward') else None)}
    {_stat("P/B", f"{card['pb']:.1f}" if card.get('pb') else None)}
    {_stat("Net Margin", f"{card['margin_net']:.1f}%" if card.get('margin_net') is not None else None)}
    {_stat("ROE", f"{card['roe']:.1f}%" if card.get('roe') is not None else None)}
    {_stat("Div Yield", f"{card['div_yield']:.2f}%" if card.get('div_yield') is not None else None)}
    {_stat("52w High", fmt_money_compact(card.get('high_52w'), card.get('currency')))}
    {_stat("52w Low", fmt_money_compact(card.get('low_52w'), card.get('currency')))}
    {_stat("Market Cap", fmt_money_compact(card.get('market_cap'), '$', compact=True))}
  </div>
</div>

<div class="card">
  <h2>RECENT HEADLINES</h2>
  {_news_list(news)}
</div>

<div class="card">
  <h2>ABOUT</h2>
  <div class="summary">{esc(card.get('summary') or 'No business summary available.')}</div>
</div>

<footer>Data via Yahoo Finance · Claude {esc(cfg.CLAUDE['model_analyst'])} for bull/bear · regenerated weekly · not investment advice</footer>
</div></body></html>"""
