# bharatTrader — TradingView Pine Scripts

Source code of the 24 scripts published on my TradingView profile: <https://www.tradingview.com/u/bharatTrader/#published-scripts>

Most focus on relative strength against a benchmark (NIFTY 50 by default), EMA-based trend structure and volume, for Indian equities.

## Scripts

| Script (TradingView page) | Type | Pine | What it does | File |
|---|---|---|---|---|
| [My Custom Index](https://www.tradingview.com/script/Z3J9Fyuj-My-Custom-Index/) | Indicator | v6 | Build a custom index of up to 10 weighted (or equal-weighted) constituents, with optional benchmark overlay. | [`My_Custom_Index.pine`](indicators/My_Custom_Index.pine) |
| [Unbounded RSI](https://www.tradingview.com/script/OEZCejg0-Unbounded-RSI/) | Indicator | v5 | RSI variant without overbought/oversold bounds: smoothed difference of EMA gains and losses. | [`Unbounded_RSI.pine`](indicators/Unbounded_RSI.pine) |
| [Benchmark, Sector & Stock Performance](https://www.tradingview.com/script/QmUUyBFo-Benchmark-Sector-Stock-Performance/) | Indicator | v5 | Returns of a stock, its sector and the market benchmark from a chosen reference date. | [`Benchmark_Sector_Stock_Performance.pine`](indicators/Benchmark_Sector_Stock_Performance.pine) |
| [Nifty SentiMeter](https://www.tradingview.com/script/zYPgzk2k-Nifty-SentiMeter/) | Indicator | v5 | Colour-coded Nifty 50 sentiment derived from India VIX. | [`Nifty_SentiMeter.pine`](indicators/Nifty_SentiMeter.pine) |
| [LifeCycle Performance](https://www.tradingview.com/script/3Ya89SO5-LifeCycle-Performance/) | Indicator | v6 | Compares the stock's EMA-ribbon phase with the benchmark's to flag out/under-performance. | [`LifeCycle_Performance.pine`](indicators/LifeCycle_Performance.pine) |
| [RS](https://www.tradingview.com/script/ZGGKyBA5-RS/) | Library | v5 | Pine library of relative-strength helpers: ratio, spread, offset RS, equilibrium price, thresholds. | [`RS.pine`](indicators/RS.pine) |
| [Extended Volume With Historical & Realtime Intrabar Profile](https://www.tradingview.com/script/uPfaBbCk-Extended-Volume-With-Historical-Realtime-Intrabar-Profile/) | Indicator | v5 | Volume bars with intrabar (last-N-minutes) volume, daily/weekly averages and realtime rolling volume. | [`Extended_Volume_With_Historical_Realtime_Intrabar_Profile.pine`](indicators/Extended_Volume_With_Historical_Realtime_Intrabar_Profile.pine) |
| [Measure of Relative Strength on Trend Reversal](https://www.tradingview.com/script/8iISKoQj-Measure-of-Relative-Strength-on-Trend-Reversal/) | Indicator | v5 | Measures the symbol's RS vs the benchmark over each benchmark trend leg, with multi-timeframe trend table. | [`Measure_of_Relative_Strength_on_Trend_Reversal.pine`](indicators/Measure_of_Relative_Strength_on_Trend_Reversal.pine) |
| [Fixed Reference Ratio Charts (RSWarriors(R))](https://www.tradingview.com/script/5gurMNhe-Fixed-Reference-Ratio-Charts-RSWarriors-R/) | Indicator | v6 | Ratio chart vs a benchmark from a fixed reference date, with all-time-high and rising-ratio bubbles. | [`Fixed_Reference_Ratio_Charts_RSWarriors_R.pine`](indicators/Fixed_Reference_Ratio_Charts_RSWarriors_R.pine) |
| [Price - Mean Reversion Expansion](https://www.tradingview.com/script/fUL2vFoP-Price-Mean-Reversion-Expansion/) | Indicator | v6 | Histogram of price expansion/reversion from a 20/50/100/200 EMA set, with envelope and trend table. | [`Price_Mean_Reversion_Expansion.pine`](indicators/Price_Mean_Reversion_Expansion.pine) |
| [Mean Angles](https://www.tradingview.com/script/diyR2mV1-Mean-Angles/) | Indicator | v6 | Plots the slope angles (arctan) of several moving averages to read short/medium/long trend. | [`Mean_Angles.pine`](indicators/Mean_Angles.pine) |
| [Multiple EMAs](https://www.tradingview.com/script/YOtuXoeM-Multiple-EMAs/) | Indicator | v5 | Up to five EMAs plus a fixed-timeframe EMA, deviation labels, pocket pivots and tight closes. | [`Multiple_EMAs.pine`](indicators/Multiple_EMAs.pine) |
| [Public & Pro Action](https://www.tradingview.com/script/R9iKLUAp-Public-Pro-Action/) | Indicator | v4 | Larry Williams' public (gap) vs professional (open-to-close) action, smoothed. | [`Public_Pro_Action.pine`](indicators/Public_Pro_Action.pine) |
| [Adaptive and Static Relative Strength Overlay](https://www.tradingview.com/script/0riKBV29-Adaptive-and-Static-Relative-Strength-Overlay/) | Indicator | v4 | Colours price bars by adaptive and static relative strength vs a benchmark. | [`Adaptive_and_Static_Relative_Strength_Overlay.pine`](indicators/Adaptive_and_Static_Relative_Strength_Overlay.pine) |
| [Multiple EMAs - Variable lengths](https://www.tradingview.com/script/1ut5sa9W-Multiple-EMAs-Variable-lengths/) | Indicator | v4 | EMA cluster that switches to a different set of lengths on intraday timeframes. | [`Multiple_EMAs_Variable_lengths.pine`](indicators/Multiple_EMAs_Variable_lengths.pine) |
| [Blast Off With BB](https://www.tradingview.com/script/2zIXGjM8-Blast-Off-With-BB/) | Indicator | v4 | Larry Williams' Blast Off candles with optional Bollinger Bands. | [`Blast_Off_With_BB.pine`](indicators/Blast_Off_With_BB.pine) |
| [Swing Points](https://www.tradingview.com/script/GBU3j5iW-Swing-Points/) | Indicator | v4 | Marks short-term and intermediate-term swing highs and lows. | [`Swing_Points.pine`](indicators/Swing_Points.pine) |
| [Fixed Reference Relative Strength](https://www.tradingview.com/script/vxPLuImA-Fixed-Reference-Relative-Strength/) | Indicator | v6 | RS measured from a fixed reference date, alongside a static-lookback RS. | [`Fixed_Reference_Relative_Strength.pine`](indicators/Fixed_Reference_Relative_Strength.pine) |
| [Quad Relative Strength](https://www.tradingview.com/script/h3Gld9pW-Quad-Relative-Strength/) | Indicator | v4 | Four relative-strength lines of different lookbacks in one pane. | [`Quad_Relative_Strength.pine`](indicators/Quad_Relative_Strength.pine) |
| [Equilibrium Price for Relative Strength](https://www.tradingview.com/script/SMZFSp1Z-Equilibrium-Price-for-Relative-Strength/) | Indicator | v6 | Plots the price at which the stock's RS vs the benchmark would be zero. | [`Equilibrium_Price_for_Relative_Strength.pine`](indicators/Equilibrium_Price_for_Relative_Strength.pine) |
| [Near & Far Relative Strength](https://www.tradingview.com/script/yGDfwjSt-Near-Far-Relative-Strength/) | Indicator | v6 | Static (near) and adaptive (far, from a reference date) relative strength, with alerts. | [`Near_Far_Relative_Strength.pine`](indicators/Near_Far_Relative_Strength.pine) |
| [Relative chart analysis using arithmetic operators](https://www.tradingview.com/script/EREjXLut-Relative-chart-analysis-using-arithmetic-operators/) | Indicator | v4 | Spread chart of symbol vs benchmark using /, +, -, * or 1/N, as line or candles. | [`Relative_chart_analysis_using_arithmetic_operators.pine`](indicators/Relative_chart_analysis_using_arithmetic_operators.pine) |
| [Comparative Relative Strength of a stock](https://www.tradingview.com/script/GdRpXcZ0-Comparative-Relative-Strength-of-a-stock/) | Indicator | v5 | Comparative RS line/candles vs NIFTY 50 with CRS score and trend-pattern table. | [`Comparative_Relative_Strength_of_a_stock.pine`](indicators/Comparative_Relative_Strength_of_a_stock.pine) |
| [Relative Strength of a stock](https://www.tradingview.com/script/OhSlks3B-Relative-Strength-of-a-stock/) | Indicator | v6 | Classic RS vs a benchmark (default NIFTY 50) with reference label, mean and price-confirmation bubbles. | [`Relative_Strength_of_a_stock.pine`](indicators/Relative_Strength_of_a_stock.pine) |

## Central concepts

The one idea behind each script, and how to read it.

Many of the relative strength (RS) scripts share this formula, where *ref* is an earlier bar:

```
RS = (stock / stock[ref]) / (benchmark / benchmark[ref]) - 1
```

Above 0 the stock has beaten the benchmark since *ref*; below 0 it has lagged. The scripts differ mainly in how *ref* is chosen: **static** RS (SRS) looks back a fixed number of bars, so *ref* moves forward with each bar, while **adaptive** RS (ARS) is normally anchored to a meaningful date, such as a market top or bottom.

### Relative strength from a reference point

- **[Relative Strength of a stock](indicators/Relative_Strength_of_a_stock.pine)**: *Is the stock beating the benchmark over a fixed lookback?* Plots static RS (default 123 bars) around a zero line. Bubbles show whether price agrees: green when price is above its rising SMA, red when it is below a falling one.
- **[Fixed Reference Relative Strength](indicators/Fixed_Reference_Relative_Strength.pine)**: *Who has led since a specific market event?* Anchors RS to a date you choose, so every stock is judged from the same starting point. Static RS is drawn alongside, and a threshold (default 0.2) marks when outperformance becomes substantial.
- **[Near & Far Relative Strength](indicators/Near_Far_Relative_Strength.pine)**: *Do the static and anchored views agree?* Both above zero means strength on both measures; a split shows leadership changing. Adds configurable threshold alerts.
- **[Quad Relative Strength](indicators/Quad_Relative_Strength.pine)**: *Is the strength consistent across horizons?* Plots static RS over four lookbacks (115, 248, 502 and 858 bars). All four above zero is durable leadership; only the shortest above zero is a recent improvement.
- **[Adaptive and Static Relative Strength Overlay](indicators/Adaptive_and_Static_Relative_Strength_Overlay.pine)**: *RS read directly from the price bars.* Blue when both ARS and SRS are positive, maroon when neither is, orange when they disagree. Here both use a bar count (76 and 123), so set the ARS length to match your reference date.
- **[Equilibrium Price for Relative Strength](indicators/Equilibrium_Price_for_Relative_Strength.pine)**: *RS expressed as a price.* Solves the formula for RS = 0, giving the price at which the stock would exactly match the benchmark since the reference date. Price above the line is outperforming, and the gap shows the cushion.
- **[RS](indicators/RS.pine)** (library): *Reusable RS building blocks.* Exports ratio, spread, RS between two offsets, equilibrium price and threshold crosses, so other scripts can share one definition.

### Ratio charts and performance comparison

- **[Comparative Relative Strength of a stock](indicators/Comparative_Relative_Strength_of_a_stock.pine)**: *The ratio line has a trend of its own.* Plots stock ÷ benchmark with no reference point, so direction matters rather than level. The CRS score counts consecutive bars of a rising (+) or falling (−) ratio average, and the pattern string shows recent bars as G, R or S (sideways).
- **[Fixed Reference Ratio Charts (RSWarriors(R))](indicators/Fixed_Reference_Ratio_Charts_RSWarriors_R.pine)**: *The ratio chart measured against its value on a chosen date.* Above the reference line, the stock has outperformed since then. Orange bubbles mark a new high in the ratio over the loaded history, blue ones a ratio that has risen for several bars in a row.
- **[Relative chart analysis using arithmetic operators](indicators/Relative_chart_analysis_using_arithmetic_operators.pine)**: *Combine two symbols into one chart.* Division shows relative strength, subtraction a spread, addition a combined value and multiplication a product (for example, currency conversion). `1/N` inverts the chart, a way to check your bias by viewing it upside down.
- **[Benchmark, Sector & Stock Performance](indicators/Benchmark_Sector_Stock_Performance.pine)**: *Top-down leadership.* Compares % returns of market, sector and stock from one date. The strongest alignment is stock > sector > market. Normalized mode subtracts the market's return, leaving only the excess.
- **[Measure of Relative Strength on Trend Reversal](indicators/Measure_of_Relative_Strength_on_Trend_Reversal.pine)**: *How does the stock behave in each leg of the market?* The slope of the benchmark's EMA splits history into up-legs and other legs, and RS restarts at each switch. Stocks that hold up while the benchmark is weak are candidates to lead the next upswing. A table shows benchmark, stock and RS direction across timeframes.
- **[LifeCycle Performance](indicators/LifeCycle_Performance.pine)**: *Compare trend phases, not returns.* Stock and benchmark are each classed as above, inside or below their 20/50/100/200 EMAs. The colour combines the two: a stock above all its EMAs is always most bullish, and one inside its EMAs is bullish if the benchmark is below its own but bearish if the benchmark is above.
- **[My Custom Index](indicators/My_Custom_Index.pine)**: *Track a theme as if it were one instrument.* Averages the prices of up to 10 stocks by weight, rescaling the weights when a stock has no data yet. Weights apply to price, not returns, so high-priced stocks have more influence, and the index can jump when a constituent joins (marked with a diamond).

### Trend and moving averages

- **[Multiple EMAs](indicators/Multiple_EMAs.pine)**: *Trend structure plus signs of accumulation.* Shows where price sits in a 20/50/100/200/400 EMA stack and how stretched it is from each. Pocket pivots flag up-bars whose volume beats recent down-bar volume while price stays close to its EMA; tight closes flag price contraction.
- **[Multiple EMAs - Variable lengths](indicators/Multiple_EMAs_Variable_lengths.pine)**: *The right EMA lengths depend on the timeframe.* Uses 50 to 400 on daily and higher charts and switches automatically to 20 to 400 on intraday ones.
- **[Mean Angles](indicators/Mean_Angles.pine)**: *Trend strength is the slope of the average.* Converts each average's slope into an angle: above zero is rising, and further from zero is steeper. Angles depend on the price level, so compare them over time on one symbol, not between symbols.
- **[Price - Mean Reversion Expansion](indicators/Price_Mean_Reversion_Expansion.pine)**: *Averages alternate between converging and spreading apart.* The histogram is the % gap between the highest and lowest of the 20/50/100/200 EMAs: growing means the trend is expanding, shrinking means it is reverting. Lime is price above all four, red below all four, blue in between.

### Price action and momentum

- **[Swing Points](indicators/Swing_Points.pine)**: *Market structure built in layers.* A short-term high is a bar with lower highs on both sides, ignoring inside bars. An intermediate-term high is a short-term high with lower short-term highs on both sides. Lows mirror this. Points are confirmed only after later bars form.
- **[Blast Off With BB](indicators/Blast_Off_With_BB.pine)**: *Indecision often comes before a large move.* Flags candles whose body is at most 20% of their range. It suggests that a move may be coming, not its direction; lime marks those that follow a run of rising closes, and Bollinger Bands add volatility context.
- **[Public & Pro Action](indicators/Public_Pro_Action.pine)**: *The open reflects the public, the close the professionals.* Compares the averaged overnight move (previous close − open, so a gap up is negative) with the averaged open-to-close move. A rising Pro line suggests buying during the session.
- **[Unbounded RSI](indicators/Unbounded_RSI.pine)**: *RSI without the 0–100 ceiling.* Plots smoothed average gain minus average loss, so strong trends do not flatten out at an extreme. Above zero gains dominate; crosses of the signal line show momentum shifting. Values are in price units, so they are not comparable between symbols.

### Volume and sentiment

- **[Extended Volume With Historical & Realtime Intrabar Profile](indicators/Extended_Volume_With_Historical_Realtime_Intrabar_Profile.pine)**: *When volume arrives matters as much as how much.* Separates the volume traded in the last minutes of the day (default 30), where a surge may point to institutional activity, and compares total volume with daily and weekly averages. Intrabar figures are approximate.
- **[Nifty SentiMeter](indicators/Nifty_SentiMeter.pine)**: *Volatility as a gauge of fear.* Colours the market by India VIX level: green below 16 (calm), blue from 16 to 20, red at 20 or more (fear). A second band shows whether the 11-bar VIX average is rising (red) or falling (green).

## Using a script

1. Open TradingView and the **Pine Editor** (bottom panel of a chart).
2. Create a new indicator, replace its contents with the `.pine` file's code, and click **Add to chart**.

Or add the published version directly from its TradingView page (links above).

## Licence

These scripts are published under the [Mozilla Public License 2.0](https://mozilla.org/MPL/2.0/), as stated in their headers. © bharatTrader.
