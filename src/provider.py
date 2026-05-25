"""
provider.py  —  STEP 2: fetch market data

One thin interface (get_quote, get_fundamentals, get_history, get_news)
with a yfinance implementation behind it. To switch providers, write a
new class with the same methods and change one line in get_provider().

Set MOCK=1 in the environment to run with synthetic data and zero
network calls — useful for testing template + compute logic offline.
"""

import os
import random
import hashlib
from datetime import date, timedelta


class Quote:
    """Normalized quote — every provider maps into this shape."""
    def __init__(self, price, change, change_pct, high_52w, low_52w,
                 currency, market_cap=None):
        self.price = price
        self.change = change
        self.change_pct = change_pct
        self.high_52w = high_52w
        self.low_52w = low_52w
        self.currency = currency
        self.market_cap = market_cap


class YFinanceProvider:
    """Yahoo Finance via the yfinance package. No API key."""

    def __init__(self):
        import yfinance as yf
        self.yf = yf
        self._cache = {}

    def _ticker(self, symbol):
        if symbol not in self._cache:
            self._cache[symbol] = self.yf.Ticker(symbol)
        return self._cache[symbol]

    def get_quote(self, ticker):
        t = self._ticker(ticker)
        info = t.info or {}
        price = info.get("currentPrice") or info.get("regularMarketPrice")
        prev = info.get("regularMarketPreviousClose") or info.get("previousClose")
        change = (price - prev) if (price is not None and prev) else None
        change_pct = (change / prev * 100) if (change is not None and prev) else None
        return Quote(
            price=price,
            change=change,
            change_pct=change_pct,
            high_52w=info.get("fiftyTwoWeekHigh"),
            low_52w=info.get("fiftyTwoWeekLow"),
            currency=info.get("currency", "USD"),
            market_cap=info.get("marketCap"),
        )

    def get_fundamentals(self, ticker):
        info = self._ticker(ticker).info or {}
        return {
            "pe":         info.get("trailingPE"),
            "pe_forward": info.get("forwardPE"),
            "pb":         info.get("priceToBook"),
            "margin_net": _pct(info.get("profitMargins")),
            "roe":        _pct(info.get("returnOnEquity")),
            "div_yield":  _pct(info.get("dividendYield")),
            "sector":     info.get("sector"),
            "industry":   info.get("industry"),
            "summary":    (info.get("longBusinessSummary") or "")[:600],
        }

    def get_history(self, ticker, period="1y"):
        """Returns list of (date_str, close) tuples; empty list on failure."""
        try:
            df = self._ticker(ticker).history(period=period, auto_adjust=True)
            return [(d.strftime("%Y-%m-%d"), float(c))
                    for d, c in zip(df.index, df["Close"])
                    if c == c]  # filter NaN
        except Exception:
            return []

    def get_news(self, ticker, limit=8):
        """Returns list of {title, publisher, link, ts} dicts."""
        try:
            items = self._ticker(ticker).news or []
        except Exception:
            return []
        out = []
        for it in items[:limit]:
            content = it.get("content") or it
            out.append({
                "title":     content.get("title") or it.get("title", ""),
                "publisher": (content.get("provider") or {}).get("displayName")
                             or it.get("publisher", ""),
                "link":      (content.get("canonicalUrl") or {}).get("url")
                             or it.get("link", ""),
                "ts":        content.get("pubDate") or it.get("providerPublishTime", ""),
            })
        return out

    def get_financials(self, ticker):
        """4-year statements. Returns None if insufficient data (e.g. ETF)."""
        t = self._ticker(ticker)
        try:
            inc = t.income_stmt
            bs = t.balance_sheet
            cf = t.cashflow
        except Exception:
            return None
        if inc is None or inc.empty or bs is None or bs.empty:
            return None

        years = [c.year for c in sorted(inc.columns)]  # oldest -> newest
        years = years[-4:]
        cols_sorted = sorted(inc.columns)[-4:]

        def pick(df, *candidates):
            if df is None or df.empty:
                return [None] * len(cols_sorted)
            for name in candidates:
                if name in df.index:
                    row = df.loc[name]
                    return [float(row[c]) if c in row.index and row[c] == row[c] else None
                            for c in cols_sorted]
            return [None] * len(cols_sorted)

        return {
            "years": years,
            "revenue":      pick(inc, "Total Revenue", "Operating Revenue"),
            "gross_profit": pick(inc, "Gross Profit"),
            "net_income":   pick(inc, "Net Income", "Net Income Common Stockholders"),
            "total_assets": pick(bs, "Total Assets"),
            "equity":       pick(bs, "Stockholders Equity",
                                "Total Equity Gross Minority Interest"),
            "total_debt":   pick(bs, "Total Debt", "Net Debt"),
            "ocf":          pick(cf, "Operating Cash Flow",
                                "Cash Flow From Continuing Operating Activities"),
            "capex":        pick(cf, "Capital Expenditure"),
            "fcf":          pick(cf, "Free Cash Flow"),
            "shares":       pick(bs, "Ordinary Shares Number", "Share Issued"),
        }


