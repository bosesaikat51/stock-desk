"""
render_common.py  —  shared CSS + format helpers used by both renderers.
"""

import html


HEAD_CSS = """:root{--bg:#0a0e14;--panel:#11161f;--panel2:#161c28;--line:#1f2836;
--ink:#e6edf3;--dim:#8b98a8;--faint:#5a6677;
--blue:#4c9aff;--orange:#ff8c42;--green:#3fb950;--red:#f85149;--amber:#d4a72c;}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font:14px/1.5 'IBM Plex Mono',ui-monospace,Menlo,monospace}
.wrap{max-width:1200px;margin:0 auto;padding:24px}
header{display:flex;justify-content:space-between;align-items:flex-end;
  border-bottom:1px solid var(--line);padding-bottom:16px;flex-wrap:wrap;gap:12px}
h1{font-size:22px;margin:0;letter-spacing:-.5px} h1 span{color:var(--orange)}
.meta{color:var(--faint);font-size:11px}
.faint{color:var(--faint)}
footer{margin-top:32px;border-top:1px solid var(--line);padding-top:12px;
  color:var(--faint);font-size:10px;line-height:1.6}
a{color:var(--blue);text-decoration:none}
a:hover{text-decoration:underline}"""


def esc(s):
    if s is None:
        return ""
    return html.escape(str(s))


def color(n):
    if n is None:
        return "var(--faint)"
    return "var(--green)" if n >= 0 else "var(--red)"


def fmt_pct(n, signed=True):
    if n is None:
        return "—"
    return (f"{n:+.2f}" if signed else f"{n:.2f}") + "%"


def fmt_money_compact(n, currency="$", compact=False):
    if n is None:
        return "—"
    sym = {"USD": "$", "EUR": "€", "GBP": "£", "CHF": "CHF "}.get(currency, currency)
    if sym in {"$", "€", "£"} or currency in {"USD", "EUR", "GBP"}:
        prefix = sym
    else:
        prefix = sym
    if compact and abs(n) >= 1e9:
        return f"{prefix}{n/1e9:,.1f}B"
    if compact and abs(n) >= 1e6:
        return f"{prefix}{n/1e6:,.0f}M"
    if abs(n) >= 100:
        return f"{prefix}{n:,.0f}"
    return f"{prefix}{n:,.2f}"
