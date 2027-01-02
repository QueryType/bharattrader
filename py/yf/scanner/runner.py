"""Decide which scans are due, run them, store results as JSON.

A scan's history is its results folder: results/<scan>/<YYYY-MM-DD>.json for confirmed runs and
results/<scan>/provisional.json for the forming month. Nothing else keeps state, so a missed day
is simply caught up on the next run.
"""
import json
import math
from datetime import datetime

import pandas as pd

from . import config, data
from .scans import SCANS
from .scans.base import Ctx

CATCH_UP = 5  # daily scans: at most this many missed sessions are filled in per run


def _dir(scan):
    d = config.RESULTS / scan.id
    d.mkdir(parents=True, exist_ok=True)
    return d


def dated_results(scan):
    """Confirmed result files, oldest first."""
    return sorted(p for p in _dir(scan).glob("????-??-??.json"))


def read(path):
    return json.loads(path.read_text())


def _clean(v):
    if isinstance(v, pd.Timestamp):
        return v.date().isoformat()
    if hasattr(v, "item"):          # numpy scalar
        v = v.item()
    if isinstance(v, float):
        return None if math.isnan(v) else round(v, 2)
    return v


class Market:
    """Everything loaded once per run: universe, daily prices, sessions."""

    def __init__(self):
        self.uni = data.universe().set_index("symbol")
        self.daily = {}
        for sym in self.uni.index:
            df = data.load(sym)
            if df is not None and len(df):
                self.daily[sym] = df
        self.bench = data.load(config.BENCHMARK)
        self.sessions = data.sessions(self.daily)
        self.ars_date = config.settings()["ars_date"]

    def ctx(self, as_of, mode):
        return Ctx(as_of=pd.Timestamp(as_of), mode=mode, daily=self.daily, bench=self.bench,
                   uni=self.uni, sessions=self.sessions, ars_date=self.ars_date)


def run_scan(scan, market, as_of, mode="final", backtest=False):
    ctx = market.ctx(as_of, mode)
    out = scan.run(ctx)
    rows, extra = out if isinstance(out, tuple) else (out, [])
    for r in rows:
        sym = r["symbol"]
        u = market.uni.loc[sym]
        r.setdefault("name", u["name"])
        r.setdefault("sector", u["sector"])
        r.setdefault("close", market.daily[sym].loc[:ctx.as_of, "Close"].iloc[-1])
        r.setdefault("ars", ctx.ars(sym))
    doc = {
        "scan": scan.id, "title": scan.title, "cadence": scan.cadence, "mode": mode,
        "as_of": ctx.as_of.date().isoformat(), "ars_date": market.ars_date,
        "ars_ref": ctx.ars_ref.date().isoformat() if ctx.ars_ref is not None else None,
        "generated": datetime.now(data.IST).isoformat(timespec="seconds"),
        "universe": f"{config.UNIVERSE_NAME} ({len(market.uni)} stocks)",
        "left_out": ctx.stale(),
        "rows": [{k: _clean(v) for k, v in r.items()} for r in rows],
        "extra": [{**t, "columns": [c.__dict__ for c in t["columns"]],
                   "rows": [{k: _clean(v) for k, v in r.items()} for r in t["rows"]]} for t in extra],
    }
    if backtest:
        out_dir = config.HOME / "backtests"
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"{scan.id}_{doc['as_of']}_{mode}.csv"
        pd.DataFrame(doc["rows"]).to_csv(path, index=False)
        print(f"  {scan.id} {mode} as of {doc['as_of']}: {len(rows)} stocks -> {path}")
        return doc
    name = "provisional.json" if mode == "provisional" else f"{doc['as_of']}.json"
    (_dir(scan) / name).write_text(json.dumps(doc, separators=(",", ":")))
    print(f"  {scan.id:22} {mode:11} as of {doc['as_of']}: {len(rows)} stocks")
    return doc


def due(scan, market, redo=False):
    """(as_of, mode) pairs this scan still needs. redo also recomputes the latest confirmed result."""
    sess = market.sessions
    done = dated_results(scan)
    last_done = pd.Timestamp(done[-1].stem) if done else None
    if scan.cadence == "D":
        todo = sess[sess > last_done][-CATCH_UP:] if last_done is not None else sess[-1:]
    else:
        target = data.last_completed(scan.cadence, sess)
        todo = [target] if last_done is None or target > last_done else []
    jobs = [(d, "final") for d in todo]
    if redo and not jobs and done:
        jobs.append((last_done, "final"))
    # A changed ARS date: recompute the latest confirmed result so the pages agree with Settings.
    if not jobs and done and read(done[-1]).get("ars_date") != market.ars_date:
        jobs.append((last_done, "final"))
    if scan.provisional:
        jobs.append((sess[-1], "provisional"))
    return [j for j in jobs if not _would_go_back(scan, j, sess[-1])]


def _would_go_back(scan, job, last_session):
    """True when the saved result is newer than the prices now support, so it must not be replaced."""
    as_of, mode = job
    if mode == "provisional":
        path = _dir(scan) / "provisional.json"
        saved = pd.Timestamp(read(path)["as_of"]) if path.exists() else None
    else:
        saved = as_of              # a final result is only ever redone for its own date
    if saved is None or saved <= last_session:
        return False
    print(f"  {scan.id}: kept the {mode} result of {saved.date()}, prices are complete only through {last_session.date()}")
    return True


def run_due(only=None, redo=False):
    market = Market()
    print(f"data complete through {market.sessions[-1].date()}, ARS date {market.ars_date}")
    stale = market.ctx(market.sessions[-1], "final").stale()
    if stale:
        print(f"left out, prices not up to date: {', '.join(stale)}")
    for scan in SCANS:
        if only and scan.id not in only:
            continue
        for as_of, mode in due(scan, market, redo):
            try:
                run_scan(scan, market, as_of, mode)
            except Exception as e:  # noqa: BLE001 - one broken scan must not stop the rest
                print(f"  {scan.id}: FAILED for {as_of.date()}: {e!r}")
