#!/usr/bin/env python3
"""Rebuild the India coverage tables from the live (free) coverage routes.

Needs VAQUILL_API_KEY. Official listing links come from the regulatory tracker's
seeds/sources.sql (set TRACKER_SEED to override the path).
Writes between the `BEGIN generated` and `END generated` markers.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://api.vaquill.ai/api/v1/in/"
SEED = Path(os.environ.get("TRACKER_SEED", ROOT.parent.parent / "Consulting-Work/regulatory-tracker/seeds/sources.sql"))

GROUPS = {
    "Financial markets, banking and insurance": "sebi rbi irdai pfrda ifsca nsdl cdsl dfs nfra fiu-ind",
    "Tax and trade": "cbic cbdt gst-council maharashtra-gst dor doe dgft dgtr commerce",
    "Companies, competition and insolvency": "mca cci ibbi dpiit dpe dipam dea ppp-india",
    "Energy, power and fuel": "power cerc cea ctuil aptel mnre bee mopng pngrb dgh oisd dae aerb",
    "Transport and infrastructure": "dgca aera aai civil-aviation shipping morth nhlml",
    "Technology, telecom and media": "meity dot trai tdsat cert-in mib",
    "Health, food, labour, environment and consumers": "cdsco nppa epfo esic labour moefcc cpcb jal-shakti dfpd consumer-affairs fcra",
    "Courts and tribunals": "sci bombay-hc delhi-hc nclt nclat ngt itat",
    "Parliament, gazette and government releases": "lok-sabha rajya-sabha egazette legislative law-commission pib",
}

COURT_SITES = {
    "supreme-court": "https://www.sci.gov.in",
    "allahabad-hc": "https://www.allahabadhighcourt.in",
    "andhra-pradesh-hc": "https://aphc.gov.in",
    "bombay-hc": "https://bombayhighcourt.nic.in",
    "calcutta-hc": "https://www.calcuttahighcourt.gov.in",
    "chhattisgarh-hc": "https://highcourt.cg.gov.in",
    "delhi-hc": "https://delhihighcourt.nic.in",
    "gauhati-hc": "https://ghconline.gov.in",
    "gujarat-hc": "https://gujarathighcourt.nic.in",
    "himachal-pradesh-hc": "https://hphighcourt.nic.in",
    "jammu-and-kashmir-hc": "https://jkhighcourt.nic.in",
    "jharkhand-hc": "https://jharkhandhighcourt.nic.in",
    "karnataka-hc": "https://karnatakajudiciary.kar.nic.in",
    "kerala-hc": "https://highcourt.kerala.gov.in",
    "madhya-pradesh-hc": "https://mphc.gov.in",
    "madras-hc": "https://hcmadras.tn.gov.in",
    "manipur-hc": "https://hcmimphal.nic.in",
    "meghalaya-hc": "https://meghalayahighcourt.nic.in",
    "orissa-hc": "https://www.orissahighcourt.nic.in",
    "patna-hc": "https://patnahighcourt.gov.in",
    "punjab-and-haryana-hc": "https://highcourtchd.gov.in",
    "rajasthan-hc": "https://hcraj.nic.in",
    "sikkim-hc": "https://hcs.gov.in",
    "telangana-hc": "https://tshc.gov.in",
    "tripura-hc": "https://thc.nic.in",
    "uttarakhand-hc": "https://highcourtofuttarakhand.gov.in",
}

FORUM_SITES = {
    "cat_cis": "https://cgat.gov.in",
    "cat": "https://cgat.gov.in",
    "cestat": "https://cestat.gov.in",
    "itat": "https://itat.gov.in",
    "drt": "https://drt.gov.in",
    "nclt": "https://nclt.gov.in",
    "ngt": "https://greentribunal.gov.in",
    "sat": "https://sat.gov.in",
    "atfp": "https://atfp.gov.in",
    "cci": "https://www.cci.gov.in",
    "aptel": "https://aptel.gov.in",
    "gst_aar": "https://gstcouncil.gov.in",
    "ibbi": "https://ibbi.gov.in",
    "tdsat": "https://tdsat.gov.in",
}


def get(path: str) -> dict:
    req = urllib.request.Request(BASE + path, headers={"Authorization": "Bearer " + os.environ["VAQUILL_API_KEY"], "User-Agent": "docs-coverage"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def day(d: dt.date) -> str:
    return f"{d:%B} {d.day}, {d.year}"


TODAY = day(dt.date.today())


def rough(n: int, step: int | None = None) -> str:
    """Round DOWN so a figure never overstates. Under 1,000 is not published."""
    if n < 1000:
        return "-"
    if step is None:
        step = 10 ** (len(str(n)) - 2)
    v = n // step * step
    if v >= 1_000_000:
        return f"{v / 1_000_000:.1f}".removesuffix(".0") + "M+"
    return f"{v:,}+"


def link(label: str, url: str | None) -> str:
    label = label.replace("|", "/").replace("[", "(").replace("]", ")")
    if not url:
        return label
    return f"[{label}]({url.replace('(', '%28').replace(')', '%29').replace('|', '%7C')})"


def table(head: list[str], rows: list[list[str]]) -> str:
    right = {"Documents", "Judgments", "Records", "Listings", "Acts", "Sections"}
    sep = ["---:" if h in right else "---" for h in head]
    return "\n".join("| " + " | ".join(r) + " |" for r in [head, sep, *rows])


def write(page: str, name: str, body: str) -> None:
    path = ROOT / page
    start, end = "{/* BEGIN generated:%s */}" % name, "{/* END generated:%s */}" % name
    text = path.read_text(encoding="utf-8")
    a, b = text.index(start) + len(start), text.index(end)
    path.write_text(text[:a] + "\n\n" + body + "\n\n" + text[b:], encoding="utf-8")


def rows_of(body: dict, old: str) -> list:
    """List rows: `results` (envelope of 2026-12-08) or the older key production may still serve."""
    return body["results"] if "results" in body else body[old]


def seed_links() -> dict:
    sql = SEED.read_text(encoding="utf-8")
    publishers = {m[0]: (m[1].replace("''", "'"), m[2]) for m in re.findall(
        r"\(\s*'([a-z0-9-]+)',\s*'(?:[^']|'')*',\s*'((?:[^']|'')*)',\s*'(https?://[^']+)'", sql)}
    return publishers


def regulatory() -> None:
    data = get("reg/sources")
    names = seed_links()
    by_pub: dict[str, list] = {}
    for s in rows_of(data, "sources"):
        if s["documentCount"]:
            by_pub.setdefault(s["publisherId"], []).append(s)
    grouped = {p for ids in GROUPS.values() for p in ids.split()}
    missing = set(by_pub) - grouped
    if missing:
        raise SystemExit(f"Add these publishers to GROUPS: {sorted(missing)}")
    n_sources = sum(len(v) for v in by_pub.values())
    docs = sum(s["documentCount"] for v in by_pub.values() for s in v)
    out = [f"As of {TODAY}: **{rough(docs, 5000)} documents** from **{len(by_pub) // 10 * 10}+ publishers**, "
           f"across **{n_sources // 100 * 100}+ listings**."]
    for group, ids in GROUPS.items():
        rows = []
        for p in ids.split():
            if p not in by_pub:
                continue
            short = by_pub[p][0]["publisherLabel"]
            full, home = names.get(p, (short, None))
            rows.append([link(full if full == short else f"{full} ({short})", home)])
        out.append(f"### {group}\n\n" + table(["Publisher"], rows))
    write("api-guide/coverage/india-regulatory.mdx", "publishers", "\n\n".join(out))
    print("regulatory", len(by_pub), n_sources, docs)


def courts() -> None:
    data = rows_of(get("courts"), "data")
    total = sum(c["judgmentCount"] for c in data)
    rows = []
    for c in data:
        last = dt.date.fromisoformat(c["lastDecision"])
        rows.append([link(c["name"], COURT_SITES.get(c["courtId"])), rough(c['judgmentCount']),
                     c["firstDecision"][:4], f"{last:%B %Y}", f"`{c['courtId']}`"])
    counted = day(dt.date.fromisoformat(max(c["countedAt"] for c in data)[:10]))
    write("api-guide/coverage/india-case-law.mdx", "courts",
          f"**{rough(total, 1_000_000)} judgments** from {len(data)} courts, counted on {counted}.\n\n"
          + table(["Court", "Judgments", "Earliest year", "Latest decision", "`courtId`"], rows))
    print("courts", len(data), total)


def forums() -> None:
    data = sorted(rows_of(get("tribunals/forums"), "data"), key=lambda f: -f["recordCount"])
    total = sum(f["recordCount"] for f in data)
    rows = [[link(f["name"], FORUM_SITES.get(f["code"])), rough(f['recordCount']), str(f["firstDecisionYear"] or "-"),
             f["subjectArea"], f"`{f['code']}`"] for f in data]
    write("api-guide/coverage/india-tribunals.mdx", "forums",
          f"**{rough(total, 100_000)} records** from {len(data)} forums, as of {TODAY}.\n\n"
          + table(["Forum", "Records", "Earliest year", "Subject", "`code`"], rows))
    print("forums", len(data), total)


def acts() -> None:
    body = get("acts/coverage")
    data = body["coverage"] if "coverage" in body else body["data"]
    alias = {"jammu-kashmir": "jammu-and-kashmir", "andaman-nicobar": "andaman-and-nicobar-islands",
             "dadra-nagar-haveli": "dadra-and-nagar-haveli-and-daman-and-diu"}
    codes = sorted({alias.get(j["code"], j["code"]) for j in data["byJurisdiction"]} - {"central"})
    names = [c.replace("-", " ").title().replace(" And ", " and ") for c in codes]
    totals = data["totals"]
    measured = day(dt.date.fromisoformat(totals["measuredOn"]))
    write("api-guide/coverage/india.mdx", "jurisdictions",
          f"**{rough(totals['acts'], 1000)} acts and {rough(totals['sections'], 100_000)} sections** in total, as of {measured}.\n"
          "You can check any act against [India Code](https://www.indiacode.nic.in), the government's official repository.\n\n"
          f"Central (Union) legislation, plus these States and Union Territories: {', '.join(names)}.")
    print("jurisdictions", len(names) + 1, totals["acts"], totals["sections"])


if __name__ == "__main__":
    regulatory()
    courts()
    forums()
    acts()
