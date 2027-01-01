"""Static HTML pages for the scan results, served by the reports site under /scans.

Pages: overview.html (every scan + stocks that appear on several lists) and <scan>.html.
Each scan page explains the scan for traders and carries the disclaimer.
"""
import html
import json
from urllib.parse import quote
from datetime import date, datetime

from . import config, data, insights, runner
from .scans import SCANS
from .scans.base import Col

DISCLAIMER = """<b>Disclaimer.</b> These pages are for education and research only. They are not investment advice and not a recommendation to buy, sell or hold any security. The lists are produced automatically by fixed rules from Yahoo Finance end-of-day data, which can be late, incomplete or wrong. Patterns that worked in the past do not guarantee future results. Verify every signal on your own charts, size positions for the risk you can bear, and consult a SEBI-registered investment adviser before investing."""

CADENCE = {"D": "Daily, after the close", "W": "Weekly, after the week's last session",
           "M": "Monthly, after the month's last session"}

SITE_NAME = "YF based scans"

COMMON_HEAD = [Col("symbol", "Stock", "stock"), Col("sector", "Sector", "text"), Col("close", "Close", "num")]
COMMON_TAIL = [Col("ars", "ARS %", "pct", "Outperformance against Nifty since the ARS date")]

CSS = """
:root{--ink:#1c1c1e;--muted:#6e6e73;--line:#e6e6eb;--bg:#fafafa;--card:#fff;--up:#1b7f3b;--down:#b3261e;--tag:#eef0f4;color-scheme:light}
:root[data-theme=dark]{--ink:#f2f2f7;--muted:#9a9aa0;--line:#2a2a2d;--bg:#111113;--card:#18181b;--up:#5bd17f;--down:#ff8a80;--tag:#25262b;color-scheme:dark}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--ink:#f2f2f7;--muted:#9a9aa0;--line:#2a2a2d;--bg:#111113;--card:#18181b;--up:#5bd17f;--down:#ff8a80;--tag:#25262b;color-scheme:dark}}
.theme{display:inline-flex;margin-left:16px;border:1px solid var(--line);border-radius:999px;overflow:hidden;vertical-align:middle}
.theme button{font:inherit;font-size:12px;padding:3px 10px;border:0;background:transparent;color:var(--muted);cursor:pointer}
.theme button[aria-pressed=true]{background:var(--ink);color:var(--bg)}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 -apple-system,system-ui,"Segoe UI",sans-serif;-webkit-font-smoothing:antialiased}
a{color:inherit}
.wrap{max-width:1180px;margin:0 auto;padding:36px 20px 80px}
header{display:flex;align-items:baseline;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:6px}
h1{font-size:22px;margin:0;letter-spacing:-.01em}
nav a{color:var(--muted);font-size:14px;margin-left:16px;text-decoration:none}
nav a:hover{color:var(--ink)}
.sub{color:var(--muted);margin:0 0 22px}
h2{font-size:12px;text-transform:uppercase;letter-spacing:.09em;color:var(--muted);font-weight:600;margin:34px 0 8px}
.explain{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:4px 20px 8px;max-width:820px}
.explain h3{font-size:14px;margin:16px 0 4px}
.explain p,.explain ul{margin:4px 0 8px}
.explain ul{padding-left:20px}
.scroll{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--card)}
table{border-collapse:collapse;width:100%;font-size:13.5px;font-variant-numeric:tabular-nums}
th,td{padding:7px 10px;text-align:right;white-space:nowrap;border-bottom:1px solid var(--line)}
th{font-weight:600;color:var(--muted);cursor:pointer;user-select:none;position:sticky;top:0;background:var(--card)}
th.l,td.l{text-align:left}
th[aria-sort=ascending]::after{content:" ▲"}th[aria-sort=descending]::after{content:" ▼"}
tr:last-child td{border-bottom:0}
td.stock a{font-weight:600;text-decoration:none}td.stock a:hover{text-decoration:underline}
td .nm{display:block;color:var(--muted);font-size:12px;font-weight:400;max-width:220px;overflow:hidden;text-overflow:ellipsis}
.pos{color:var(--up)}.neg{color:var(--down)}
.tag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:999px;background:var(--tag);color:var(--muted);margin-left:6px;vertical-align:1px}
.tag.new{background:var(--up);color:var(--card)}
.empty{color:var(--muted);padding:14px}
.filter{font:inherit;padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink);width:240px;margin:0 0 10px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px}
.card{display:block;text-decoration:none;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.card:hover{border-color:var(--muted)}
.card b{display:block}.card span{color:var(--muted);font-size:13px}
.card .n{float:right;font-size:20px;font-weight:600;color:var(--ink)}
.meta{color:var(--muted);font-size:13px}
.disc{margin-top:44px;padding:14px 16px;border-left:3px solid var(--muted);background:var(--card);color:var(--muted);font-size:13px;max-width:820px}
"""

