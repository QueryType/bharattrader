"""New-high breakout scans on monthly candles: has price got past a high that capped it for a long time?"""
from ..indicators import pct
from .base import Col, Scan

GROUP = "New-high breakouts"

MONTHLY_NOTE = """<p>Scanned on monthly candles built from daily data. The <b>confirmed</b> list uses the last completed month and is fixed when that month ends. The <b>provisional</b> list uses the month still forming and is rebuilt every evening, so a stock on it can drop off before the month ends. On the month's last trading day the provisional list becomes the confirmed one.</p>"""

WHY_HIGHS = """<p>A long-standing high is where earlier buyers who are still underwater sell to get out. Once price closes above that high, the selling has been absorbed. The longer the stock spent below the high, the bigger the move that can follow.</p>"""


# ---------------------------------------------------------------- green line breakout

GLB_WAIT = 2


def _glb(ctx):
    rows = []
    for sym in ctx.stocks("M", GLB_WAIT + 2):
        m = ctx.bars(sym, "M")
        high, close = m["High"].to_numpy(), m["Close"].to_numpy()
        ath, ath_i = high[0], 0
        gl, gl_i = ath, 0
        for i in range(len(m)):
            if high[i] > ath:
                ath, ath_i = high[i], i
            if i - ath_i >= GLB_WAIT:
                gl, gl_i = ath, ath_i
        if close[-2] < gl < close[-1]:
            rows.append({"symbol": sym, "green_line": gl, "gl_date": m.index[gl_i],
                         "months": len(m) - 1 - gl_i, "above": pct(close[-1], gl)})
    return rows


GLB = Scan(
    id="glb", title="Green line breakout", cadence="M", provisional=True, group=GROUP, run=_glb,
    sort=("months", True),
    columns=[Col("green_line", "Green line", "num"), Col("gl_date", "Set in", "month"),
             Col("months", "Months since", "int"), Col("above", "Close above line %", "pct")],
    summary="First monthly close above an all-time high that has stood for at least two months.",
    looks_for=WHY_HIGHS + """<p>The <b>green line</b> is the stock's all-time high (intramonth high), but only once it has stood for at least two months. A fresh high from last month does not count, because price first has to top out and pull back. A stock appears when the previous month closed below the line and this month closes above it: the first monthly close above a tested peak.</p>
<p><i>The green line breakout comes from Dr. Eric Wish, a US trader and retired professor who devised it and made it popular on his Wishing Wealth blog. He draws the line on monthly charts and looks for strong stocks that break above it.</i></p>""" + MONTHLY_NOTE,
    how_to_read="<p><b>Months since</b> is the length of the base. Longer bases tend to give stronger moves. <b>Close above line %</b> shows how stretched the breakout already is. A close only just above the line can still fail back into the base.</p>",
    caveats="<p>A breakout needs follow-through. Check volume on the breakout month (see the limevolume page) and the stock's relative strength before acting.</p>",
)


# ---------------------------------------------------------------- multi-month breakout

MMBO_MIN = 11


def _multimonth(ctx):
    rows = []
    for sym in ctx.stocks("M", MMBO_MIN + 1):
        m = ctx.bars(sym, "M")
        prev = m["Close"].iloc[:-1]
        hi_i = int(prev.to_numpy().argmax())
        if len(prev) - hi_i < MMBO_MIN:
            continue
        hi, last = prev.iloc[hi_i], m["Close"].iloc[-1]
        if last >= hi:
            rows.append({"symbol": sym, "prev_high": hi, "high_date": prev.index[hi_i],
                         "months": len(prev) - hi_i, "above": pct(last, hi)})
    return rows


MULTIMONTH = Scan(
    id="multimonth_bo", title="Multi-month all-time-high breakout", cadence="M", provisional=True, group=GROUP,
    run=_multimonth, sort=("months", True),
    columns=[Col("prev_high", "Old closing high", "num"), Col("high_date", "Set in", "month"),
             Col("months", "Months since", "int"), Col("above", "Close above it %", "pct")],
    summary="Monthly close at or above an all-time closing high that is at least 11 months old.",
    looks_for=WHY_HIGHS + """<p>This scan finds the highest monthly close before the current month and counts it only if it is at least 11 months old, so the stock has spent about a year below its peak. A stock appears when the month closes at or above it.</p>
<p>It uses closes rather than intramonth highs, so a single spike cannot set the line. Each stock shows up once: after the breakout month, that month becomes the new high and is too recent to count.</p>""" + MONTHLY_NOTE,
    how_to_read="<p>Compare with the green line page: both catch all-time-high breakouts, but this one demands a much longer base (11 months against 2) and works on closes.</p>",
    caveats="<p>Stocks listed less than a year ago cannot qualify.</p>",
)


# ---------------------------------------------------------------- multi-year high, not yet all-time

NH_MIN, NH_LOOKBACK = 50, 15 * 12


def _new_high_monthly(ctx):
    rows = []
    for sym in ctx.stocks("M", NH_MIN + 1):
        c = ctx.bars(sym, "M")["Close"]
        cur = c.iloc[-1]
        back = c.iloc[::-1].iloc[:NH_LOOKBACK]
        for i in range(1, len(back)):
            if back.iloc[i] > cur:
                if i >= NH_MIN:
                    rows.append({"symbol": sym, "old_high": back.iloc[i], "high_date": back.index[i],
                                 "months": i, "room": pct(back.iloc[i], cur)})
                break
    return rows


NEW_HIGH = Scan(
    id="new_high_monthly", title="Multi-year high, below an older peak", cadence="M", provisional=True,
    group=GROUP, run=_new_high_monthly, sort=("months", True),
    columns=[Col("old_high", "Older peak", "num"), Col("high_date", "Peak month", "month"),
             Col("months", "Months since", "int", "Months since price last closed this high"),
             Col("room", "Room to peak %", "pct", "How far the older peak is above the current close")],
    summary="Monthly close above every close of the last 50 months, with an older all-time peak still overhead.",
    looks_for="""<p>This scan is for stocks that peaked in an earlier cycle and have been recovering for years. The current monthly close must be higher than every close of the previous 50 months, just over four years. The scan then looks back up to 15 years for the first month that closed higher, the older peak.</p>
<p>A four-year high is a strong break, but there is still old supply overhead. Stocks already at all-time highs do not appear here; the two scans above cover those.</p>""" + MONTHLY_NOTE,
    how_to_read="<p><b>Room to peak %</b> is how far price can run before it meets the old peak's supply. Large room with a long base is the most interesting combination.</p>",
    caveats="<p>Unlike the other two, this scan does not require the previous month to have been lower. A stock that keeps making new multi-year highs is listed again every month (the <b>New</b> column tells repeats apart).</p>",
)

SCANS = [GLB, MULTIMONTH, NEW_HIGH]
