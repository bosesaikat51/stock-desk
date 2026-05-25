# =============================================================
# config.py  —  THE ONLY FILE YOU EDIT REGULARLY
# =============================================================
# This is a stock RESEARCH tool, not a portfolio tracker.
# Define what to research below; the pipeline does the rest.
#
# Cadence: weekly rebuild (Sun 18:00 UTC) via GitHub Actions.
# Manual rebuilds anytime from the Actions tab.
# =============================================================

BASE_CURRENCY = "EUR"
SITE_TITLE = "Stock Desk"
TIMEZONE = "Europe/Berlin"

# -- Universe: the tickers we research --------------------------
# Grouped by category — drives both the homepage section headings
# and the per-ticker detail pages. Tickers use Yahoo Finance
# convention: plain for US (NVDA), exchange-suffixed for non-US
# (NOVO-B.CO, ASML.AS, SAP.DE, NESN.SW, MC.PA).
#
# Verify symbols at finance.yahoo.com. Wrong symbols just render
# as "—" in the table — won't break the build.

UNIVERSE = {
    "US Megacaps": [
        {"ticker": "AAPL",  "name": "Apple"},
        {"ticker": "MSFT",  "name": "Microsoft"},
        {"ticker": "GOOGL", "name": "Alphabet"},
        {"ticker": "AMZN",  "name": "Amazon"},
        {"ticker": "META",  "name": "Meta Platforms"},
        {"ticker": "NVDA",  "name": "NVIDIA"},
        {"ticker": "TSLA",  "name": "Tesla"},
        {"ticker": "BRK-B", "name": "Berkshire Hathaway"},
        {"ticker": "JPM",   "name": "JPMorgan Chase"},
        {"ticker": "V",     "name": "Visa"},
    ],
    "Semiconductors": [
        {"ticker": "TSM",   "name": "TSMC (ADR)"},
        {"ticker": "AVGO",  "name": "Broadcom"},
        {"ticker": "AMD",   "name": "AMD"},
        {"ticker": "AMAT",  "name": "Applied Materials"},
        {"ticker": "MU",    "name": "Micron"},
        {"ticker": "ASML",  "name": "ASML (ADR)"},
    ],
    "Healthcare": [
        {"ticker": "LLY",      "name": "Eli Lilly"},
        {"ticker": "UNH",      "name": "UnitedHealth"},
        {"ticker": "JNJ",      "name": "Johnson & Johnson"},
        {"ticker": "MRK",      "name": "Merck"},
        {"ticker": "NOVO-B.CO","name": "Novo Nordisk"},
    ],
    "Consumer & Retail": [
        {"ticker": "WMT",  "name": "Walmart"},
        {"ticker": "COST", "name": "Costco"},
        {"ticker": "NFLX", "name": "Netflix"},
        {"ticker": "MCD",  "name": "McDonald's"},
        {"ticker": "NKE",  "name": "Nike"},
    ],
    "Europe": [
        {"ticker": "ASML.AS", "name": "ASML (Amsterdam)"},
        {"ticker": "SAP.DE",  "name": "SAP"},
        {"ticker": "NESN.SW", "name": "Nestlé"},
        {"ticker": "MC.PA",   "name": "LVMH"},
        {"ticker": "OR.PA",   "name": "L'Oréal"},
        {"ticker": "SAN.PA",  "name": "Sanofi"},
        {"ticker": "AIR.PA",  "name": "Airbus"},
        {"ticker": "SIE.DE",  "name": "Siemens"},
        {"ticker": "RHM.DE",  "name": "Rheinmetall"},
        {"ticker": "ROG.SW",  "name": "Roche"},
    ],
    "China / Emerging": [
        {"ticker": "BABA",  "name": "Alibaba"},
        {"ticker": "PDD",   "name": "PDD Holdings"},
        {"ticker": "TCEHY", "name": "Tencent (ADR)"},
        {"ticker": "BIDU",  "name": "Baidu"},
    ],
    "ETFs": [
        {"ticker": "SPY",     "name": "SPDR S&P 500"},
        {"ticker": "QQQ",     "name": "Invesco QQQ"},
        {"ticker": "VWRL.AS", "name": "Vanguard FTSE All-World"},
        {"ticker": "IWDA.AS", "name": "iShares Core MSCI World"},
        {"ticker": "SMH",     "name": "VanEck Semiconductor"},
        {"ticker": "EEM",     "name": "iShares MSCI EM"},
        {"ticker": "VEA",     "name": "Vanguard FTSE Dev ex-US"},
        {"ticker": "GLD",     "name": "SPDR Gold"},
        {"ticker": "TLT",     "name": "iShares 20+ Yr Treasury"},
        {"ticker": "EZU",     "name": "iShares MSCI Eurozone"},
    ],
}

# -- Opportunity screen rules ----------------------------------
# Crude and transparent on purpose: a screen you understand
# beats a black box you don't. Tune freely.
SCREEN_RULES = {
    "pe_cheap_below": 18.0,
    "pe_expensive_above": 40.0,
    "near_52w_low_pct": 8.0,
    "near_52w_high_pct": 5.0,
}

# -- Claude (Anthropic) config ---------------------------------
# Three-tier analysis stack:
#   - Haiku: per-ticker news/scenario digest (cheap, ~50 calls)
#   - Sonnet: per-ticker bull/bear frame (analytical, ~50 calls)
#   - Opus: cross-ticker macro synthesis (1-2 calls/run)
#
# Set ANTHROPIC_API_KEY env to enable. Without it, the dashboard
# still builds — insights cards just show "(insights disabled)".
CLAUDE = {
    "model_quick":   "claude-haiku-4-5-20251001",
    "model_analyst": "claude-sonnet-4-6",
    "model_macro":   "claude-opus-4-7",
    "max_tokens_per_call": 600,
    "enabled": True,  # flip to False to skip Claude calls regardless of key
}
