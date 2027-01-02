# Stock scanner

Rule-based scans of the Nifty Total Market index (about 750 stocks), run every evening on the VPS. The results appear behind the PIN at https://rsstudy.bharatcoder.cloud/scans.

## How it runs

A systemd timer (`scanner.timer`) starts `python -m scanner run` at 21:30 IST, when Yahoo's closing prices have settled. Each run does the following:

1. Re-downloads the index list from niftyindices.com, if the saved copy is more than 30 days old.
2. Re-downloads full daily history from Yahoo for every stock and Nifty, once per evening. Failed stocks are retried twice, and again on the next run that evening. Any whose prices still stop before the scan date are left out and named on the page. If Yahoo drops a recent session it had already published, the saved prices for that session are kept.
3. Works out the latest complete session: the latest Nifty date on which at least 90% of the stocks traded, counted only after 18:00 IST.
4. Runs whatever is due:

| Cadence | Scans | As of |
|---|---|---|
| Daily | box, supply exhaustion, green dot (daily), limevolume, ARS/SRS, RS 55 crossover | each new session (up to 5 missed sessions are caught up) |
| Weekly | green dot (weekly), weekly RSI 60, sector strength | last session of the latest completed week |
| Monthly | green line breakout, multi-month breakout, multi-year high, Heikin-Ashi reversal | last session of the latest completed month, plus a provisional run on the forming month every evening |

A week or month counts as complete once no weekday is left in it. A saved result is never replaced when the prices no longer reach its date. No holiday calendar is needed: if a holiday falls on the last weekday, the period closes on the next evening's run.

5. Writes the results (`results/<scan>/<date>.json`) and rebuilds the pages in `/var/www/reports/scans`.

## The one manual setting: the ARS date

Change it on the reports site under **Settings → YF based scans · ARS date**. The setting is stored in `/var/www/reports/scan-settings.json`. On the next run, every scan's latest result is recomputed with the new date.

## Commands

```
python -m scanner run                    # what the timer runs
python -m scanner run --no-download      # reuse cached prices
python -m scanner run --force-download --redo   # fresh prices, and recompute the latest results
python -m scanner scan glb --as-of 2024-06-28 [--provisional]   # any past date -> data/backtests/*.csv
python -m scanner site                   # rebuild pages only
```

Locally, data goes to `py/yf/data/`. Set it up with `uv venv .venv && uv pip install -r scanner/requirements.txt` from `py/yf`.

## On the VPS

- Code: `/opt/scanner/app/scanner`; Python environment: `/opt/scanner/venv`; data: `/var/lib/scanner` (user `scanner`).
- Logs: `ssh hostinger journalctl -u scanner -n 100`
- Run now: `ssh hostinger systemctl start scanner`
- Deploy changes: `scanner/deploy/deploy.sh` (`--setup` the first time).

## Sharing the reports site

The scanner and the market reports site (`analysis/reports-site`) are separate projects. They have separate code, deploy scripts, systemd units, users and data folders. They meet only at these four files:

| File | Written by | Read by |
|---|---|---|
| `/var/www/reports/scans/<scan>.html`, `overview.html` | scanner | reports site, at `/scans/<scan>` and `/scans` |
| `/var/www/reports/scans/manifest.json` (`data_through`, `scans[]`) | scanner | reports site, for the home-page link |
| `/var/www/reports/scan-settings.json` (`ars_date`) | reports site (Settings) | scanner |

Either side can be changed and deployed on its own as long as these names and fields stay the same. Adding or removing a scan needs no change to the reports site. The reports site's `publish.sh` syncs only `daily/` and `weekly/`, so it never touches `scans/`.

## Inputs

- `stock_sector_mapping.csv`: the StockScans sector and industry mapping, also used for market caps. Refresh it by replacing the file and deploying. The overview page shows its date. It is kept out of git because this repo is public. Copy it into `scanner/` on the machine you deploy from (it comes from `analysis/ss-customindexes/`). NSE's industry fills in for stocks the mapping doesn't cover.
- Yahoo Finance daily data: adjusted for splits and bonuses, not for dividends.

Backtests use today's index members, so stocks that were dropped from the index or delisted are missing (survivorship bias).
