"""Universe, price cache, trading calendar and candle building.

Prices: one Parquet file per symbol under cache/prices, holding Yahoo's full daily history
(unadjusted for dividends, adjusted for splits and bonuses, like the old scripts' auto_adjust=False).
The whole history is re-downloaded on every update. yfinance makes one request per symbol
whatever the period, so incremental downloads would save no requests, and a full download
picks up Yahoo's rewrite of old prices after a split or bonus.
"""
import io
import json
import time
import urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

from . import config

IST = ZoneInfo("Asia/Kolkata")
COLS = ["Open", "High", "Low", "Close", "Volume"]
DATA_FINAL_HOUR = 18          # Yahoo's NSE end-of-day bars are treated as final after 18:00 IST
READY_SHARE = 0.9             # a session counts once 90% of the universe has a traded bar for it
CHUNK = 100
RETRY_WAITS = (20, 60)         # seconds to wait before each retry of the symbols Yahoo failed on
KEEP_RECENT = 10              # saved sessions this recent are not lost when Yahoo drops them
META = config.CACHE / "meta.json"
UNIVERSE_FILE = config.CACHE / "universe.csv"
UNIVERSE_MAX_AGE_DAYS = 30


def now_ist():
    return datetime.now(IST)


def _meta():
    try:
        return json.loads(META.read_text())
    except (FileNotFoundError, ValueError):
        return {}


def _save_meta(m):
    META.write_text(json.dumps(m, indent=1))


# ---------------------------------------------------------------- universe

def _download(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) scanner"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def refresh_universe(force=False):
    """Download the index constituents at most once a month. On failure keep the old list."""
    if UNIVERSE_FILE.exists() and not force:
        age = (time.time() - UNIVERSE_FILE.stat().st_mtime) / 86400
        if age < UNIVERSE_MAX_AGE_DAYS:
            return
    for url in config.UNIVERSE_URLS:
        try:
            df = pd.read_csv(io.StringIO(_download(url)))
            if {"Symbol", "Company Name", "Industry"} <= set(df.columns) and len(df) > 100:
                df.to_csv(UNIVERSE_FILE, index=False)
                return
        except Exception as e:  # noqa: BLE001 - try the next mirror
            print(f"universe: {url} failed: {e}")
    if not UNIVERSE_FILE.exists():
        raise RuntimeError("No universe list and every download failed.")
    print("universe: download failed, keeping the previous list")


def universe():
    """One row per stock: symbol, name, sector, industry, mcap_cr (StockScans mapping, NSE industry as fallback)."""
    u = pd.read_csv(UNIVERSE_FILE)
    u = u[u["Series"].fillna("EQ") == "EQ"]
    u = u.rename(columns={"Symbol": "symbol", "Company Name": "name", "Industry": "nse_industry"})
    m = pd.read_csv(config.SECTOR_MAP)
    m = m[m["companyId"].str.startswith("NSE:")].copy()
    m["symbol"] = m["companyId"].str[4:]
    m = m.rename(columns={"Market Capitalization": "mcap_cr", "Sector": "sector", "Industry": "industry"})
    u = u.merge(m[["symbol", "sector", "industry", "mcap_cr"]], on="symbol", how="left")
    u["sector"] = u["sector"].fillna(u["nse_industry"])
    u["industry"] = u["industry"].fillna(u["nse_industry"])
    return u[["symbol", "name", "sector", "industry", "mcap_cr", "nse_industry"]].reset_index(drop=True)


def mapping_date():
    return date.fromtimestamp(config.SECTOR_MAP.stat().st_mtime).isoformat()


# ---------------------------------------------------------------- prices

def _path(sym):
    return config.PRICES / f"{sym.replace('^', '_')}.parquet"


def yahoo(sym):
    return sym if sym.startswith("^") else f"{sym}.NS"


