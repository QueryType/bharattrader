"""Command line.

  python -m scanner run                 update data, run whatever is due, rebuild the pages (what cron calls)
  python -m scanner run --no-download   same, using the cached prices
  python -m scanner run --force-download --redo   fresh prices, and recompute the latest results
  python -m scanner scan glb --as-of 2024-06-28 [--provisional]   one scan for any past session
  python -m scanner site                rebuild the pages only
"""
import argparse
import fcntl
import sys

import pandas as pd

from . import config, data, runner, site
from .scans import BY_ID


def main(argv=None):
    p = argparse.ArgumentParser(prog="scanner")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--no-download", action="store_true")
    r.add_argument("--force-download", action="store_true")
    r.add_argument("--redo", action="store_true", help="recompute the latest result even if it exists")
    r.add_argument("--only", nargs="*", help="limit to these scan ids")
    s = sub.add_parser("scan")
    s.add_argument("id", choices=sorted(BY_ID))
    s.add_argument("--as-of", help="session date, YYYY-MM-DD (default: latest complete session)")
    s.add_argument("--provisional", action="store_true", help="use the forming week/month")
    sub.add_parser("site")
    a = p.parse_args(argv)

    config.ensure_dirs()
    lock = open(config.HOME / ".lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("Another scanner run is in progress.")

    if a.cmd == "run":
        if not a.no_download:
            data.refresh_universe()
            data.update_prices(data.universe()["symbol"], force=a.force_download)
        runner.run_due(a.only, a.redo)
        site.build()
    elif a.cmd == "scan":
        # A manual run for any date. It writes a CSV under data/backtests and leaves the live pages alone.
        market = runner.Market()
        scan = BY_ID[a.id]
        sess = market.sessions
        as_of = sess[sess <= pd.Timestamp(a.as_of)][-1] if a.as_of else sess[-1]
        if scan.cadence != "D" and not a.provisional:
            # The last completed week or month as it stood on that date.
            if not data.period_is_complete(as_of, scan.cadence, sess):
                as_of = data.previous_period_end(as_of, scan.cadence, sess)
        runner.run_scan(scan, market, as_of, "provisional" if a.provisional else "final", backtest=True)
    elif a.cmd == "site":
        site.build()


if __name__ == "__main__":
    main()
