# Stock Desk — your personal stock research terminal

A weekly-rebuilt, multi-page research dashboard. Browse a universe of
~50 stocks and ETFs, click any ticker to drill into its deep-dive page
with **Claude-generated bull/bear analysis**, valuation flags, key
stats, and recent news.

Runs free on GitHub Actions every Sunday evening. Your laptop doesn't
need to be on.

```
config.py                <- the ONLY file you edit regularly (universe, screen rules, Claude config)
pipeline.py              <- conductor: fetch -> compute -> Claude -> render
src/provider.py          <- data source (yfinance, no API key)
src/compute.py           <- per-ticker valuation flags + stats
src/insights.py          <- 3-tier Claude stack (Haiku / Sonnet / Opus)
src/render_index.py      <- universe homepage
src/render_detail.py     <- per-ticker deep-dive page
src/render_common.py     <- shared CSS + format helpers
.github/workflows/weekly.yml  <- the schedule + auto-publish
```

## Try it offline (no keys, no setup)

```powershell
$env:MOCK="1"; python pipeline.py
start "public\index.html"
```

That runs the whole pipeline on synthetic data — no network, no Claude
calls, no cost — so you can see the shape before wiring anything up.

## Going live — the steps only you can do

A few steps below involve creating an account and handling secret
keys. **You must do these yourself** — I've intentionally not
automated account creation or key handling, and you should never paste
a real key into a chat.

### 1. Get an Anthropic API key (for the AI insights)

- Sign up at console.anthropic.com.
- Create an API key — you'll paste it as a GitHub *secret* in step 3.
- The dashboard uses ~$5-8/month at the weekly cadence with 50 tickers
  (Haiku + Sonnet for per-ticker, Opus for the macro synthesis).
- You can run without it too — the dashboard builds, the AI cards just
  show "(insights disabled)".

### 2. Push the repo to GitHub

```powershell
cd "C:\Users\Saikat Bose\Documents\stock-dashboard"
git init
git add .
git commit -m "initial stock desk"
# create an empty repo on github.com first, then:
git remote add origin https://github.com/<you>/stock-desk.git
git branch -M main
git push -u origin main
```

### 3. Add the Anthropic key as a repo secret

In your repo on github.com:
- **Settings → Secrets and variables → Actions → New repository secret**
- Name it exactly `ANTHROPIC_API_KEY`, paste your key, save.

The workflow reads it via `${{ secrets.ANTHROPIC_API_KEY }}` — it's
never written into the published page or logs.

### 4. Enable Pages

- **Settings → Pages → Source: GitHub Actions.**
- The first scheduled (or manual) run publishes to
  `https://<you>.github.io/stock-desk/`.

### 5. Run it once manually to confirm

- **Actions tab → weekly-dashboard → Run workflow.**
- When it goes green, open your Pages URL. That's your dashboard.

After this, it regenerates every Sunday evening on its own. Change
the time by editing the `cron` line in `weekly.yml` (cron is in UTC).

## Making it yours

### Edit the universe (`config.py → UNIVERSE`)

50 tickers grouped by sector. Add, remove, regroup as you like.
yfinance ticker convention: plain US tickers (`NVDA`), exchange
suffixes for non-US (`NOVO-B.CO`, `ASML.AS`, `SAP.DE`, `MC.PA`).
Verify at finance.yahoo.com — wrong symbols just render as "—".

### Tune the screen rules (`config.py → SCREEN_RULES`)

- `pe_cheap_below` / `pe_expensive_above` — when a P/E gets flagged
- `near_52w_low_pct` / `near_52w_high_pct` — proximity thresholds

A screen you understand beats a black box. Tune freely.

### Adjust the Claude tier (`config.py → CLAUDE`)

- `model_quick` (Haiku) — per-ticker news digest
- `model_analyst` (Sonnet) — per-ticker bull/bear frame
- `model_macro` (Opus) — cross-ticker synthesis (the differentiator)

Downgrade any of these for lower cost; upgrade for sharper output.
Set `"enabled": False` to skip Claude entirely.

### Add more analysis (future phases)

- **Financials cards** (revenue/margin/FCF trends) — yfinance gives
  income statement + balance sheet + cash flow. Add a card in
  `render_detail.py`.
- **Price chart** — yfinance gives 10+ years of history. Pure-SVG
  chart in `render_detail.py`, no library needed.
- **Geopolitical synthesis** — feed news to a separate Sonnet call
  in `insights.py`, render as a third card.

## Honest limits

- Free-tier Yahoo data can be delayed and occasionally noisy on
  fundamentals; this is a weekly research tool, not a live ticker.
- The page reports facts, your own pre-set screen rules, and
  Claude-generated analysis. It does not — and should not — tell you
  what to buy or sell. That part stays yours.
- All Claude-generated text is best-effort; verify anything that
  matters before acting on it.