def _fetch(symbols):
    import yfinance as yf
    tickers = [yahoo(s) for s in symbols]
    df = yf.download(tickers, period="max", interval="1d", auto_adjust=False, actions=False,
                     group_by="ticker", threads=True, progress=False)
    out = {}
    for s, t in zip(symbols, tickers):
        try:
            d = df[t][COLS] if isinstance(df.columns, pd.MultiIndex) else df[COLS]
        except KeyError:
            continue
        d = d.dropna(subset=["Close"])
        if d.empty:
            continue
        d.index = pd.to_datetime(d.index).tz_localize(None).normalize()
        d = d[~d.index.duplicated(keep="last")].sort_index()
        d["Volume"] = d["Volume"].fillna(0)
        out[s] = d
    return out


def keep_recent(old, new, need_volume=True):
    """new, plus any recent session that old has and new lacks. Returns (prices, sessions kept).

    Yahoo sometimes blanks the latest close for a while after having published it. The saved rows are
    only added when the session before them has the same close in both, so a split or bonus in between
    never mixes two price scales. If it does not match, old is kept whole while new ends earlier.
    """
    recent = old.iloc[-KEEP_RECENT:]
    lost = recent[~recent.index.isin(new.index) & (recent.index > new.index[0])]
    if need_volume:                # a row without trades is a holiday placeholder; Nifty's volume is often 0
        lost = lost[lost["Volume"] > 0]
    if lost.empty:
        return new, 0
    common = old.index.intersection(new.index)
    common = common[common < lost.index[0]]
    if len(common):
        a, b = old.at[common[-1], "Close"], new.at[common[-1], "Close"]
        if abs(a / b - 1) < 0.001:
            return pd.concat([new, lost]).sort_index(), len(lost)
    if new.index[-1] < old.index[-1]:
        return old, len(lost)
    return new, 0


def _save(got):
    kept = []
    for s, d in got.items():
        old = load(s)
        if old is not None and len(old):
            d, n = keep_recent(old, d, need_volume=s != config.BENCHMARK)
            if n:
                kept.append(s)
        d.to_parquet(_path(s))
    if kept:
        print(f"prices: Yahoo is missing recent sessions for {len(kept)} symbols, kept the saved ones: "
              f"{', '.join(kept[:10])}{' ...' if len(kept) > 10 else ''}")
    return len(got)


def _retry(failed):
    """Ask Yahoo again for the symbols it failed on. Returns (number written, symbols still failing)."""
    written = 0
    for wait in RETRY_WAITS:
        if not failed:
            break
        print(f"prices: retrying {len(failed)} in {wait}s: {', '.join(failed[:20])}")
        time.sleep(wait)
        got = {}
        for i in range(0, len(failed), CHUNK):
            try:
                got.update(_fetch(failed[i:i + CHUNK]))
            except Exception as e:  # noqa: BLE001
                print(f"prices: retry failed: {e}")
        written += _save(got)
        failed = [s for s in failed if s not in got]
    return written, failed


def update_prices(symbols, force=False):
    """Re-download full history for the benchmark and every symbol, at most once per evening.

    Symbols Yahoo fails on are retried. Those that still fail keep their old file, and a later run
    the same evening asks for them again. Returns the number of symbols written.
    """
    symbols = [s for s in symbols if not s.startswith("DUMMY")]   # NSE placeholders, not stocks
    m = _meta()
    stamp = now_ist()
    cutoff = stamp.replace(hour=DATA_FINAL_HOUR, minute=0, second=0, microsecond=0)
    if stamp < cutoff:
        cutoff -= timedelta(days=1)
    last = m.get("prices_updated")
    if not force and last and datetime.fromisoformat(last) >= cutoff:
        print(f"prices: already updated at {last}")
        left = [s for s in m.get("prices_failed", []) if s in set(symbols)]
        written, m["prices_failed"] = _retry(left)
        _save_meta(m)
        return written
    allsyms = [config.BENCHMARK] + list(symbols)
    written, failed = 0, []
    for i in range(0, len(allsyms), CHUNK):
        chunk = allsyms[i:i + CHUNK]
        got = {}
        for attempt in range(2):
            try:
                got = _fetch(chunk)
                break
            except Exception as e:  # noqa: BLE001
                print(f"prices: chunk {i // CHUNK} attempt {attempt + 1} failed: {e}")
                time.sleep(30)
        written += _save(got)
        failed += [s for s in chunk if s not in got]
        time.sleep(2)
    again, failed = _retry(failed)
    written += again
    if config.BENCHMARK in failed:
        raise RuntimeError("Benchmark download failed; not marking prices as updated.")
    m["prices_updated"] = stamp.isoformat(timespec="seconds")
    m["prices_failed"] = failed
    _save_meta(m)
    print(f"prices: {written} written, {len(failed)} failed" + (f": {', '.join(failed)}" if failed else ""))
    return written