JS = """
(()=>{const root=document.documentElement,bs=document.querySelectorAll('.theme button');
const show=t=>bs.forEach(b=>b.setAttribute('aria-pressed',b.dataset.t===t));
let cur='system';try{cur=localStorage.getItem('rs-theme')||'system'}catch(e){}show(cur);
bs.forEach(b=>b.addEventListener('click',()=>{const t=b.dataset.t;
  if(t==='system')delete root.dataset.theme;else root.dataset.theme=t;
  try{localStorage.setItem('rs-theme',t)}catch(e){}show(t);}));})();
document.querySelectorAll('table.sort').forEach(t=>{
  t.querySelectorAll('th').forEach((th,i)=>th.addEventListener('click',()=>{
    const desc=th.getAttribute('aria-sort')!=='descending';
    t.querySelectorAll('th').forEach(h=>h.removeAttribute('aria-sort'));
    th.setAttribute('aria-sort',desc?'descending':'ascending');
    const rows=[...t.tBodies[0].rows];
    const key=r=>{const c=r.cells[i];const v=c.dataset.v;return v===undefined?c.textContent.trim().toLowerCase():(v===''?null:+v)};
    rows.sort((a,b)=>{const x=key(a),y=key(b);if(x===null)return 1;if(y===null)return -1;return (x<y?-1:x>y?1:0)*(desc?-1:1)});
    rows.forEach(r=>t.tBodies[0].appendChild(r));
  }));
});
document.querySelectorAll('input.filter').forEach(f=>f.addEventListener('input',()=>{
  const q=f.value.toLowerCase();
  document.querySelectorAll(f.dataset.for+' tbody tr').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(q));
}));
"""


def esc(s):
    return html.escape(str(s))


def nice_date(s, month=False):
    if not s:
        return ""
    d = date.fromisoformat(s)
    return d.strftime("%b %Y") if month else f"{d.day} {d.strftime('%b %Y')}"


def tv(sym):
    return "https://www.stockscans.in/charts/" + quote("NSE:" + sym, safe="")


def cell(col, row, new=False):
    v = row.get(col.key)
    if col.fmt == "stock":
        tag = '<span class="tag new">new</span>' if new else ""
        return (f'<td class="l stock"><a href="{tv(v)}" target="_blank" rel="noopener">{esc(v)}</a>{tag}'
                f'<span class="nm">{esc(row.get("name", ""))}</span></td>')
    if v is None or v == "":
        return '<td data-v=""></td>' if col.fmt not in ("text", "date", "month") else '<td class="l"></td>'
    if col.fmt == "text":
        return f'<td class="l">{esc(v)}</td>'
    if col.fmt in ("date", "month"):
        return f'<td data-v="{v.replace("-", "")}">{nice_date(v, col.fmt == "month")}</td>'
    if col.fmt == "bool":
        return f'<td data-v="{int(bool(v))}">{"✓" if v else ""}</td>'
    if col.fmt == "pct":
        cls = "pos" if v > 0 else "neg" if v < 0 else ""
        return f'<td data-v="{v}" class="{cls}">{v:+.1f}</td>'
    if col.fmt == "int":
        return f'<td data-v="{v}">{int(v):,}</td>'
    return f'<td data-v="{v}">{v:,.2f}</td>'


