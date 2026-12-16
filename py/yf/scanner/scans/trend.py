"""Trend and momentum scans: has the trend turned or started to expand?"""
import numpy as np
import pandas as pd

from ..indicators import ema, heikin_ashi, pct, rsi
from .base import Col, Scan

GROUP = "Trend and momentum"


# ---------------------------------------------------------------- green dot (EMA ribbon expansion)

GD_EMAS, GD_SIGNAL, GD_LOOKBACK, GD_MIN_BARS = (20, 50, 100, 200), 7, 5, 60


def _ribbon(close):
    e = pd.concat([ema(close, n, adjust=True) for n in GD_EMAS], axis=1)
    lowest, highest = e.min(axis=1), e.max(axis=1)
    delta = (highest - lowest) / lowest
    sig = delta.ewm(span=GD_SIGNAL).mean()
    cross_up = (delta > sig) & (delta.shift(1) < sig.shift(1))
    cross_down = (delta < sig) & (delta.shift(1) > sig.shift(1))
    return pd.DataFrame({"Close": close, "highest": highest, "delta": delta,
                         "up": cross_up, "down": cross_down})


def _green_dot(freq):
    def run(ctx):
        rows = []
        for sym in ctx.stocks(freq, GD_MIN_BARS):
            r = _ribbon(ctx.bars(sym, freq)["Close"]).iloc[-GD_LOOKBACK:]
            on, when, spread = False, None, None
            for idx, x in r.iterrows():
                if x["up"] and x["Close"] > x["highest"]:
                    on, when, spread = True, idx, x["delta"] * 100
                if on and x["down"]:
                    on = False
            if on:
                rows.append({"symbol": sym, "dot_date": when, "spread": spread,
                             "bars_ago": len(r) - 1 - r.index.get_loc(when)})
        return rows
    return run


def _green_dot_scan(freq):
    unit = "day" if freq == "D" else "week"
    return Scan(
        id=f"green_dot_{'daily' if freq == 'D' else 'weekly'}",
        title=f"Green dot ({'daily' if freq == 'D' else 'weekly'})", cadence=freq, group=GROUP,
        run=_green_dot(freq), sort=("bars_ago", False),
        columns=[Col("dot_date", "Green dot on", "date"), Col("bars_ago", f"{unit.title()}s ago", "int"),
                 Col("spread", "EMA spread %", "num", "Gap between the highest and lowest of the 20/50/100/200 EMAs, as % of the lowest")],
        summary=f"Price above all four EMAs (20/50/100/200) as the gap between them starts widening again, within the last {GD_LOOKBACK} {unit}s.",
        looks_for=f"""<p>Trends breathe: the moving averages squeeze together while a stock rests (reversion), then fan out when it trends (expansion). This scan catches the moment expansion restarts.</p>
<ul><li>It draws the 20, 50, 100 and 200-period EMAs on {'daily' if freq == 'D' else 'weekly'} candles and measures the <b>spread</b> between the highest and the lowest of them.</li>
<li>A <b>green dot</b> prints when the spread crosses above its own 7-period average (it has started widening) while the close is above all four EMAs.</li>
<li>A stock appears if a green dot printed in the last {GD_LOOKBACK} {unit}s and the spread has not crossed back down since.</li></ul>""",
        how_to_read="<p>A dot after a long squeeze (small spread) is the classic start of a new leg. A dot when the spread is already wide is a trend that is accelerating, which is later and riskier. Daily dots are entries; weekly dots tell you the larger trend agrees.</p>",
        caveats=f"<p>The 200-period EMA needs long history to settle, so the scan needs at least {GD_MIN_BARS} candles and is less reliable for recent listings.</p>",
    )


GREEN_DOT_D = _green_dot_scan("D")
GREEN_DOT_W = _green_dot_scan("W")


# ---------------------------------------------------------------- Heikin-Ashi monthly reversal

def _ha_reversal(ctx):
    rows = []
    for sym in ctx.stocks("M", 7):
        m = ctx.bars(sym, "M")
        ha = heikin_ashi(m).iloc[-7:]
        red = (ha["HA_Close"] < ha["HA_Open"]).to_numpy()
        if red[:5].all() and not red[5:].any() and (ha["HA_Close"].iloc[5:] > ha["HA_Open"].iloc[5:]).all():
            v = m["Volume"].iloc[-7:]
            rows.append({"symbol": sym, "vol_vs_red": pct(v.iloc[-2:].mean(), v.iloc[:5].mean()),
                         "from_red_low": pct(m["Close"].iloc[-1], m["Low"].iloc[-7:-2].min())})
    return rows


