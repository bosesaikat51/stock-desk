"""
compute.py  —  STEP 3: turn raw market data into per-ticker analysis

For each ticker in the universe, produce:
  - A "card" dict with normalized stats for the index table
  - Valuation flags (cheap / expensive / near-low / near-high)
  - Key stats summary for the detail page

No advice is generated — only facts and your own pre-set screen rules.
"""


def _pct_to_low(price, low):
    if price is None or not low:
        return None
    return (price - low) / low * 100


def _pct_to_high(price, high):
    if price is None or not high:
        return None
    return (high - price) / high * 100


def _classify(quote, funda, rules):
    """Return list of valuation flags for one ticker."""
    flags = []
    pe = (funda or {}).get("pe")
    if pe is not None:
        if pe <= rules["pe_cheap_below"]:
            flags.append({"kind": "cheap",
                          "label": f"P/E {pe:.1f} (cheap)"})
        elif pe >= rules["pe_expensive_above"]:
            flags.append({"kind": "expensive",
                          "label": f"P/E {pe:.1f} (stretched)"})

    if quote and quote.price and quote.low_52w:
        gap = _pct_to_low(quote.price, quote.low_52w)
        if gap is not None and gap <= rules["near_52w_low_pct"]:
            flags.append({"kind": "near_low",
                          "label": f"{gap:.1f}% above 52w low"})

    if quote and quote.price and quote.high_52w:
        gap = _pct_to_high(quote.price, quote.high_52w)
        if gap is not None and gap <= rules["near_52w_high_pct"]:
            flags.append({"kind": "near_high",
                          "label": f"{gap:.1f}% below 52w high"})

    return flags


def build_card(ticker, name, sector, quote, funda, rules):
    """Build one card dict for the index table + detail page."""
    flags = _classify(quote, funda, rules)
    return {
        "ticker":     ticker,
        "name":       name,
        "sector":     sector,
        "price":      quote.price if quote else None,
        "currency":   quote.currency if quote else "USD",
        "change_pct": quote.change_pct if quote else None,
        "high_52w":   quote.high_52w if quote else None,
        "low_52w":    quote.low_52w if quote else None,
        "market_cap": quote.market_cap if quote else None,
        "pe":         (funda or {}).get("pe"),
        "pe_forward": (funda or {}).get("pe_forward"),
        "pb":         (funda or {}).get("pb"),
        "margin_net": (funda or {}).get("margin_net"),
        "roe":        (funda or {}).get("roe"),
        "div_yield":  (funda or {}).get("div_yield"),
        "summary":    (funda or {}).get("summary", ""),
        "flags":      flags,
    }


def section_summary(cards):
    """Aggregate stats for a section header."""
    moves = [c["change_pct"] for c in cards if c["change_pct"] is not None]
    avg = sum(moves) / len(moves) if moves else None
    flagged = sum(1 for c in cards if c["flags"])
    return {"count": len(cards), "avg_change_pct": avg, "flagged": flagged}
