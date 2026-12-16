"""Base and consolidation scans: is the stock resting in a way that can resolve upward?"""
from ..indicators import pct
from .base import Col, Scan

GROUP = "Bases and consolidations"


# ---------------------------------------------------------------- box after a rally

BOX_WINDOW, VOL_AVG = 90, 50
RALLY_DAYS, MIN_BOX_DAYS, MAX_BOX_DAYS, MAX_DEPTH = 3, 3, 30, 20.0
RALLY_HIGH, RALLY_GAIN = 55, 8.0   # the rally must make a 55-day high and gain at least 8%


def _box(ctx):
    rows = []
    for sym in ctx.stocks("D", BOX_WINDOW):
        d = ctx.daily[sym].loc[:ctx.as_of].copy()
        if d.index[-1] != ctx.as_of:
            continue
        d["vavg"] = d["Volume"].rolling(VOL_AVG).mean()
        d["prior_high"] = d["High"].rolling(RALLY_HIGH).max().shift(1)
        w = d.iloc[-BOX_WINDOW:]
        c, h, lo, v, va, ph = (w[k].to_numpy() for k in ("Close", "High", "Low", "Volume", "vavg", "prior_high"))
        rally, rally_vol, rally_base = 0, False, None
        start = top = bottom = None
        for i in range(len(w)):
            if i > 0 and c[i] > c[i - 1]:
                if rally == 0:
                    rally_base = c[i - 1]
                rally += 1
                rally_vol = rally_vol or v[i] > va[i]
            else:
                rally, rally_vol = 0, False
            if (rally >= RALLY_DAYS and rally_vol and h[i] > ph[i]
                    and (c[i] / rally_base - 1) * 100 >= RALLY_GAIN):
                start, top, bottom = i, h[i], lo[i]
            if start is not None:
                bottom = min(bottom, lo[i])
                if c[i] > top:
                    start = None
        if start is None:
            continue
        days = len(w) - start
        depth = (top - bottom) / top * 100
        if depth < MAX_DEPTH and MIN_BOX_DAYS < days <= MAX_BOX_DAYS:
            rows.append({"symbol": sym, "days": days, "depth": -depth, "fall_rate": depth / days,
                         "box_top": top, "to_top": pct(top, c[-1]), "box_from": w.index[start]})
    return rows


BOX = Scan(
    id="box", title="Box after a rally", cadence="D", group=GROUP, run=_box, sort=("days", True),
    columns=[Col("box_from", "Box since", "date"), Col("days", "Days in box", "int"),
             Col("depth", "Box depth %", "pct", "Fall from the box top to its lowest low"),
             Col("fall_rate", "Fall rate", "num", "Box depth in % per day: lower is a calmer box"),
             Col("box_top", "Box top", "num"), Col("to_top", "To box top %", "pct")],
    summary="Stocks pausing in a shallow box (under 20% deep, up to 30 sessions old) after a rally of 8% or more to a 55-day high.",
    looks_for="""<p>A strong stock often rallies hard, then pauses while early buyers take profits. This scan finds that pause while it is still going on.</p>
<ul><li><b>Rally</b>: at least three higher closes in a row that together gain 8% or more and push to a new 55-day high, with at least one of those days on volume above the 50-day average. The high of the latest rally day becomes the top of the box.</li>
<li><b>Box</b>: from there, every new low stretches the bottom of the box. A close above the top ends the box (that is the breakout).</li>
<li>A stock appears while its box is still open today, has lasted more than three and at most 30 sessions, and is less than 20% deep. Older boxes drop off: a pause that has run past six weeks without a breakout is no longer a fresh setup.</li></ul>""",
    how_to_read="<p>Shallow, slow boxes are the constructive ones: a low <b>Fall rate</b> means sellers are not in a hurry. <b>To box top %</b> is the move needed for a breakout. Put the box top on an alert.</p>",
    caveats="<p>A new rally inside the box restarts it, so a choppy stock may show a short box. Requiring a 55-day high keeps the list to stocks already pushing higher; a bounce inside a downtrend does not count.</p>",
)


# ---------------------------------------------------------------- supply exhaustion after a decline

SE_WINDOW, SE_LOW_WINDOW, SE_LOW_AGE = 500, 250, 123


def _supply_exhaustion(ctx):
    rows = []
    for sym in ctx.stocks("D", SE_LOW_WINDOW):
        c = ctx.daily[sym].loc[:ctx.as_of, "Close"].iloc[-SE_WINDOW:]
        recent = c.iloc[-SE_LOW_WINDOW:]
        lows = recent.to_numpy()
        low_i = len(lows) - 1 - int(lows[::-1].argmin())          # latest occurrence of the lowest close
        if len(recent) - low_i < SE_LOW_AGE:
            continue
        low, low_date = recent.iloc[low_i], recent.index[low_i]
        before, after = c.loc[:low_date].iloc[:-1], c.loc[low_date:].iloc[1:]
        if before.empty or after.empty:
            continue
        high_prior = before.max()
        high_prior_date = before[before == high_prior].index[-1]
        rebound_high = after.max()
        fall = high_prior - low
        if fall <= 0:
            continue
        retrace = (rebound_high - low) / fall * 100
        if retrace <= 50:
            rows.append({"symbol": sym, "low": low, "low_date": low_date, "high_prior": high_prior,
                         "high_prior_date": high_prior_date, "fall": -fall / high_prior * 100,
                         "retrace": retrace, "from_rebound_high": pct(c.iloc[-1], rebound_high),
                         "sessions_since_low": len(recent) - 1 - low_i})
    return rows


SUPPLY = Scan(
    id="supply_exhaustion", title="Supply exhaustion after a decline", cadence="D", group=GROUP,
    run=_supply_exhaustion, sort=("sessions_since_low", True),
    columns=[Col("high_prior", "Prior high", "num"), Col("high_prior_date", "on", "date"),
             Col("low", "Low", "num"), Col("low_date", "on", "date"),
             Col("fall", "Fall %", "pct"), Col("sessions_since_low", "Sessions since low", "int"),
             Col("retrace", "Rebound (% of fall)", "num", "How much of the fall the best rebound recovered"),
             Col("from_rebound_high", "Close vs rebound high %", "pct")],
    summary="Fallen stocks that have not made a new low for six months but have recovered less than half the fall.",
    looks_for="""<p>After a long decline, selling dries up: the stock stops making new lows even though buyers have not yet pushed it up much. That quiet stretch is often the base a Stage 1 to Stage 2 move is built from.</p>
<ul><li>The lowest close of the last year (250 sessions) must be at least 123 sessions old, so there has been no new low for about six months.</li>
<li>The <b>prior high</b> is the highest close before that low, looking back up to two years (500 sessions).</li>
<li>The best close since the low must have recovered no more than 50% of the fall from prior high to low (Fibonacci levels 23.6%, 38.2% and 50%).</li></ul>""",
    how_to_read="<p>Lower <b>Rebound</b> values mean the stock is still close to its low: earlier, but less proven. <b>Close vs rebound high</b> near 0% means price is pressing on the top of its range, the first hurdle for a base breakout. Rising volume and improving relative strength confirm demand is returning.</p>",
    caveats="<p>No new low is not the same as demand. Many stocks sit in this state for years. Treat the list as a watchlist for bases, not as buy signals.</p>",
)

SCANS = [BOX, SUPPLY]
