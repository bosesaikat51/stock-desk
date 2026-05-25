"""
render_index.py  —  STEP 4a: the homepage (universe browser)

A grouped table of every ticker in the universe.
Each row links to s/<TICKER>.html (the detail page).
"""

from render_common import HEAD_CSS, fmt_money_compact, fmt_pct, color, esc


def _row(card):
    flag_html = "".join(
        f"<span class='flag {f['kind']}'>{esc(f['label'])}</span>" for f in card["flags"]
    ) or "<span class='faint'>—</span>"

    pe = card.get("pe")
    pe_cell = f"{pe:.1f}" if pe is not None else "—"
    pe_class = "num" if pe is not None else "num faint"

    return (
        f"<tr onclick=\"location.href='s/{esc(card['ticker'])}.html'\">"
        f"<td class='tk-cell'><b>{esc(card['name'])}</b>"
        f"<div class='tk'>{esc(card['ticker'])}</div></td>"
        f"<td class='num'>{fmt_money_compact(card.get('price'), card.get('currency'))}</td>"
        f"<td class='num' style='color:{color(card.get('change_pct'))}'>"
        f"{fmt_pct(card.get('change_pct'))}</td>"
        f"<td class='num faint'>{fmt_money_compact(card.get('market_cap'), '$', compact=True)}</td>"
        f"<td class='{pe_class}'>{pe_cell}</td>"
        f"<td>{flag_html}</td>"
        f"</tr>"
    )


def render(sections, macro_text, cfg, generated_at):
    """sections: list of (section_name, [cards]). macro_text: str."""
    sections_html = ""
    for name, cards in sections:
        if not cards:
            continue
        rows = "".join(_row(c) for c in cards)
        sections_html += (
            f"<section class='grp'>"
            f"<h2>{esc(name)}</h2>"
            f"<table><thead><tr>"
            f"<th>Name</th><th class='num'>Price</th><th class='num'>Day</th>"
            f"<th class='num'>Mkt Cap</th><th class='num'>P/E</th><th>Flags</th>"
            f"</tr></thead><tbody>{rows}</tbody></table>"
            f"</section>"
        )

    macro_html = ""
    if macro_text and not macro_text.startswith("("):
        macro_html = (
            f"<div class='macro-card'>"
            f"<h2>STRATEGIST SYNTHESIS</h2>"
            f"<p>{esc(macro_text)}</p>"
            f"</div>"
        )

    title_html = esc(cfg.SITE_TITLE).replace("Stock Desk", "<span>Stock Desk</span>")

    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(cfg.SITE_TITLE)}</title>
<style>{HEAD_CSS}
.grp{{margin-top:28px}} .grp h2{{font-size:11px;letter-spacing:1.5px;color:var(--dim);margin:0 0 10px}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
thead th{{text-align:left;font-weight:500;color:var(--faint);font-size:10px;letter-spacing:.5px;
  padding:6px 8px;border-bottom:1px solid var(--line)}}
thead th.num{{text-align:right}}
tbody tr{{cursor:pointer;transition:background .1s}}
tbody tr:hover{{background:var(--panel2)}}
td{{padding:8px;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums}}
td.num{{text-align:right}}
td.tk-cell b{{font-weight:500}} .tk{{color:var(--faint);font-size:10px;margin-top:2px}}
.flag{{display:inline-block;font-size:10px;padding:2px 6px;border-radius:3px;
  margin-right:4px;margin-bottom:2px}}
.flag.cheap{{background:#1a3d23;color:var(--green)}}
.flag.expensive{{background:#3d1a1a;color:var(--red)}}
.flag.near_low{{background:#3d2e1a;color:var(--amber)}}
.flag.near_high{{background:#1a2d3d;color:var(--blue)}}
.macro-card{{margin-top:28px;background:linear-gradient(135deg,var(--panel),var(--panel2));
  border:1px solid var(--line);border-left:3px solid var(--orange);
  border-radius:10px;padding:18px 22px}}
.macro-card h2{{font-size:11px;letter-spacing:1.5px;color:var(--orange);margin:0 0 10px}}
.macro-card p{{margin:0;font-size:14px;line-height:1.7;color:var(--ink)}}
</style></head><body><div class="wrap">
<header>
  <div><h1>{title_html}</h1>
  <div class="meta">Generated {esc(generated_at)} · {esc(cfg.TIMEZONE)} · click any row for the deep dive</div></div>
</header>
{macro_html}
{sections_html}
<footer>Data via Yahoo Finance · Claude {esc(cfg.CLAUDE['model_macro'])} for macro · regenerated weekly · not investment advice</footer>
</div></body></html>"""
