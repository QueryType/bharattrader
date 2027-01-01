"""What a scan is, and the context it runs in."""
from dataclasses import dataclass, field
from typing import Callable

import pandas as pd

from .. import data


@dataclass
class Col:
    key: str
    label: str
    fmt: str = "num"   # num | pct | int | big | date | text | bool
    tip: str = ""


@dataclass
class Scan:
    id: str
    title: str
    cadence: str                 # "D" daily, "W" weekly, "M" monthly
    run: Callable                # run(ctx) -> rows, or (rows, extra_tables)
    columns: list
    summary: str                 # one line for the overview
    looks_for: str               # the trader's idea, plain words (HTML allowed)
    how_to_read: str
    caveats: str
    sort: tuple = ("ars", True)  # column, descending
    provisional: bool = False    # also run every day on the forming candle
    group: str = ""


@dataclass
class Ctx:
    as_of: pd.Timestamp
    mode: str                    # "final" or "provisional"
    daily: dict                  # symbol -> full daily DataFrame
    bench: pd.DataFrame          # Nifty daily
    uni: pd.DataFrame            # indexed by symbol
    sessions: pd.DatetimeIndex   # complete sessions up to the data cut-off
    ars_date: str
    _cache: dict = field(default_factory=dict)

    @property
    def ars_ref(self):
        """The ARS date moved forward to the first session on or after it."""
        return data.snap_forward(self.ars_date, self.bench.index)

    def bars(self, sym, freq):
        k = (sym, freq)
        if k not in self._cache:
            self._cache[k] = data.bars(self.daily[sym], freq, self.as_of)
        return self._cache[k]

    def bench_bars(self, freq):
        k = ("^bench", freq)
        if k not in self._cache:
            self._cache[k] = data.bars(self.bench, freq, self.as_of)
        return self._cache[k]

    def stale(self):
        """Symbols whose saved prices stop before as_of: a failed download, or a stock that has stopped trading."""
        return sorted(s for s, df in self.daily.items() if df.index[-1] < self.as_of)

    def stocks(self, freq="D", min_bars=2):
        """Symbols with a fresh bar: prices that reach as_of, and a trade within the last 3 sessions before it."""
        stale = set(self.stale())
        upto = self.sessions[self.sessions <= self.as_of]
        fresh_from = upto[-3] if len(upto) >= 3 else upto[0]
        for sym, df in self.daily.items():
            d = df.loc[:self.as_of]
            if sym in stale or d.empty or d.index[-1] < fresh_from:
                continue
            if len(self.bars(sym, freq)) < min_bars:
                continue
            yield sym

    def ars(self, sym):
        """Adaptive RS in %: stock's move since the ARS date divided by Nifty's, minus 1."""
        ref = self.ars_ref
        if ref is None:
            return None
        s = self.daily[sym].loc[:self.as_of]["Close"]
        b = self.bench.loc[:self.as_of]["Close"]
        if s.empty or s.index[0] > ref or ref not in b.index:
            return None
        s_ref = s.loc[:ref].iloc[-1]
        return ((s.iloc[-1] / s_ref) / (b.iloc[-1] / b.loc[ref]) - 1) * 100