def load(sym):
    p = _path(sym)
    return pd.read_parquet(p) if p.exists() else None


# ---------------------------------------------------------------- calendar

def sessions(daily_by_symbol):
    """Trading sessions = Nifty's daily dates, cut at the latest session whose data is complete.

    A session is complete when 90% of the universe has a traded bar for it and, if it is today,
    it is past 18:00 IST.
    """
    bench = load(config.BENCHMARK)
    days = bench.index
    n = max(1, len(daily_by_symbol))
    now = now_ist()
    today = pd.Timestamp(now.date())
    for d in reversed(days[-10:]):
        if d == today and now.hour < DATA_FINAL_HOUR:
            continue
        traded = sum(1 for df in daily_by_symbol.values()
                     if d in df.index and df.at[d, "Volume"] > 0)
        if traded / n >= READY_SHARE:
            return days[days <= d]
    raise RuntimeError("No complete session in the last 10 days: Yahoo data looks incomplete.")


def _period_end(d, freq):
    """Friday of d's week, or the last calendar day of d's month."""
    return d.to_period("W-FRI" if freq == "W" else "M").end_time.normalize()


def _same_period(a, b, freq):
    return _period_end(a, freq) == _period_end(b, freq)


def period_is_complete(last_session, freq, sess_index):
    """True when no more sessions can fall in last_session's week or month.

    That holds when a later session already sits in a later period, or when no weekday is left
    in the period after today (after 18:00 IST, today itself counts as done). No holiday calendar
    is needed: a holiday on the final weekday only means the period closes on the next run.
    """
    later = sess_index[sess_index > last_session]
    if len(later):
        return not _same_period(later[0], last_session, freq)
    now = now_ist()
    today = pd.Timestamp(now.date())
    if now.hour < DATA_FINAL_HOUR:
        today -= pd.Timedelta(days=1)
    end = _period_end(last_session, freq)
    d = max(today, last_session) + pd.Timedelta(days=1)
    while d <= end:
        if d.weekday() < 5:
            return False
        d += pd.Timedelta(days=1)
    return True


def last_completed(freq, sess_index):
    """Last session of the latest finished week ('W') or month ('M')."""
    last = sess_index[-1]
    if period_is_complete(last, freq, sess_index):
        return last
    return previous_period_end(last, freq, sess_index)


def previous_period_end(d, freq, sess_index):
    """Last session before the week or month that contains d."""
    start = d.to_period("W-FRI" if freq == "W" else "M").start_time
    return sess_index[sess_index < start][-1]


def snap_forward(d, index):
    """First date in index on or after d (None if there is none)."""
    i = index.searchsorted(pd.Timestamp(d))
    return index[i] if i < len(index) else None


# ---------------------------------------------------------------- candles

def bars(daily, freq, as_of):
    """Daily bars cut at as_of, turned into weekly ('W', Mon-Fri) or monthly ('M') candles.

    Each candle is labelled with the last session it contains, so a forming candle carries as_of.
    """
    d = daily.loc[:as_of]
    if freq == "D" or d.empty:
        return d
    key = d.index.to_period("W-FRI" if freq == "W" else "M")
    g = d.groupby(key)
    out = pd.DataFrame({
        "Open": g["Open"].first(), "High": g["High"].max(), "Low": g["Low"].min(),
        "Close": g["Close"].last(), "Volume": g["Volume"].sum(),
    })
    out.index = pd.DatetimeIndex(g.apply(lambda x: x.index[-1]).values)
    return out
