"""X (Twitter) handles for MPs and federal departments, for the "Copy as post" text on the federal page.

Handles come from Wikidata (property P2002, "X username"): every person who has held the position
"member of the House of Commons of Canada" (Q15964890), matched to today's MP in each riding by name, and every
Canadian organisation whose English label is one of the departments in the grants data. Wikidata often keeps an
old handle or a duplicate in different case, and many MPs have none there, so data/x_handles_overrides.json (kept
by hand) wins over Wikidata. data/dept_ministers.json (kept by hand) names the riding of the minister responsible
for each department, so a post can tag the minister.

Writes data/x_handles.json: {"generated", "mps": {riding: handle}, "depts": {department: handle},
"ministers": {department: riding}}. If Wikidata can't be reached, the previous file is kept (overrides still apply).
"""
import csv
import gzip
import json
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = DATA / "x_handles.json"
SPARQL = "https://query.wikidata.org/sparql"
UA = "TrackingOurCash site build (https://trackingourcash.github.io)"

MP_QUERY = """SELECT ?name ?x WHERE {
  ?p p:P39/ps:P39 wd:Q15964890 ; wdt:P2002 ?x ; rdfs:label ?name . FILTER(lang(?name) = "en")
}"""
DEPT_QUERY = """SELECT ?name ?x WHERE {
  VALUES ?name { %s }
  ?o rdfs:label ?name ; wdt:P2002 ?x ; wdt:P17 wd:Q16 .
}"""
HANDLE = re.compile(r"^[A-Za-z0-9_]{1,15}$")


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", " ", s).strip()


def sparql(q):
    url = SPARQL + "?" + urllib.parse.urlencode({"query": q, "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/sparql-results+json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return [(b["name"]["value"], b["x"]["value"]) for b in json.load(r)["results"]["bindings"]]


def pick(handles):
    """One handle per person or department: Wikidata often lists the same handle twice in different case."""
    seen = {}
    for h in handles:
        if HANDLE.match(h):
            seen.setdefault(h.lower(), h)
    return next(iter(seen.values()), None)


def main():
    ridings = json.load(open(DATA / "ridings.json"))
    depts = set()
    ledger = DATA / "ledger" / "federal_grants_since_election.csv.gz"
    if ledger.exists():
        with gzip.open(ledger, "rt", encoding="utf-8", newline="") as f:
            depts = {r["dept"] for r in csv.DictReader(f) if r["dept"]}
    old = json.load(open(OUT)) if OUT.exists() else {"mps": {}, "depts": {}}
    over = json.load(open(DATA / "x_handles_overrides.json")) if (DATA / "x_handles_overrides.json").exists() else {}
    ministers = json.load(open(DATA / "dept_ministers.json"))["ministers"] if (DATA / "dept_ministers.json").exists() else {}

    mps, dps = dict(old.get("mps", {})), dict(old.get("depts", {}))
    try:
        by_person = {}
        for name, x in sparql(MP_QUERY):
            by_person.setdefault(norm(name), []).append(x)
        found = {}
        for num, r in ridings.items():
            h = pick(by_person.get(norm(r.get("mp", "")), []))
            if h:
                found[num] = h
        mps = found
        print(f"x handles: {len(found)} of {len(ridings)} MPs from Wikidata", file=sys.stderr)
    except Exception as e:  # noqa: BLE001
        print(f"x handles: Wikidata MP query failed, keeping the previous list ({e})", file=sys.stderr)
    if depts:
        try:
            vals = " ".join(json.dumps(d) + "@en" for d in sorted(depts))
            by_dept = {}
            for name, x in sparql(DEPT_QUERY % vals):
                by_dept.setdefault(name, []).append(x)
            dps = {d: h for d, hs in by_dept.items() if (h := pick(hs))}
            print(f"x handles: {len(dps)} of {len(depts)} departments from Wikidata", file=sys.stderr)
        except Exception as e:  # noqa: BLE001
            print(f"x handles: Wikidata department query failed, keeping the previous list ({e})", file=sys.stderr)

    mps.update({k: v.lstrip("@") for k, v in over.get("mps", {}).items() if v})
    dps.update({k: v.lstrip("@") for k, v in over.get("depts", {}).items() if v})
    json.dump({"generated": date.today().isoformat(), "mps": dict(sorted(mps.items())), "depts": dict(sorted(dps.items())),
               "ministers": ministers}, open(OUT, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