def _pct(x):
    """Convert yfinance fractional pct (0.18) to display pct (18.0)."""
    if x is None:
        return None
    return x * 100 if abs(x) < 5 else x


class MockProvider:
    """Deterministic synthetic data so the pipeline runs with no key + no network."""

    SECTORS = ["Technology", "Healthcare", "Consumer Cyclical", "Financial Services",
               "Industrials", "Communication Services", "Energy"]
    PUBS = ["Reuters", "Bloomberg", "WSJ", "FT", "CNBC"]

    def _seed(self, ticker):
        return int(hashlib.md5(ticker.encode()).hexdigest()[:8], 16)

    def _rng(self, ticker):
        r = random.Random(self._seed(ticker))
        return r

    def get_quote(self, ticker):
        r = self._rng(ticker)
        base = 50 + r.random() * 400
        chg_pct = round(r.uniform(-3.5, 3.5), 2)
        price = round(base * (1 + chg_pct / 100), 2)
        return Quote(
            price=price,
            change=round(price * chg_pct / 100, 2),
            change_pct=chg_pct,
            high_52w=round(base * 1.35, 2),
            low_52w=round(base * 0.65, 2),
            currency="USD",
            market_cap=int(base * 1e9 * r.uniform(0.5, 50)),
        )

    def get_fundamentals(self, ticker):
        r = self._rng(ticker)
        return {
            "pe":         round(r.uniform(10, 50), 1),
            "pe_forward": round(r.uniform(10, 40), 1),
            "pb":         round(r.uniform(1, 15), 1),
            "margin_net": round(r.uniform(5, 35), 1),
            "roe":        round(r.uniform(8, 40), 1),
            "div_yield":  round(r.uniform(0, 4), 2),
            "sector":     r.choice(self.SECTORS),
            "industry":   "Mock Industry",
            "summary":    f"{ticker} is a mock company used for offline development. "
                          f"This summary is synthetic and exists only to exercise the "
                          f"rendering pipeline without network access.",
        }

    def get_history(self, ticker, period="1y"):
        r = self._rng(ticker + "hist")
        base = 50 + r.random() * 400
        out, price = [], base
        today = date.today()
        for i in range(252, 0, -1):
            d = today - timedelta(days=i)
            price *= (1 + r.uniform(-0.025, 0.027))
            out.append((d.strftime("%Y-%m-%d"), round(price, 2)))
        return out

    def get_news(self, ticker, limit=8):
        r = self._rng(ticker + "news")
        templates = [
            f"{ticker} reports quarterly results, beats consensus",
            f"Analysts upgrade {ticker} on demand strength",
            f"{ticker} faces regulatory scrutiny in key market",
            f"Geopolitical tensions cloud {ticker} outlook",
            f"{ticker} announces expansion into new geography",
            f"Supply chain shifts pressure {ticker} margins",
            f"{ticker} CEO comments on industry headwinds",
            f"Institutional investors increase stake in {ticker}",
        ]
        r.shuffle(templates)
        out = []
        for i, t in enumerate(templates[:limit]):
            out.append({"title": t, "publisher": r.choice(self.PUBS),
                        "link": "#", "ts": ""})
        return out

    def get_financials(self, ticker):
        """Synthetic 4-year statements. Mix of 'good' / 'mediocre' / 'declining' archetypes."""
        # 1-in-8 chance of "no financials" (mimics ETFs / data gaps)
        if (self._seed(ticker) % 8) == 0:
            return None

        r = self._rng(ticker + "fin")
        archetype = r.choice(["compounder", "cyclical", "mature", "leveraged"])

        # Base size + growth profile per archetype
        if archetype == "compounder":
            rev0 = r.uniform(5e9, 80e9); growth = r.uniform(0.18, 0.30)
            gross_m = r.uniform(0.55, 0.75); net_m = r.uniform(0.20, 0.35)
            capex_intensity = r.uniform(0.05, 0.15)
            debt_ratio = r.uniform(0.10, 0.30)
            share_change = r.uniform(-0.01, 0.0)
        elif archetype == "cyclical":
            rev0 = r.uniform(8e9, 60e9); growth = r.uniform(0.05, 0.15)
            gross_m = r.uniform(0.30, 0.45); net_m = r.uniform(0.08, 0.18)
            capex_intensity = r.uniform(0.35, 0.70)
            debt_ratio = r.uniform(0.35, 0.70)
            share_change = r.uniform(0.0, 0.02)
        elif archetype == "mature":
            rev0 = r.uniform(15e9, 100e9); growth = r.uniform(0.02, 0.07)
            gross_m = r.uniform(0.35, 0.50); net_m = r.uniform(0.10, 0.20)
            capex_intensity = r.uniform(0.20, 0.40)
            debt_ratio = r.uniform(0.30, 0.60)
            share_change = r.uniform(-0.02, 0.01)
        else:  # leveraged
            rev0 = r.uniform(10e9, 50e9); growth = r.uniform(-0.05, 0.10)
            gross_m = r.uniform(0.25, 0.40); net_m = r.uniform(0.04, 0.12)
            capex_intensity = r.uniform(0.40, 0.80)
            debt_ratio = r.uniform(0.70, 1.20)
            share_change = r.uniform(0.0, 0.03)

        years, revenue, gross_profit, net_income = [], [], [], []
        total_assets, equity, total_debt = [], [], []
        ocf, capex, fcf, shares = [], [], [], []
        cur_rev = rev0
        cur_shares = r.uniform(0.5e9, 5e9)

        for i in range(4):
            years.append(2022 + i)
            noise = r.uniform(-0.04, 0.04)
            cur_rev *= (1 + growth + noise)
            rev = cur_rev
            gp = rev * (gross_m + r.uniform(-0.02, 0.02))
            ni = rev * (net_m + r.uniform(-0.015, 0.015))
            assets = rev * r.uniform(1.5, 2.5)
            eq = assets * (1 - debt_ratio / (1 + debt_ratio))
            debt = assets - eq
            op_cf = ni * r.uniform(1.05, 1.4)
            cx = -ni * capex_intensity
            free_cf = op_cf + cx
            cur_shares *= (1 + share_change)

            revenue.append(rev); gross_profit.append(gp); net_income.append(ni)
            total_assets.append(assets); equity.append(eq); total_debt.append(debt)
            ocf.append(op_cf); capex.append(cx); fcf.append(free_cf)
            shares.append(cur_shares)

        return {
            "years": years, "revenue": revenue, "gross_profit": gross_profit,
            "net_income": net_income, "total_assets": total_assets,
            "equity": equity, "total_debt": total_debt,
            "ocf": ocf, "capex": capex, "fcf": fcf, "shares": shares,
        }


def get_provider():
    if os.environ.get("MOCK") == "1":
        return MockProvider()
    try:
        return YFinanceProvider()
    except ImportError:
        raise SystemExit(
            "yfinance not installed. Run: pip install -r requirements.txt  "
            "(or run with MOCK=1 for offline mode)"
        )