def table(cols, rows, tid, new=frozenset(), sort=None):
    if sort:
        key, desc = sort
        have = [r for r in rows if r.get(key) is not None]
        rows = sorted(have, key=lambda r: r[key], reverse=desc) + [r for r in rows if r.get(key) is None]
    if not rows:
        return '<div class="scroll"><div class="empty">No stocks match on this date.</div></div>'
    head = "".join(f'<th class="{"l" if c.fmt in ("stock", "text") else ""}" title="{esc(c.tip)}">{esc(c.label)}</th>'
                   for c in cols)
    body = "".join("<tr>" + "".join(cell(c, r, r.get("symbol") in new) for c in cols) + "</tr>" for r in rows)
    return f'<div class="scroll"><table class="sort" id="{tid}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


HEAD_JS = "try{var t=localStorage.getItem('rs-theme');if(t==='light'||t==='dark')document.documentElement.dataset.theme=t}catch(e){}"


def page(title, body):
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>{esc(title if title == SITE_NAME else title + " · " + SITE_NAME)}</title><script>{HEAD_JS}</script><style>{CSS}{insights.CSS}</style></head><body><div class="wrap">{body}
<div class="disc">{DISCLAIMER}</div></div><script>{JS}</script></body></html>"""


def nav():
    theme = ('<span class="theme" role="group" aria-label="Theme">'
             '<button type="button" data-t="system">System</button>'
             '<button type="button" data-t="light">Light</button>'
             '<button type="button" data-t="dark">Dark</button></span>')
    return f'<nav><a href="/scans">All {SITE_NAME}</a><a href="/">Reports</a>{theme}</nav>'


def _symbols(doc):
    return {r["symbol"] for r in doc["rows"]} if doc else set()


def _latest(scan):
    files = runner.dated_results(scan)
    final = runner.read(files[-1]) if files else None
    prev = runner.read(files[-2]) if len(files) > 1 else None
    p = config.RESULTS / scan.id / "provisional.json"
    prov = runner.read(p) if p.exists() else None
    return final, prev, prov


NO_PANEL = {"ars_srs", "sector_strength"}   # leaderboards cover nearly the whole index


def scan_page(scan, final, prev, prov, prof=None):
    cols = COMMON_HEAD + scan.columns + COMMON_TAIL
    ars_date = (final or prov or {}).get("ars_date", "")
    parts = [f"<header><h1>{esc(scan.title)}</h1>{nav()}</header>",
             f'<p class="sub">{esc(scan.summary)}</p>']
    sections = []
    if prov and scan.provisional:
        sections.append(("Forming month · provisional", prov, _symbols(final)))
    if final:
        label = {"D": "Session", "W": "Week ending", "M": "Month ending"}[scan.cadence]
        sections.append((f"{label} {nice_date(final['as_of'])}" + (" · confirmed" if scan.provisional else ""),
                         final, _symbols(prev) if prev else None))
    for i, (label, doc, before) in enumerate(sections):
        new = (_symbols(doc) - before) if before is not None else frozenset()
        tid = f"t{i}"
        parts.append(f'<h2>{esc(label)} · as of {nice_date(doc["as_of"])} · {len(doc["rows"])} stocks</h2>')
        if doc.get("left_out"):
            parts.append(f'<p class="meta">Left out, prices not up to date: {esc(", ".join(doc["left_out"]))}</p>')
        if prof and scan.id not in NO_PANEL:
            parts.append(insights.panel(doc["rows"], prof, len(new) if before is not None else None))
        parts.append(f'<input class="filter" data-for="#{tid}" placeholder="Filter stocks or sectors">')
        parts.append(table(cols, doc["rows"], tid, new, scan.sort))
        for j, t in enumerate(doc.get("extra", [])):
            tcols = [Col(**c) for c in t["columns"]]
            parts.append(f'<h2>{esc(t["title"])}</h2><p class="meta">{esc(t.get("note", ""))}</p>')
            parts.append(table(tcols, t["rows"], f"x{i}{j}"))
    if not sections:
        parts.append('<p class="empty">No results yet. The first run fills this page.</p>')
    newnote = " <b>new</b> marks a stock that was not on the previous list." if sections else ""
    parts.append(f"""<h2>About this scan</h2><div class="explain">
