"""A small summary panel above each scan's list: headline numbers, sector mix and market-cap mix.

Each mix is shown against the whole index, so the reader can see what the scan is
over-picking (a sector at 30% of the list but 6% of the index is the story).
Charts are inline SVG, coloured through CSS variables, so they follow the page theme.
"""
import html
import statistics

import pandas as pd

TIERS = ["Large", "Mid", "Small", "Micro"]
TIER_NOTE = "Market-cap tiers by rank in the index: Large 1–100, Mid 101–250, Small 251–500, Micro beyond."
TOP_SECTORS = 8

CSS = """
:root{--bar:#257de0;--cap1:#0e3d7e;--cap2:#1b64be;--cap3:#338ced;--cap4:#84b9f3;--cap0:#c7c7cc}
:root[data-theme=dark]{--bar:#338ced;--cap1:#cce3fd;--cap2:#84b9f3;--cap3:#338ced;--cap4:#1757ac;--cap0:#3a3a3e}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bar:#338ced;--cap1:#cce3fd;--cap2:#84b9f3;--cap3:#338ced;--cap4:#1757ac;--cap0:#3a3a3e}}
.ins{display:flex;flex-wrap:wrap;gap:12px;margin:4px 0 14px}
.tile,.chart{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px}
.tiles{display:flex;flex-wrap:wrap;gap:12px;width:100%}
.tile{min-width:130px;flex:1}
.tile b{display:block;font-size:22px;font-weight:600;font-variant-numeric:tabular-nums;line-height:1.2}
.tile span{color:var(--muted);font-size:12.5px}
.chart{flex:1 1 360px;max-width:560px}
.chart h4{margin:0 0 2px;font-size:13px}
.chart .meta{margin:0 0 6px;font-size:12px}
.chart svg{display:block;width:100%;height:auto;overflow:visible}
.chart text{font-size:12px;fill:var(--ink)}
.chart text.mu{fill:var(--muted)}
.chart .row:hover text{font-weight:600}
.chart .hit{fill:transparent}
.bar{fill:var(--bar)}
.tick{stroke:var(--ink);stroke-width:2}
.c1{fill:var(--cap1)}.c2{fill:var(--cap2)}.c3{fill:var(--cap3)}.c4{fill:var(--cap4)}.c0{fill:var(--cap0)}
.capleg{width:100%;border-collapse:collapse;font-size:12.5px;margin-top:6px;font-variant-numeric:tabular-nums}
.capleg td{padding:2px 6px;text-align:right;border:0}
.capleg td:first-child{text-align:left}
.capleg th{font-weight:500;color:var(--muted);text-align:right;padding:2px 6px;border:0;position:static;background:none;cursor:default}
.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.lg{display:inline-flex;align-items:center;gap:5px;margin-right:14px;color:var(--muted);font-size:12px}
.lg i{display:inline-block;width:12px;height:8px;border-radius:2px;background:var(--bar)}
.lg u{display:inline-block;width:2px;height:12px;background:var(--ink)}
"""


def esc(s):
    return html.escape(str(s))


def universe_profile(uni):
    """Per-symbol sector and cap tier, plus the index's own shares to compare against."""
    u = uni.copy()
    rank = u["mcap_cr"].rank(ascending=False, method="first")
    u["tier"] = pd.cut(rank, [0, 100, 250, 500, float("inf")], labels=TIERS).astype(object)
    u["tier"] = u["tier"].where(u["mcap_cr"].notna(), "Unknown")
    n = len(u)
    return {
        "sector": dict(zip(u["symbol"], u["sector"])),
        "tier": dict(zip(u["symbol"], u["tier"])),
        "sector_share": (u["sector"].value_counts() / n * 100).to_dict(),
        "tier_share": (u["tier"].value_counts() / n * 100).to_dict(),
    }


def _bar_path(x, y, w, h, r=4):
    """Bar anchored at x (square end) with a rounded data end on the right."""
    if w <= r:
        return f'<rect x="{x}" y="{y}" width="{max(w, 1):.1f}" height="{h}" rx="1"/>'
    return (f'<path d="M{x},{y} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r} '
            f'a{r},{r} 0 0 1 -{r},{r} h-{w - r:.1f} z"/>')


