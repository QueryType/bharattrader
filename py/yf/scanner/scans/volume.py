"""Volume scan: is big money stepping in?"""
import pandas as pd

from ..indicators import pct
from .base import Col, Scan

GROUP = "Volume"
LOOKBACK, WEEK_AVG, DAY_AVG = 55, 10, 100


def _limevolume(ctx):
    rows = []
    for sym in ctx.stocks("D", LOOKBACK + 2):
        d = ctx.daily[sym].loc[:ctx.as_of]
        if d.index[-1] != ctx.as_of:
            continue
        # 10-week average of weekly volume, taken from the previous completed week for each day.
        week = d.index.to_period("W-FRI")
        wvol = d["Volume"].groupby(week).sum()
        wavg_prev = wvol.rolling(WEEK_AVG, min_periods=1).mean().shift(1)
        day_wavg = pd.Series(wavg_prev.reindex(week).to_numpy(), index=d.index)
        davg = d["Volume"].rolling(DAY_AVG, min_periods=1).mean()

        recent = d.iloc[-LOOKBACK:]
        up = recent["Close"] > d["Close"].shift(1).loc[recent.index]
        lime = up & (recent["Volume"] > day_wavg.loc[recent.index])
        teal = up & (recent["Volume"] > davg.loc[recent.index])
        if not lime.any():
            continue
        lime_days = recent.index[lime]
        last_lime = lime_days[-1]
        prev_close = d["Close"].shift(1).loc[last_lime]
        rows.append({
            "symbol": sym, "lime_today": bool(lime.iloc[-1]), "lime_count": int(lime.sum()),
            "last_lime": last_lime, "first_lime": lime_days[0],
            "lime_move": pct(d.at[last_lime, "Close"], prev_close),
            "lime_x": d.at[last_lime, "Volume"] / day_wavg.loc[last_lime],
            "teal_count": int(teal.sum()),
        })
    return rows


LIMEVOLUME = Scan(
    id="limevolume", title="Limevolume days", cadence="D", group=GROUP, run=_limevolume,
    sort=("last_lime", True),
    columns=[Col("lime_today", "Lime today", "bool"), Col("last_lime", "Latest lime day", "date"),
             Col("lime_move", "Price move that day %", "pct"),
             Col("lime_x", "× weekly avg", "num", "That day's volume as a multiple of the average week's volume"),
             Col("lime_count", "Lime days (55)", "int"), Col("first_lime", "First lime day", "date"),
             Col("teal_count", "Teal days (55)", "int", "Up days with volume above the 100-day average")],
    summary="Up days in the last 55 sessions on which one day's volume beat an average week's volume.",
    looks_for="""<p>Volume is where the story begins. Institutions cannot buy a meaningful position quietly, so their demand shows up as volume expansions.</p>
<ul><li><b>Lime day</b>: an up day whose volume alone is larger than the stock's average <i>weekly</i> volume (10-week average, from the previous completed week). One day doing a normal week's business is a strong footprint.</li>
<li><b>Teal day</b>: a milder version: an up day with volume above the 100-day average daily volume.</li></ul>
<p>A stock appears if it had at least one lime day in the last 55 sessions (about three months).</p>""",
    how_to_read="""<p>What a lime day means depends on where the stock is in its cycle:</p>
<ul><li><b>Stage 1 (base)</b>: a first lime day is often the first sign of demand, but usually too early to buy; institutions absorb supply over weeks.</li>
<li><b>Late base</b>: lime days with higher lows on the chart can mark the start of Stage 2.</li>
<li><b>Stage 2 (uptrend)</b>: lime days during a sideways rest suggest renewed buying, by the same institution or a new one, and can suit a top-up.</li></ul>
<p>Several lime days (<b>Lime days</b> count) in a short span carry more weight than one.</p>""",
    caveats="<p>Volume spikes also come from block deals, index inclusions and news. Check the reason before reading it as accumulation.</p>",
)

SCANS = [LIMEVOLUME]