<h3>What it looks for</h3>{scan.looks_for}
<h3>How to read the list</h3>{scan.how_to_read}
<h3>Keep in mind</h3>{scan.caveats}
<p class="meta">Runs: {CADENCE[scan.cadence]}{" (plus a provisional run every evening)" if scan.provisional else ""}.
Universe: {config.UNIVERSE_NAME}. ARS is measured from {nice_date(ars_date)} (first session on or after it).
Click a column to sort; click a stock to open its chart.{newnote}</p></div>""")
    return page(scan.title, "\n".join(parts))


def overview(latest, mdate, data_date):
    ars_date = config.settings()["ars_date"]
    cards = []
    groups = {}
    for scan in SCANS:
        groups.setdefault(scan.group, []).append(scan)
    for g, scans in groups.items():
        items = []
        for scan in scans:
            final, _, prov = latest[scan.id]
            doc = prov if (prov and scan.provisional) else final
            n = len(doc["rows"]) if doc else "–"
            when = (("provisional, " if doc is prov else "") + nice_date(doc["as_of"])) if doc else "not run yet"
            items.append(f'<a class="card" href="/scans/{scan.id}"><span class="n">{n}</span><b>{esc(scan.title)}</b>'
                         f'<span>{esc(when)}</span></a>')
        cards.append(f'<h2>{esc(g)}</h2><div class="cards">{"".join(items)}</div>')

    # Confluence: stocks on two or more signal lists (leaderboards excluded).
    hits, info = {}, {}
    for scan in SCANS:
        if scan.id in ("ars_srs", "sector_strength"):
            continue
        final, _, prov = latest[scan.id]
        doc = prov if (prov and scan.provisional) else final
        for r in (doc or {}).get("rows", []):
            hits.setdefault(r["symbol"], []).append(scan.title + (" (prov.)" if doc is prov else ""))
            info[r["symbol"]] = r
    conf = [{**info[s], "scans": ", ".join(v), "n": len(v)} for s, v in hits.items() if len(v) >= 2]
    ccols = COMMON_HEAD + [Col("n", "Lists", "int"), Col("scans", "Appears on", "text")] + COMMON_TAIL
    conf_html = table(ccols, conf, "conf", sort=("n", True))

    body = f"""<header><h1>{SITE_NAME}</h1>{nav()}</header>
<p class="sub">{len(SCANS)} rule-based scans of the {config.UNIVERSE_NAME} index on Yahoo Finance data, run automatically after the close.
Data through {nice_date(data_date)} · ARS date {nice_date(ars_date)} · sector mapping dated {nice_date(mdate)}.</p>
{"".join(cards)}
<h2>On two or more lists</h2>
<p class="meta">Signals that agree are worth more than any single one: for example a breakout that also shows limevolume and positive ARS.</p>
<input class="filter" data-for="#conf" placeholder="Filter stocks or sectors">
{conf_html}"""
    return page(SITE_NAME, body)


def build():
    config.SITE.mkdir(parents=True, exist_ok=True)
    latest = {s.id: _latest(s) for s in SCANS}
    data_date = max((d["as_of"] for v in latest.values() for d in v if d), default="")
    prof = insights.universe_profile(data.universe())
    for scan in SCANS:
        (config.SITE / f"{scan.id}.html").write_text(scan_page(scan, *latest[scan.id], prof=prof))
    (config.SITE / "overview.html").write_text(overview(latest, data.mapping_date(), data_date))
    manifest = {"generated": datetime.now(data.IST).isoformat(timespec="seconds"), "data_through": data_date,
                "scans": [{"id": s.id, "title": s.title, "group": s.group} for s in SCANS]}
    (config.SITE / "manifest.json").write_text(json.dumps(manifest))
    print(f"site: {len(SCANS) + 1} pages written to {config.SITE}")
