"""
insights.py  —  STEP 3.5: Claude-generated analysis layer

Three tiers:
  - tier_news     (Haiku):  per-ticker scenario digest from recent headlines
  - tier_bull_bear (Sonnet): per-ticker bull/bear frame, anchored on facts
  - tier_macro    (Opus):    cross-ticker macro synthesis (Druckenmiller voice)

Caching strategy:
  The system prompt for each tier stays IDENTICAL across all calls within a
  run. We mark it cache_control: ephemeral. With ~50 tickers per run, this
  cuts input tokens ~50x on tier 1 and tier 2.

Graceful degradation:
  - If ANTHROPIC_API_KEY missing OR cfg.CLAUDE["enabled"] is False, every
    function returns "(insights disabled)" — the dashboard still renders.
  - MOCK=1 short-circuits to canned strings (no network, no cost).
"""

import os

SYS_NEWS = """You are a terse financial analyst writing for an experienced investor.
Given recent headlines for a single ticker, write ONE paragraph (3-4 sentences) covering:
1. What's the current scenario / what's happening
2. Any geopolitical, regulatory, or macro angle visible in the news
3. The signal-to-noise read — what actually matters here

Style: Druckenmiller, not CNBC. No hype, no hedging, no "in conclusion". Plain prose."""

SYS_BULL_BEAR = """You are a buy-side analyst writing for a portfolio manager.
Given a ticker's price, valuation metrics, and recent headlines, produce a bull/bear frame:

**Bull:** ONE sentence — the strongest case for owning this here.
**Bear:** ONE sentence — the strongest case against owning this here.
**Read:** ONE sentence — which side has the better odds RIGHT NOW given the data.

Anchor every claim on the numbers/headlines provided. No generic platitudes."""

SYS_BUFFETT = """You are a senior analyst trained in Warren Buffett's framework for evaluating businesses.
You think about durable competitive advantages (moats), capital allocation quality, and balance sheet integrity.

Given multi-year financial trends for ONE company, produce EXACTLY FOUR sections separated by these markdown headers (no other headers, no preamble, no closing remarks):

## MOAT
2-3 sentences. Is there evidence of a durable competitive advantage? Anchor on margin stability, ROE consistency (and whether high returns require leverage), and the trajectory across the 4 years. If the data is too thin, say so plainly.

## CAPITAL ALLOCATION
2-3 sentences. How is management deploying cash? Look at FCF vs net income (quality of earnings), capex intensity (capital-light vs capital-heavy), share count trend (buybacks vs dilution), debt trajectory.

## RED FLAGS
2-3 sentences. What would Buffett be skeptical of? Examples: declining margins, leveraged ROE, capex creep, share dilution, debt growth outpacing earnings. If clean, write: "No major red flags in the data provided."

## BUFFETT'S TAKE
ONE paragraph (3-4 sentences) in Buffett's plain-spoken voice. Concrete, opinionated. Start with "I'd want to own this because..." or "I wouldn't touch this because..." — but ground every claim in the specific numbers from the data, not generic platitudes.

Style: terse, fact-anchored, no hedging, no emojis."""

SYS_MACRO = """You are a senior portfolio strategist. Druckenmiller voice — pithy, opinionated, focused on what actually moves markets.
Given per-ticker bull/bear takes across a research universe, write ONE paragraph (4-6 sentences) that synthesizes:
1. What's the dominant macro thread running through these names today
2. Where the crowd is wrong, or where the consensus is overcrowded
3. What you'd actually do if you ran the book

Don't summarize the inputs — synthesize across them. No hedging, no "on the other hand"."""


BUFFETT_SECTIONS = ["MOAT", "CAPITAL ALLOCATION", "RED FLAGS", "BUFFETT'S TAKE"]


def parse_buffett(text):
    """Split a Claude response into the 4 named sections."""
    out = {s: "" for s in BUFFETT_SECTIONS}
    if not text or text.startswith("("):
        for s in BUFFETT_SECTIONS:
            out[s] = text or "(no analysis)"
        return out

    current = None
    buf = []
    for line in text.splitlines():
        stripped = line.strip()
        matched = None
        for section in BUFFETT_SECTIONS:
            if stripped.lstrip("#").strip().upper() == section:
                matched = section
                break
        if matched:
            if current is not None:
                out[current] = "\n".join(buf).strip()
            current = matched
            buf = []
        elif current:
            buf.append(line)
    if current is not None:
        out[current] = "\n".join(buf).strip()
    return out


def _disabled_card():
    return {"news": "(insights disabled)", "bull_bear": "(insights disabled)"}


def _disabled_buffett():
    return {s: "(insights disabled)" for s in BUFFETT_SECTIONS}


def _mock_buffett(ticker, score):
    if score is None:
        return {s: "(insufficient financial data)" for s in BUFFETT_SECTIONS}
    quality = "high" if score >= 7 else ("decent" if score >= 4 else "weak")
    return {
        "MOAT": f"[mock] {ticker} shows {quality} margin stability across the 4-year window. "
                f"ROE consistency suggests structural advantage rather than cyclical luck.",
        "CAPITAL ALLOCATION": f"[mock] Capex intensity moderate; FCF closely tracks net income. "
                              f"Share count flat-to-declining — management isn't diluting.",
        "RED FLAGS": "[mock] No major red flags in the data provided." if score >= 6
                     else "[mock] Margin trajectory is the concern — watch the gross margin line next quarter.",
        "BUFFETT'S TAKE": f"[mock] I'd {'want to own' if score >= 6 else 'be cautious on'} {ticker} "
                          f"because the numbers compound {quality}ly and the balance sheet "
                          f"{'reflects discipline' if score >= 6 else 'shows some stress'}. "
                          f"Score: {score}/10.",
    }


