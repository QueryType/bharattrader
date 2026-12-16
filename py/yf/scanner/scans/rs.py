"""Relative strength scans: is the stock beating Nifty?"""
import pandas as pd

from ..indicators import pct
from .base import Col, Scan

GROUP = "Relative strength"
SRS_LEN = 123
RS_MA = 55


# ---------------------------------------------------------------- ARS / SRS leaderboard

def _ars_srs(ctx):
    b = ctx.bench.loc[:ctx.as_of, "Close"]
    if len(b) <= SRS_LEN:
        return []
    b_then_date = b.index[-SRS_LEN]
    rows = []
    for sym in ctx.stocks("D", SRS_LEN + 1):
        s = ctx.daily[sym].loc[:ctx.as_of, "Close"]
        s_then = s.loc[:b_then_date]
        if s_then.empty:
            continue
        srs = ((s.iloc[-1] / s_then.iloc[-1]) / (b.iloc[-1] / b.loc[b_then_date]) - 1) * 100
        ars = ctx.ars(sym)
        if ars is None:
            continue
        quad = ("Leading" if ars > 0 and srs > 0 else "Fading" if ars > 0
                else "Improving" if srs > 0 else "Lagging")
        rows.append({"symbol": sym, "srs": srs, "quadrant": quad})
    return rows


ARS_SRS = Scan(
    id="ars_srs", title="ARS and SRS leaderboard", cadence="D", group=GROUP, run=_ars_srs,
    columns=[Col("srs", "SRS %", "pct", "Outperformance over the last 123 sessions"),
             Col("quadrant", "Quadrant", "text")],
    summary="Every stock ranked by how much it has beaten Nifty since the ARS date, and over the last six months.",
    looks_for="""<p>Leaders start beating the market before their breakout shows on the price chart, so relative strength is the earliest clue. This page measures it two ways.</p>
<ul><li><b>Adaptive RS (ARS)</b>: the stock's move since the ARS date divided by Nifty's move, minus 1. The ARS date marks a market event (a bottom, a budget, an election). Above 0 means the stock has beaten Nifty since that event.</li>
<li><b>Static RS (SRS)</b>: the same ratio measured from 123 sessions ago, about six months. The window rolls forward every day, so SRS shows <i>current</i> leadership.</li></ul>""",
    how_to_read="""<ul><li><b>Leading</b> (ARS &gt; 0, SRS &gt; 0): a leader that is still leading.</li>
<li><b>Fading</b> (ARS &gt; 0, SRS &lt; 0): an earlier leader that is losing steam.</li>
<li><b>Improving</b> (ARS &lt; 0, SRS &gt; 0): a laggard that has started to turn.</li>
<li><b>Lagging</b> (both &lt; 0): still behind the market.</li></ul>""",
    caveats="<p>ARS depends entirely on the chosen ARS date. A stock listed after that date has no ARS and is left out.</p>",
)


# ---------------------------------------------------------------- RS line crossing its 55-day average

def _rs55(ctx):
    b = ctx.bench.loc[:ctx.as_of, "Close"]
    rows = []
    for sym in ctx.stocks("D", RS_MA + 2):
        s = ctx.daily[sym].loc[:ctx.as_of, "Close"]
        crs = (s / b).dropna()
        if len(crs) < RS_MA + 2 or crs.index[-1] != ctx.as_of:
            continue
        ma = crs.rolling(RS_MA).mean()
        if crs.iloc[-2] <= ma.iloc[-2] and crs.iloc[-1] > ma.iloc[-1]:
            rows.append({"symbol": sym, "above_ma": pct(crs.iloc[-1], ma.iloc[-1]),
                         "ret21": pct(s.iloc[-1], s.iloc[-22]) if len(s) > 22 else None})
    return rows


RS55 = Scan(
    id="rs55_crossover", title="RS line crosses its 55-day average", cadence="D", group=GROUP, run=_rs55,
    columns=[Col("above_ma", "RS vs 55d avg %", "pct", "How far the RS line closed above its 55-day average"),
             Col("ret21", "21d return %", "pct")],
    summary="Stocks whose relative strength line crossed above its 55-day average today.",
    looks_for="""<p>The stock's close is divided by Nifty's close to draw a comparative RS line, and a 55-day average is taken of that line. A stock appears on the one session its RS line crosses from at or below the average to above it.</p>
<p>The stock has just started beating the market after a stretch of lagging or matching it. That is an early rotation signal, and it often appears before the price breaks out.</p>""",
    how_to_read="<p>Prefer crosses that happen while price is basing or just above support, and while the sector is also strengthening. A cross during a steep price fall usually means only that the stock fell less than Nifty.</p>",
    caveats="<p>Crossovers whipsaw: in a sideways market the RS line can cross its average several times in a few weeks. The <b>New</b> column shows whether the stock was on the previous run's list.</p>",
)


