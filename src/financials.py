"""
financials.py  —  derive Buffett-style trends from raw 4-year statements

Inputs: the dict returned by provider.get_financials()
Outputs: a dict of derived metrics (margins, ROE, FCF quality, capex intensity,
debt coverage, shares trend) + a 0-10 Buffett-style score for the index badge.

The score is rule-based and transparent — no black-box weighting.
"""


def _safe_div(a, b):
    if a is None or b is None or b == 0:
        return None
    return a / b


def _pct(x):
    return None if x is None else x * 100


def _cagr(series):
    """Compound growth from first to last positive value."""
    vals = [v for v in series if v is not None and v > 0]
    if len(vals) < 2:
        return None
    n = len(vals) - 1
    return (vals[-1] / vals[0]) ** (1 / n) - 1


def _trend(series):
    """+1 if mostly rising, -1 if mostly falling, 0 if mixed/flat."""
    clean = [v for v in series if v is not None]
    if len(clean) < 2:
        return 0
    diffs = [b - a for a, b in zip(clean[:-1], clean[1:])]
    pos = sum(1 for d in diffs if d > 0)
    neg = sum(1 for d in diffs if d < 0)
    if pos >= len(diffs) - 0:    # all positive
        return 1
    if neg >= len(diffs) - 0:
        return -1
    return 0


def derive(fin):
    """Return a dict of derived ratios + a Buffett score 0-10."""
    if not fin:
        return None

    rev = fin["revenue"]
    gp = fin["gross_profit"]
    ni = fin["net_income"]
    eq = fin["equity"]
    debt = fin["total_debt"]
    fcf = fin["fcf"]
    capex = fin["capex"]
    shares = fin["shares"]

    gross_margins = [_pct(_safe_div(g, r)) for g, r in zip(gp, rev)]
    net_margins   = [_pct(_safe_div(n, r)) for n, r in zip(ni, rev)]
    roes          = [_pct(_safe_div(n, e)) for n, e in zip(ni, eq)]
    fcf_to_ni     = [_safe_div(f, n) for f, n in zip(fcf, ni)]
    capex_to_ni   = [_safe_div(abs(c) if c is not None else None, n)
                     for c, n in zip(capex, ni)]
    debt_to_ni    = [_safe_div(d, n) for d, n in zip(debt, ni)]
    debt_to_eq    = [_safe_div(d, e) for d, e in zip(debt, eq)]

    eps = [_safe_div(n, s) for n, s in zip(ni, shares)]

    # Average helpers (drop Nones)
    def avg(series):
        clean = [v for v in series if v is not None]
        return sum(clean) / len(clean) if clean else None

    avg_roe = avg(roes)
    avg_net_margin = avg(net_margins)
    avg_gross_margin = avg(gross_margins)
    avg_fcf_to_ni = avg(fcf_to_ni)
    avg_capex_to_ni = avg(capex_to_ni)

    last_debt_to_ni = debt_to_ni[-1] if debt_to_ni else None
    last_debt_to_eq = debt_to_eq[-1] if debt_to_eq else None

    revenue_cagr = _cagr(rev)
    eps_cagr = _cagr(eps)

    # Buffett-style 0-10 score (rule-based, transparent)
    score = 0
    notes = []
    if avg_roe is not None and avg_roe >= 15:
        score += 2; notes.append(f"ROE avg {avg_roe:.0f}%")
    if avg_net_margin is not None and avg_net_margin >= 15:
        score += 1; notes.append(f"Net margin avg {avg_net_margin:.0f}%")
    if revenue_cagr is not None and revenue_cagr >= 0.05:
        score += 1; notes.append(f"Revenue CAGR {revenue_cagr*100:.0f}%")
    if eps_cagr is not None and eps_cagr >= 0.07:
        score += 1; notes.append(f"EPS CAGR {eps_cagr*100:.0f}%")
    if avg_fcf_to_ni is not None and avg_fcf_to_ni >= 0.90:
        score += 1; notes.append(f"FCF/NI {avg_fcf_to_ni:.2f}")
    if avg_capex_to_ni is not None and avg_capex_to_ni <= 0.40:
        score += 1; notes.append("capital-light")
    if last_debt_to_ni is not None and last_debt_to_ni <= 4:
        score += 1; notes.append(f"Debt/NI {last_debt_to_ni:.1f}y")
    if last_debt_to_eq is not None and last_debt_to_eq <= 0.6:
        score += 1; notes.append(f"D/E {last_debt_to_eq:.2f}")
    if shares and shares[0] and shares[-1] and shares[-1] <= shares[0]:
        score += 1; notes.append("buybacks/flat")

    return {
        "years": fin["years"],
        "revenue": rev,
        "net_income": ni,
        "fcf": fcf,
        "gross_margins": gross_margins,
        "net_margins": net_margins,
        "roes": roes,
        "fcf_to_ni": fcf_to_ni,
        "capex_to_ni": capex_to_ni,
        "debt_to_eq": debt_to_eq,
        "debt_to_ni": debt_to_ni,
        "shares": shares,
        "avg_roe": avg_roe,
        "avg_net_margin": avg_net_margin,
        "avg_gross_margin": avg_gross_margin,
        "avg_fcf_to_ni": avg_fcf_to_ni,
        "avg_capex_to_ni": avg_capex_to_ni,
        "revenue_cagr": revenue_cagr,
        "eps_cagr": eps_cagr,
        "last_debt_to_ni": last_debt_to_ni,
        "last_debt_to_eq": last_debt_to_eq,
        "score": score,
        "score_notes": notes,
    }


def format_for_claude(card, derived):
    """Format the derived data as a compact text block for the Buffett Claude prompt."""
    if not derived:
        return "Insufficient financial data for analysis."

    years = derived["years"]

    def fmt_b(vals):
        return " → ".join(
            (f"{v/1e9:.1f}B" if v is not None else "—") for v in vals
        )

    def fmt_pct(vals):
        return " → ".join(
            (f"{v:.0f}%" if v is not None else "—") for v in vals
        )

    def fmt_ratio(vals):
        return " → ".join(
            (f"{v:.2f}" if v is not None else "—") for v in vals
        )

    return f"""Company: {card['name']} ({card['ticker']})
Sector: {card.get('sector') or 'unknown'}
Years (oldest → newest): {years}

Revenue ($):       {fmt_b(derived['revenue'])}
Net Income ($):    {fmt_b(derived['net_income'])}
FCF ($):           {fmt_b(derived['fcf'])}

Gross Margin:      {fmt_pct(derived['gross_margins'])}
Net Margin:        {fmt_pct(derived['net_margins'])}
ROE:               {fmt_pct(derived['roes'])}

FCF / Net Income:  {fmt_ratio(derived['fcf_to_ni'])}
Capex / NI:        {fmt_ratio(derived['capex_to_ni'])}
Debt / Equity:     {fmt_ratio(derived['debt_to_eq'])}
Debt / NI:         {fmt_ratio(derived['debt_to_ni'])}

Revenue CAGR (4y): {derived['revenue_cagr'] and f"{derived['revenue_cagr']*100:.1f}%" or '—'}
EPS CAGR (4y):     {derived['eps_cagr'] and f"{derived['eps_cagr']*100:.1f}%" or '—'}
Shares trend:      {'declining (buybacks)' if derived['shares'] and derived['shares'][-1] and derived['shares'][0] and derived['shares'][-1] < derived['shares'][0] else 'flat or increasing'}
"""
