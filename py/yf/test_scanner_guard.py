"""Offline tests for the scanner's guards against incomplete Yahoo data.  python -m unittest test_scanner_guard"""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pandas as pd

from scanner import config, data, runner

DAYS = pd.bdate_range("2026-12-01", periods=24)


def prices(days=DAYS, scale=1.0, volume=100.0):
    close = [(100.0 + DAYS.get_loc(d)) * scale for d in days]
    return pd.DataFrame({c: close for c in ("Open", "High", "Low", "Close")} | {"Volume": volume}, index=days)


class KeepRecent(unittest.TestCase):
    def check(self, old, new, want, n, **kw):
        got, kept = data.keep_recent(old, new, **kw)
        pd.testing.assert_frame_equal(got, want, check_freq=False)
        self.assertEqual(kept, n)

    def test_complete_download_is_used_as_is(self):
        self.check(prices(DAYS[:-1]), prices(), prices(), 0)

    def test_dropped_last_session_is_kept(self):
        self.check(prices(), prices(DAYS[:-1]), prices(), 1)

    def test_gap_is_filled_once_newer_sessions_arrive(self):
        self.check(prices(DAYS[:-1]), prices(DAYS.delete(-2)), prices(), 1)

    def test_split_never_mixes_scales(self):
        self.check(prices(), prices(DAYS[:-1], 0.5), prices(), 1)          # still short: keep old whole
        new = prices(DAYS.delete(-2), 0.5)
        self.check(prices(DAYS[:-1]), new, new, 0)                         # moved on: take new whole

    def test_placeholder_rows(self):
        old = prices()
        old.loc[DAYS[-1], "Volume"] = 0
        new = prices(DAYS[:-1])
        self.check(old, new, new, 0)
        self.check(old, new, old, 1, need_volume=False)                    # Nifty

    def test_old_sessions_are_left_to_yahoo(self):
        new = prices(DAYS.delete(3))
        self.check(prices(), new, new, 0)


class Due(unittest.TestCase):
    def jobs(self, sessions, redo=False, cadence="W", provisional=False):
        scan = SimpleNamespace(id="x", cadence=cadence, provisional=provisional)
        with tempfile.TemporaryDirectory() as t, mock.patch.object(config, "RESULTS", Path(t)):
            d = Path(t) / "x"
            d.mkdir()
            (d / "2027-01-01.json").write_text(json.dumps({"ars_date": "a"}))
            (d / "provisional.json").write_text(json.dumps({"as_of": "2027-01-01"}))
            return runner.due(scan, SimpleNamespace(sessions=sessions, ars_date="a"), redo)

    def test_redo_needs_prices_that_reach_the_result(self):
        self.assertEqual(DAYS[-1], pd.Timestamp("2027-01-01"))
        self.assertEqual(self.jobs(DAYS[:-1], redo=True), [])
        self.assertEqual(self.jobs(DAYS, redo=True), [(DAYS[-1], "final")])

    def test_provisional_does_not_go_back(self):
        self.assertEqual(self.jobs(DAYS[:-1], cadence="D", provisional=True), [])
        self.assertEqual(self.jobs(DAYS, cadence="D", provisional=True), [(DAYS[-1], "provisional")])


if __name__ == "__main__":
    unittest.main()