def sector_chart(rows, prof):
    n = len(rows)
    counts = pd.Series([r.get("sector") or "Unknown" for r in rows]).value_counts()
    top = counts.iloc[:TOP_SECTORS]
    items = [(s, int(c), c / n * 100, prof["sector_share"].get(s, 0.0)) for s, c in top.items()]
    rest = counts.iloc[TOP_SECTORS:]
    if len(rest):
        items.append((f"Other ({len(rest)} sector{'s' if len(rest) > 1 else ''})", int(rest.sum()), rest.sum() / n * 100, None))
    label_w, bar_w, val_w, row_h = 168, 210, 74, 22
    width = label_w + bar_w + val_w
    # "Other" (ushare None) is text only, so a long tail cannot flatten the named sectors.
    xmax = max([i[2] for i in items if i[3] is not None] + [i[3] or 0 for i in items]) or 1
    sx = lambda v: v / xmax * bar_w  # noqa: E731
    out = []
    for k, (name, c, share, ushare) in enumerate(items):
        y = k * row_h
        short = name if len(name) <= 24 else name[:23] + "…"
        tip = f"{name}: {c} of {n} stocks ({share:.0f}%)" + (f"; {ushare:.1f}% of the index" if ushare is not None else "")
        tick = (f'<line class="tick" x1="{label_w + sx(ushare):.1f}" x2="{label_w + sx(ushare):.1f}" '
                f'y1="{y + 3}" y2="{y + 19}"/>') if ushare is not None else ""
        out.append(f'<g class="row"><title>{esc(tip)}</title><rect class="hit" x="0" y="{y}" width="{width}" height="{row_h}"/>'
                   f'<text x="0" y="{y + 15}">{esc(short)}</text>'
                   + (f'<g class="bar">{_bar_path(label_w, y + 6, sx(share), 10)}</g>{tick}' if ushare is not None else
                      f'<text class="mu" x="{label_w}" y="{y + 15}">smaller groups, not drawn</text>') +
                   f'<text class="mu" x="{label_w + bar_w + 8}" y="{y + 15}">{c} · {share:.0f}%</text></g>')
    h = len(items) * row_h
    return (f'<div class="chart"><h4>Sectors in this list</h4>'
            f'<p class="meta"><span class="lg"><i></i>Share of this list</span><span class="lg"><u></u>Share of the index</span></p>'
            f'<svg viewBox="0 -2 {width} {h + 4}" style="max-width:{width}px" role="img" aria-label="Sector mix of this list compared with the index">{"".join(out)}</svg></div>')


def cap_chart(rows, prof):
    n = len(rows)
    tiers = TIERS + (["Unknown"] if any(prof["tier"].get(r["symbol"], "Unknown") == "Unknown" for r in rows) else [])
    cls = {"Large": "c1", "Mid": "c2", "Small": "c3", "Micro": "c4", "Unknown": "c0"}
    lst = pd.Series([prof["tier"].get(r["symbol"], "Unknown") for r in rows]).value_counts()
    share = {t: lst.get(t, 0) / n * 100 for t in tiers}
    ushare = {t: prof["tier_share"].get(t, 0.0) for t in tiers}
    label_w, bar_w, bar_h, gap = 72, 330, 16, 2
    width = label_w + bar_w

    def stack(y, shares, label):
        segs, x = [], label_w
        visible = [t for t in tiers if shares[t] > 0]
        for t in visible:
            w = shares[t] / 100 * bar_w
            seg_w = max(w - (gap if t != visible[-1] else 0), 0.5)
            segs.append(f'<rect class="{cls[t]}" x="{x:.1f}" y="{y}" width="{seg_w:.1f}" height="{bar_h}">'
                        f'<title>{label}: {t} {shares[t]:.0f}%</title></rect>')
            x += w
        return (f'<clipPath id="cp{y}"><rect x="{label_w}" y="{y}" width="{bar_w}" height="{bar_h}" rx="4"/></clipPath>'
                f'<text x="0" y="{y + 12}">{label}</text><g clip-path="url(#cp{y})">{"".join(segs)}</g>')

    svg = (f'<svg viewBox="0 0 {width} 46" style="max-width:{width}px" role="img" aria-label="Market-cap mix of this list compared with the index">'
           f'{stack(2, share, "This list")}{stack(28, ushare, "Index")}</svg>')
    legend = "".join(f'<tr><td><span class="sw {cls[t]}"></span>{t}</td><td>{int(lst.get(t, 0))}</td>'
                     f'<td>{share[t]:.0f}%</td><td>{ushare[t]:.0f}%</td></tr>' for t in tiers)
    return (f'<div class="chart"><h4>Market-cap mix</h4><p class="meta">{TIER_NOTE}</p>{svg}'
            f'<table class="capleg"><tr><th></th><th>Stocks</th><th>This list</th><th>Index</th></tr>{legend}</table></div>')


def tiles(rows, new_count):
    n = len(rows)
    ars = [r["ars"] for r in rows if r.get("ars") is not None]
    pos = sum(1 for a in ars if a > 0)
    t = [(f"{n}", "stocks on the list")]
    if new_count is not None:
        t.append((f"{new_count}", "new since the previous list"))
    if ars:
        t.append((f"{pos / len(ars) * 100:.0f}%", f"beating Nifty since the ARS date ({pos} of {len(ars)})"))
        t.append((f"{statistics.median(ars):+.0f}%", "median ARS"))
    return '<div class="tiles">' + "".join(f'<div class="tile"><b>{a}</b><span>{esc(b)}</span></div>' for a, b in t) + "</div>"


def panel(rows, prof, new_count=None, min_rows=3):
    if len(rows) < min_rows:
        return ""
    return f'<div class="ins">{tiles(rows, new_count)}{sector_chart(rows, prof)}{cap_chart(rows, prof)}</div>'