def _mock_card(ticker, change_pct):
    direction = "up" if (change_pct or 0) >= 0 else "down"
    return {
        "news": f"[mock] {ticker} drifted {direction} on light volume. "
                f"No incremental catalysts; positioning > fundamentals this week.",
        "bull_bear": f"[mock] **Bull:** {ticker} compounding through the cycle.  \n"
                     f"**Bear:** Multiple stretched if growth disappoints.  \n"
                     f"**Read:** Range-bound until next print.",
    }


def _mock_macro():
    return ("[mock] Risk-on tape with quality leadership. The crowd is long mega-cap tech "
            "and short rates volatility — both look crowded. If forced to add risk, I'd lean "
            "into European industrials over US semis here; the relative-valuation gap has gone "
            "from 'interesting' to 'screaming'.")


def _make_client():
    """Return an Anthropic client, or None if unavailable."""
    if os.environ.get("MOCK") == "1":
        return None
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    try:
        import anthropic
        return anthropic.Anthropic()
    except ImportError:
        return None


def _call(client, model, system, user, max_tokens):
    """One Claude call with prompt caching on the system prompt."""
    resp = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=[{"type": "text", "text": system,
                 "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": user}],
    )
    return next((b.text for b in resp.content if b.type == "text"), "").strip()


def _fmt(value, spec=""):
    """Format with a spec, but render None as an em-dash instead of crashing."""
    if value is None:
        return "—"
    try:
        return format(value, spec)
    except (TypeError, ValueError):
        return str(value)


def per_ticker_insights(card, news, cfg):
    """Produce news digest + bull/bear frame for one ticker."""
    if not cfg.CLAUDE.get("enabled", True):
        return _disabled_card()
    if os.environ.get("MOCK") == "1":
        return _mock_card(card["ticker"], card.get("change_pct"))

    # If we have no usable quote at all, skip the spend — Claude can't say much
    if card.get("price") is None and card.get("pe") is None:
        return {"news": "(no market data available for this ticker)",
                "bull_bear": "(no market data available for this ticker)"}

    client = _make_client()
    if client is None:
        return _disabled_card()

    max_tok = cfg.CLAUDE["max_tokens_per_call"]
    headlines = "\n".join(f"- {n['title']} ({n['publisher']})" for n in news[:6]) or "(no recent headlines)"

    news_user = f"""Ticker: {card['ticker']} — {card['name']}
Sector: {card.get('sector') or '—'}
Recent headlines:
{headlines}"""

    bb_user = f"""Ticker: {card['ticker']} — {card['name']}
Price: {card.get('currency') or ''} {_fmt(card.get('price'), ',.2f')}  ({_fmt(card.get('change_pct'), '+.2f')}% today)
52w range: {_fmt(card.get('low_52w'), ',.2f')} — {_fmt(card.get('high_52w'), ',.2f')}
P/E (trailing): {_fmt(card.get('pe'), '.1f')}  ·  P/E (fwd): {_fmt(card.get('pe_forward'), '.1f')}
Net margin: {_fmt(card.get('margin_net'), '.1f')}%  ·  ROE: {_fmt(card.get('roe'), '.1f')}%
Recent headlines:
{headlines}"""

    try:
        news_text = _call(client, cfg.CLAUDE["model_quick"], SYS_NEWS, news_user, max_tok)
        bb_text = _call(client, cfg.CLAUDE["model_analyst"], SYS_BULL_BEAR, bb_user, max_tok)
        return {"news": news_text, "bull_bear": bb_text}
    except Exception as e:
        return {"news": f"(insights failed: {type(e).__name__})", "bull_bear": ""}


def macro_synthesis(cards_with_insights, cfg):
    """Cross-ticker strategist synthesis. One call per run."""
    if not cfg.CLAUDE.get("enabled", True):
        return "(insights disabled)"
    if os.environ.get("MOCK") == "1":
        return _mock_macro()

    client = _make_client()
    if client is None:
        return "(insights disabled)"

    snippets = []
    for c in cards_with_insights[:30]:
        bb = (c.get("insights") or {}).get("bull_bear", "")
        if bb and not bb.startswith("("):
            snippets.append(f"{c['ticker']} ({c.get('sector') or '—'}): {bb}")
    if not snippets:
        return "(no per-ticker data to synthesize)"

    user = "Per-ticker bull/bear takes:\n\n" + "\n\n".join(snippets)

    try:
        return _call(client, cfg.CLAUDE["model_macro"], SYS_MACRO, user,
                     cfg.CLAUDE["max_tokens_per_call"])
    except Exception as e:
        return f"(macro synthesis failed: {type(e).__name__})"


def buffett_analysis(card, financials_text, derived, cfg):
    """Buffett-framework deep-dive. Returns the 4 parsed sections."""
    if not cfg.CLAUDE.get("enabled", True):
        return _disabled_buffett()
    if not derived or derived.get("score") is None:
        return {s: "(insufficient financial data — likely an ETF or sparse coverage)"
                for s in BUFFETT_SECTIONS}
    if os.environ.get("MOCK") == "1":
        return _mock_buffett(card["ticker"], derived.get("score"))

    client = _make_client()
    if client is None:
        return _disabled_buffett()

    try:
        text = _call(client, cfg.CLAUDE["model_analyst"], SYS_BUFFETT,
                     financials_text, max_tokens=900)
        return parse_buffett(text)
    except Exception as e:
        return {s: f"(buffett analysis failed: {type(e).__name__})"
                for s in BUFFETT_SECTIONS}