# ---------------------------------------------------------------- stock vs sector vs Nifty

SECTOR_MAX, SECTOR_MIN = 10, 3
PERIODS = [5, 21, 55, 123]
MIN_DAYS = 200


def _sector_strength(ctx):
    ref = ctx.ars_ref
    b = ctx.bench.loc[:ctx.as_of, "Close"]
    if ref is None or ref not in b.index or ref >= ctx.as_of:
        return []
    bench_gain = pct(b.iloc[-1], b.loc[ref])
    year_ago = ctx.as_of - pd.Timedelta(days=365)

    gains = {}
    for sym in ctx.stocks("D", 2):
        s = ctx.daily[sym].loc[:ctx.as_of, "Close"]
        if s.index[0] > ref:
            continue
        gains[sym] = pct(s.iloc[-1], s.loc[:ref].iloc[-1])

    # Sector baskets: the 10 largest members with 200+ sessions in the last year, equal weight.
    uni = ctx.uni
    sector_gain, members = {}, {}
    for sector, g in uni[uni.index.isin(gains.keys())].groupby("sector"):
        g = g[[len(ctx.daily[s].loc[year_ago:ctx.as_of]) >= MIN_DAYS for s in g.index]]
        g = g.sort_values("mcap_cr", ascending=False).head(SECTOR_MAX)
        if len(g) >= SECTOR_MIN:
            sector_gain[sector] = sum(gains[s] for s in g.index) / len(g)
            members[sector] = list(g.index)

    rows = []
    for sym, gain in gains.items():
        sector = uni.at[sym, "sector"]
        sg = sector_gain.get(sector)
        s = ctx.daily[sym].loc[:ctx.as_of, "Close"]
        r = {"symbol": sym, "gain": gain, "sector_gain": sg,
             "vs_sector": gain - sg if sg is not None else None,
             "vs_nifty": gain - bench_gain,
             "sector_vs_nifty": sg - bench_gain if sg is not None else None}
        for p in PERIODS:
            r[f"r{p}"] = pct(s.iloc[-1], s.iloc[-p - 1]) if len(s) > p else None
        rows.append(r)

    sectors = sorted(sector_gain.items(), key=lambda kv: -kv[1])
    extra = [{
        "title": "Sector baskets",
        "note": f"Equal-weight baskets of up to {SECTOR_MAX} of the largest members. Nifty moved {bench_gain:+.1f}% over the same span.",
        "columns": [Col("sector", "Sector", "text"), Col("gain", "Gain since ARS date %", "pct"),
                    Col("vs_nifty", "vs Nifty %", "pct"), Col("n", "Members", "int"),
                    Col("members", "Basket", "text")],
        "rows": [{"sector": k, "gain": v, "vs_nifty": v - bench_gain, "n": len(members[k]),
                  "members": ", ".join(members[k])} for k, v in sectors],
    }]
    return rows, extra


SECTOR_STRENGTH = Scan(
    id="sector_strength", title="Stock vs sector vs Nifty", cadence="W", group=GROUP, run=_sector_strength,
    sort=("vs_sector", True),
    columns=[Col("gain", "Gain since ARS date %", "pct"),
             Col("sector_gain", "Sector gain %", "pct"),
             Col("vs_sector", "Stock − sector", "pct", "Percentage points ahead of its sector basket"),
             Col("vs_nifty", "Stock − Nifty", "pct"),
             Col("sector_vs_nifty", "Sector − Nifty", "pct"),
             Col("r5", "5d %", "pct"), Col("r21", "21d %", "pct"),
             Col("r55", "55d %", "pct"), Col("r123", "123d %", "pct")],
    summary="Each stock's gain since the ARS date compared with its sector basket and with Nifty.",
    looks_for="""<p>Sector baskets are built from the stock list: the ten largest members of each sector, equally weighted. Every stock's gain since the ARS date is then compared at three levels: against its sector, against Nifty, and the sector against Nifty.</p>
<p>The setup to look for is a stock beating its sector, inside a sector that is beating Nifty: a leader in a leading group. Leaders usually move before the rest of their group, and this table shows which ones they are.</p>""",
    how_to_read="""<p>Sort by <b>Stock − sector</b> to find leaders within each group, then check <b>Sector − Nifty</b> to see whether the group itself is in favour. The 5 to 123-day returns show whether the lead is recent or fading.</p>""",
    caveats="<p>Sectors come from the StockScans mapping (NSE's industry where a stock is missing). Sectors with fewer than three members in the stock list have no basket.</p>",
)

SCANS = [ARS_SRS, RS55, SECTOR_STRENGTH]
