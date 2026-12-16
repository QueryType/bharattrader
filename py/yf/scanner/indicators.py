"""Indicator helpers shared by the scans (pandas only, no TA library)."""
import numpy as np
import pandas as pd


def ema(s, n, adjust=False, min_periods=0):
    return s.ewm(span=n, adjust=adjust, min_periods=min_periods).mean()


def rsi(close, n=14):
    """Wilder's RSI, the same formula as the `ta` package the old script used."""
    diff = close.diff()
    up = diff.clip(lower=0).ewm(alpha=1 / n, min_periods=n, adjust=False).mean()
    down = (-diff.clip(upper=0)).ewm(alpha=1 / n, min_periods=n, adjust=False).mean()
    rs = up / down
    return 100 - 100 / (1 + rs)


def heikin_ashi(df):
    """Heikin-Ashi candles: HA_Open, HA_Close, HA_High, HA_Low."""
    ha_close = (df["Open"] + df["High"] + df["Low"] + df["Close"]) / 4
    ha_open = np.empty(len(df))
    ha_open[0] = (df["Open"].iloc[0] + df["Close"].iloc[0]) / 2
    hc = ha_close.to_numpy()
    for i in range(1, len(df)):
        ha_open[i] = (ha_open[i - 1] + hc[i - 1]) / 2
    out = pd.DataFrame({"HA_Open": ha_open, "HA_Close": hc}, index=df.index)
    out["HA_High"] = pd.concat([out["HA_Open"], out["HA_Close"], df["High"]], axis=1).max(axis=1)
    out["HA_Low"] = pd.concat([out["HA_Open"], out["HA_Close"], df["Low"]], axis=1).min(axis=1)
    return out


def pct(a, b):
    """Percentage change from b to a."""
    return (a / b - 1) * 100 if b else None
