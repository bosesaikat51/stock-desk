"""
pipeline.py  —  the conductor. Run with: python pipeline.py

Fans out across the UNIVERSE:
  for each ticker → fetch quote+funda+news → compute card → run 2 Claude calls
After all per-ticker work → 1 macro synthesis call → render index + detail pages.

Swapping data provider = change one line in src/provider.py:get_provider().
Skip Claude = unset ANTHROPIC_API_KEY (the dashboard still builds).
"""

import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

import config as cfg
from provider import get_provider
import compute
import insights
import financials
import render_index
import render_detail


def _ts_berlin():
    return datetime.now(ZoneInfo(cfg.TIMEZONE)).strftime("%Y-%m-%d %H:%M")


def main():
    prov = get_provider()
    print(f"  provider: {type(prov).__name__}")

    sections = []
    all_cards = []
    news_by_ticker = {}
    derived_by_ticker = {}
    buffett_by_ticker = {}

    # 1. Fetch + compute + per-ticker Claude calls
    # Each ticker is fully isolated — any single failure logs and is skipped.
    for section_name, holdings in cfg.UNIVERSE.items():
        section_cards = []
        for h in holdings:
            t = h["ticker"]
            try:
                try:
                    q = prov.get_quote(t)
                    f = prov.get_fundamentals(t)
                    news = prov.get_news(t, limit=8)
                    fin = prov.get_financials(t)
                except Exception as e:
                    print(f"  ! {t} fetch failed: {type(e).__name__}: {e}")
                    q, f, news, fin = None, {}, [], None

                sector = (f or {}).get("sector") or section_name
                card = compute.build_card(t, h["name"], sector, q, f, cfg.SCREEN_RULES)

                derived = financials.derive(fin)
                derived_by_ticker[t] = derived
                news_by_ticker[t] = news

                card["insights"] = insights.per_ticker_insights(card, news, cfg)

                if derived:
                    fin_text = financials.format_for_claude(card, derived)
                    buffett_by_ticker[t] = insights.buffett_analysis(card, fin_text, derived, cfg)
                else:
                    buffett_by_ticker[t] = None

                section_cards.append(card)
                all_cards.append(card)
                status = "done" if (q and q.price is not None) else "no data"
                print(f"  · {t:10s} {status}")
            except Exception as e:
                # Catch-all so one bad ticker can't kill the whole run
                print(f"  !! {t} CRASHED: {type(e).__name__}: {e}")

        sections.append((section_name, section_cards))

    # 2. Macro synthesis (one Opus call across all the bull/bear takes)
    print("  · macro synthesis ...")
    macro_text = insights.macro_synthesis(all_cards, cfg)

    # 3. Render
    out_dir = os.path.join(os.path.dirname(__file__), "public")
    detail_dir = os.path.join(out_dir, "s")
    os.makedirs(detail_dir, exist_ok=True)

    generated_at = _ts_berlin()

    # Index page
    idx_html = render_index.render(sections, macro_text, cfg, generated_at)
    idx_path = os.path.join(out_dir, "index.html")
    with open(idx_path, "w", encoding="utf-8") as fp:
        fp.write(idx_html)

    # Per-ticker detail pages
    for c in all_cards:
        t = c["ticker"]
        html = render_detail.render(
            c, news_by_ticker.get(t, []), c.get("insights", {}),
            cfg, generated_at,
            derived=derived_by_ticker.get(t),
            buffett=buffett_by_ticker.get(t),
        )
        with open(os.path.join(detail_dir, f"{t}.html"), "w",
                  encoding="utf-8") as fp:
            fp.write(html)

    print(f"\n  wrote {idx_path}")
    print(f"  + {len(all_cards)} detail pages in {detail_dir}")
    total_flags = sum(len(c["flags"]) for c in all_cards)
    print(f"  {total_flags} valuation flags raised across the universe")


if __name__ == "__main__":
    main()
