"""The federal home page (Clay Studio design): writes output/index.html and output/data.json.

The page itself is scripts/clay/index.html; it draws the clay relief map in the browser from data.json.
Riding shapes, land, lakes, province outlines and city spots never change from one refresh to the next, so they
are kept ready-made in scripts/clay/geo.json (same projection as the terrain picture scripts/clay/relief.webp
and the sea mask scripts/clay/water.webp). Each refresh only adds the day's figures:
  * each riding's MP, 2025 result, grants since the election, contracts, megacontracts, budget items and
    its estimated share of the latest budget (from the Budget by riding page's payload);
  * the latest-spending feed: newest published grants (ledger first_seen) and the newest contracts;
  * X handles for the posts (data/x_handles.json).
Standard library only, like the rest of the build.
"""
import csv
import gzip
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "output"
CLAY = ROOT / "scripts" / "clay"


def _budget_key(item):
    digits = "".join(ch for ch in item.get("budget", "") if ch.isdigit())
    return int(digits or 0)


def latest_feed(con):
    """Newest records first: grants by the day they were first published, contracts by their date."""
    led = DATA / "ledger" / "federal_grants_since_election.csv.gz"
    grants = []
    if led.exists():
        with gzip.open(led, "rt", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("in_source") != "1" or r.get("flag") or not r.get("riding"):
                    continue
                try:
                    v = float(r.get("value") or 0)
                except ValueError:
                    continue
                if v < 25000:
                    continue
                title = r.get("title") or ""
                what = title if title and not title.strip().isdigit() and len(title) > 6 else r.get("program", "")
                grants.append(dict(k="g", d=r.get("first_seen") or r.get("start", ""), v=round(v), who=r.get("recipient", ""), city=r.get("city", ""),
                                   prov=r.get("prov", ""), dept=r.get("dept", ""), what=what[:160], prog=(r.get("program") or "")[:120], rid=r["riding"],
                                   url=f"https://search.open.canada.ca/grants/record/{r['org']}%2C{r['ref']}%2Ccurrent"))
    grants.sort(key=lambda x: (x["d"], x["v"]), reverse=True)
    cs = []
    for num, c in con.get("ridings", {}).items():
        for t in c.get("top_contracts", []):
            if t.get("flag"):
                continue
            cs.append(dict(k="c", d=t.get("date", ""), v=round(t["v"]), who=t.get("who", ""), city=t.get("city", ""), prov="", dept=t.get("dept", ""),
                           what=(t.get("desc") or "")[:160], prog="", rid=num, url=""))
    cs.sort(key=lambda x: (x["d"], x["v"]), reverse=True)
    return sorted(grants[:45] + cs[:25], key=lambda x: (x["d"], x["v"]), reverse=True)


def build(budget_payload, fed_payload, nav=None):
    """budget_payload: build_map.budget_page(...); fed_payload: build_map.federal()[0]."""
    OUT.mkdir(exist_ok=True)
    geo = json.load(open(CLAY / "geo.json"))
    con = json.load(open(DATA / "contracts_by_riding.json")) if (DATA / "contracts_by_riding.json").exists() else {}
    cr = con.get("ridings", {})
    bp = budget_payload
    since, items = bp.get("since", {}), bp.get("items", {})
    est = max(bp.get("estimates", []), key=lambda b: b["date"]) if bp.get("estimates") else None
    names = [m.get("measure", "") for m in est["measures"]] if est else []
    rides = []
    for num, r in bp["ridings"].items():
        g = geo["ridings"].get(num)
        if not g:
            continue
        c = cr.get(num, {})
        mega = [t for t in c.get("top_contracts", []) if t["v"] >= 1e8]
        it = sorted(items.get(num, []), key=_budget_key, reverse=True)
        b = est["by_riding"].get(num) if est else None
        rides.append(dict(id=num, name=r["name"], reg=r["region"], pop=r["population"], rep=r["rep"], rp=r["rep_party"],
                          won=r["party_won"], ru=r["runnerup_party"], win=r["winner"], run=r["runnerup"], mv=r["margin_votes"], mp=r["margin_pts"],
                          close=r["close"], sh=r.get("shares", {}), g=since.get(num, 0), c=c.get("after_total", 0), cb=c.get("before_total", 0),
                          cd=c.get("top_depts", [])[:4], mega=[[t["v"], t["who"], t["dept"]] for t in mega],
                          bud=[[i.get("amount_millions"), i.get("budget", ""), (i.get("text") or "")[:220], i.get("url", "")] for i in it][:6],
                          b26=[b["total"], b["pc"], [[names[i], v] for i, v in b.get("top", [])[:5] if i < len(names)]] if b else None,
                          bb=g["bb"], pt=g["pt"], geo=g["geo"]))
    data = dict(W=geo["W"], H=geo["H"], parties=bp["config"]["parties"], ridings=rides, depts=con.get("dept_by_riding", {}), cities=geo["cities"],
                land=geo["land"], other=geo["other"], lakes=geo["lakes"], urban=geo["urban"], provs=geo["provs"], timeline=bp["timeline"],
                latest=latest_feed(con), x=fed_payload.get("x") or {"mps": {}, "depts": {}, "ministers": {}})
    if est:
        data["b26meta"] = dict(name=est["name"], date=est["date"], url=est["url"], placed=est.get("total_placed"), official=est.get("official_net"), years=est.get("years", ""))
    (OUT / "data.json").write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False))
    page = (CLAY / "index.html").read_text()
    (OUT / "index.html").write_text(page)
    for f in ("relief.webp", "water.webp"):
        shutil.copy(CLAY / f, OUT / f)
    print(OUT / "index.html", f"data.json {(OUT / 'data.json').stat().st_size / 1e6:.2f} MB, {len(rides)} ridings, {len(data['latest'])} feed items")