HA_REVERSAL = Scan(
    id="ha_reversal", title="Heikin-Ashi monthly reversal", cadence="M", provisional=True, group=GROUP,
    run=_ha_reversal,
    columns=[Col("vol_vs_red", "Volume vs red months %", "pct", "Average volume of the two green months against the five red ones"),
             Col("from_red_low", "Above the decline's low %", "pct")],
    summary="Five red monthly Heikin-Ashi candles followed by two green ones: a long decline that has turned.",
    looks_for="""<p>Heikin-Ashi candles average each bar with the one before, which smooths out noise. On monthly candles that makes a trend change unusually clean to see.</p>
<p>A stock appears when its last seven monthly Heikin-Ashi candles are five red (a five-month decline) followed by two green (the trend has turned up for two months).</p>""",
    how_to_read="<p>This is a reversal alert, not an entry. Confirm it on weekly and daily charts with price action, look for volume coming in (<b>Volume vs red months</b> above 0% means the green months traded more), and check relative strength against Nifty and the sector.</p>",
    caveats="<p>Monthly Heikin-Ashi lags: by the time two green candles print, price is often well off the low (see <b>Above the decline's low</b>). The provisional list can change until the month closes.</p>",
)


# ---------------------------------------------------------------- weekly RSI 60 breakout

RSI_LEVEL, VS_LEN, VS_MULT, RATIO_LEN = 60, 10, 2.5, 21


def _weekly_rsi(ctx):
    bw = ctx.bench_bars("W")["Close"]
    rows = []
    for sym in ctx.stocks("W", 30):
        w = ctx.bars(sym, "W")
        r = rsi(w["Close"], 14)
        if not (r.iloc[-2] <= RSI_LEVEL < r.iloc[-1]):
            continue
        close = w["Close"]
        atr = (w["High"] - w["Low"]).abs().rolling(VS_LEN).mean()
        direction = np.where(close.diff() > 0, 1, -1)
        volstop = close - direction * atr * VS_MULT
        e20 = ema(close, 20, min_periods=20)
        wk = close.index.to_period("W-FRI")
        ratio = pd.Series(close.to_numpy(), index=wk) / pd.Series(bw.to_numpy(), index=bw.index.to_period("W-FRI"))
        ratio = ratio.reindex(wk).dropna()
        ratio_avg = ratio.rolling(RATIO_LEN).mean()
        last = close.iloc[-1]
        rows.append({"symbol": sym, "rsi": r.iloc[-1], "volstop": volstop.iloc[-1],
                     "above_volstop": bool(last > volstop.iloc[-1]), "ema20": e20.iloc[-1],
                     "above_ema20": bool(last > e20.iloc[-1]),
                     "rs_rising": bool(len(ratio_avg) and ratio.iloc[-1] > ratio_avg.iloc[-1])})
    return rows


WEEKLY_RSI = Scan(
    id="weekly_rsi_volstop", title="Weekly RSI crosses 60", cadence="W", group=GROUP, run=_weekly_rsi,
    columns=[Col("rsi", "RSI(14)", "num"), Col("volstop", "VolStop", "num"),
             Col("above_volstop", "Above VolStop", "bool"), Col("ema20", "20-week EMA", "num"),
             Col("above_ema20", "Above EMA", "bool"),
             Col("rs_rising", "RS rising", "bool", "Price ratio to Nifty above its 21-week average")],
    summary="Weekly RSI(14) crossing above 60, with the VolStop, 20-week EMA and relative strength checks alongside.",
    looks_for="""<p>On weekly candles, RSI above 60 is the bullish zone. Stocks that repeatedly find support around 60 and push back above it, helped by a sector tailwind or strong fundamentals, tend to give long moves. A stock appears in the week its RSI(14) crosses from 60 or below to above 60.</p>
<p>Three checks are shown with it:</p>
<ul><li><b>VolStop (10, 2.5)</b>: a volatility trailing stop; price should be above it.</li>
<li><b>20-week EMA</b>: price should be above it.</li>
<li><b>RS rising</b>: the price ratio to Nifty is above its 21-week average, so the stock is outperforming over roughly five months.</li></ul>""",
    how_to_read="<p>The strongest candidates tick all three boxes. For exits, a break of VolStop or of the 20-week EMA is the signal; some traders book half on the first break and the rest on the second.</p>",
    caveats="<p>RSI crosses are frequent in choppy markets. Check where the RSI came from: a cross after a dip that held around 40 to 50 is stronger than one after a deep oversold reading.</p>",
)

SCANS = [GREEN_DOT_D, GREEN_DOT_W, HA_REVERSAL, WEEKLY_RSI]
