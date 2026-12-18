#!/usr/bin/env python3
"""Build the Microsoft Ignite 2026 Purview / Perception session catalog.

Data source: the public session feed that powers the Ignite session catalog
    https://ignite.microsoft.com/api/session/all/en-US

Usage:
    python3 scripts/build_catalog.py               # download the feed and rebuild
    python3 scripts/build_catalog.py --input f.json  # rebuild from a saved copy

Outputs (relative to the repository root):
    catalog/microsoft-purview.md
    catalog/microsoft-perception.md
    data/sessions.json
    data/sessions.csv
    README.md  (the section between the CATALOG markers)
"""
import argparse
import csv
import datetime as dt
import html
import json
import re
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

FEED_URL = "https://ignite.microsoft.com/api/session/all/en-US"
SESSION_URL = "https://ignite.microsoft.com/en-US/sessions/{code}"
EVENT_TZ = ZoneInfo("America/Los_Angeles")  # Ignite 2026 was held in San Francisco
ROOT = Path(__file__).resolve().parent.parent

# Each product: tags that count as an official product tag, and the text pattern.
# "Perception" is matched case-sensitively so generic uses of the word
# ("perception systems", "changed perceptions") are not counted.
PRODUCTS = {
    "Microsoft Purview": {
        "slug": "microsoft-purview",
        "tag_re": re.compile(r"\bPurview\b", re.I),
        "text_re": re.compile(r"\bPurview\b", re.I),
        "context_re": re.compile(r"security|defend|data protection|data loss|governance|"
                                 r"compliance|entra|sentinel|defender|zero trust|insider", re.I),
    },
    "Microsoft Perception": {
        "slug": "microsoft-perception",
        "tag_re": re.compile(r"^Perception$"),
        "text_re": re.compile(r"\bPerception\b"),
        # The "Perception" tag is also used for non-security sessions, so require an
        # agentic-defense tag as context.
        "context_re": re.compile(r"^(Defend with AI|Defend with agents|Agentic defense)$"),
    },
}

TIERS = {
    1: "Primary - product named in the session title",
    2: "Core - product named in the official abstract, or tagged with the product plus a security-context tag",
    3: "Related - product mentioned only in the post-event AI recap or the session's resource links",
    4: "Tag only - carries the product tag, but no security-context tag and no mention in the content (likely unrelated)",
}

def load(path):
    if path:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    req = urllib.request.Request(FEED_URL, headers={"User-Agent": "ignite-catalog-builder"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode("utf-8"))


def dv(value):
    """Return displayValues from a field that may be a list, a dict, or a Python-repr string."""
    if not value:
        return []
    if isinstance(value, str):
        return re.findall(r"'displayValue': '([^']*)'", value)
    if isinstance(value, dict):
        return [value.get("displayValue", "")]
    return [v.get("displayValue", "") if isinstance(v, dict) else str(v) for v in value]


def strip_html(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def classify(s, spec):
    tags = dv(s.get("tags"))
    title = s.get("title", "")
    abstract = strip_html(s.get("description"))
    recap = strip_html(s.get("aiDescription"))
    resources = json.dumps(s.get("relatedResources") or [])
    tagged = any(spec["tag_re"].search(t) for t in tags)
    if spec["text_re"].search(title):
        return 1
    if spec["text_re"].search(abstract):
        return 2
    if tagged and any(spec["context_re"].search(t) for t in tags if not spec["tag_re"].search(t)):
        return 2
    if spec["text_re"].search(recap) or spec["text_re"].search(resources):
        return 3
    if tagged:
        return 4
    return None


def to_local(iso):
    if not iso:
        return None
    t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(EVENT_TZ)
    return t


def build(raw):
    # Group instances (repeats of the same lab, etc.) by sessionId.
    sessions = {}
    for s in raw:
        sessions.setdefault(s["sessionId"], []).append(s)

    by_code = {inst[0]["sessionCode"]: inst for inst in sessions.values()}
    rows = []
    for instances in sessions.values():
        s = instances[0]
        code = s["sessionCode"]
        # Fold "(Overflow Viewing)" sessions into their parent session.
        if code.endswith("O") and code[:-1] in by_code and "Overflow" in s.get("title", ""):
            continue
        matches = {}
        for name, spec in PRODUCTS.items():
            tier = classify(s, spec)
            if tier:
                matches[name] = tier
        if not matches:
            continue
        times = sorted(filter(None, (to_local(i.get("startDateTime")) for i in instances)))
        overflow = code + "O" if code + "O" in by_code else ""
        rows.append({
            "code": code,
            "title": s.get("title", "").strip(),
            "type": (s.get("sessionType") or {}).get("displayValue", ""),
            "level": ", ".join(dv(s.get("sessionLevel"))),
            "speakers": s.get("speakerNames", ""),
            "times_pt": [t.strftime("%a %b %d %H:%M") for t in times],
            "duration_min": s.get("durationInMinutes"),
            "delivery": ", ".join(dv(s.get("deliveryTypes"))),
            "location": ", ".join(dv(s.get("location"))),
            "tags": dv(s.get("tags")),
            "abstract": strip_html(s.get("description")),
            "url": SESSION_URL.format(code=code),
            "on_demand": s.get("onDemand") or "",
            "slides": s.get("slideDeck") or "",
            "overflow_session": overflow,
            "matches": matches,
        })
    rows.sort(key=lambda r: r["code"])
    return rows


def md_escape(text):
    return (text or "").replace("|", "\\|").replace("\n", " ")


def write_product_page(name, spec, rows, generated):
    hits = [r for r in rows if name in r["matches"]]
    lines = [
        f"# {name} sessions at Microsoft Ignite 2026",
        "",
        f"Source: official Ignite session feed, retrieved {generated}. "
        "Times are Pacific Time (event local time). "
        "See the [README](../README.md#how-sessions-were-selected) for how sessions were selected.",
        "",
        f"**{len(hits)} sessions** "
        + " · ".join(f"Tier {t}: {sum(1 for r in hits if r['matches'][name] == t)}" for t in TIERS),
        "",
    ]
    for tier, label in TIERS.items():
        group = [r for r in hits if r["matches"][name] == tier]
        if not group:
            continue
        lines += [f"## Tier {tier}: {label.split(' - ')[0]}", "", f"_{label.split(' - ', 1)[1]}._", "",
                  "| Code | Title | Type | Level | When (PT) | Speakers | Recording | Slides |",
                  "|---|---|---|---|---|---|---|---|"]
        for r in group:
            when = "<br>".join(r["times_pt"]) or "On demand"
            rec = f"[Watch]({r['on_demand']})" if r["on_demand"] else "-"
            slides = f"[Deck]({r['slides']})" if r["slides"] else "-"
            title = md_escape(r["title"])
            if r["overflow_session"]:
                title += f" _(overflow: {r['overflow_session']})_"
            lines.append(f"| [{r['code']}]({r['url']}) | {title} | {r['type']} | "
                         f"{md_escape(r['level']) or '-'} | {when} | {md_escape(r['speakers']) or '-'} | "
                         f"{rec} | {slides} |")
        lines.append("")
    path = ROOT / "catalog" / f"{spec['slug']}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return hits


def write_data(rows):
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "sessions.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    with open(ROOT / "data" / "sessions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["code", "title", "purview_tier", "perception_tier", "type", "level", "times_pt",
                    "duration_min", "delivery", "location", "speakers", "url", "on_demand", "slides",
                    "tags", "abstract"])
        for r in rows:
            w.writerow([r["code"], r["title"], r["matches"].get("Microsoft Purview", ""),
                        r["matches"].get("Microsoft Perception", ""), r["type"], r["level"],
                        "; ".join(r["times_pt"]), r["duration_min"], r["delivery"], r["location"],
                        r["speakers"], r["url"], r["on_demand"], r["slides"], "; ".join(r["tags"]),
                        r["abstract"]])


def update_readme(rows, total, generated):
    pv = [r for r in rows if "Microsoft Purview" in r["matches"]]
    pc = [r for r in rows if "Microsoft Perception" in r["matches"]]
    both = [r for r in rows if len(r["matches"]) == 2]

    def count(group, name, tier):
        return sum(1 for r in group if r["matches"][name] == tier)

    block = [
        "<!-- CATALOG:START -->",
        f"_Last built {generated} from {total} Ignite 2026 sessions in the official feed._",
        "",
        "| Product | Sessions | Tier 1 (title) | Tier 2 (core) | Tier 3 (related) | Tier 4 (tag only) | Catalog |",
        "|---|---|---|---|---|---|---|",
        f"| Microsoft Purview | {len(pv)} | " + " | ".join(str(count(pv, 'Microsoft Purview', t)) for t in TIERS)
        + " | [catalog/microsoft-purview.md](catalog/microsoft-purview.md) |",
        f"| Microsoft Perception | {len(pc)} | " + " | ".join(str(count(pc, 'Microsoft Perception', t)) for t in TIERS)
        + " | [catalog/microsoft-perception.md](catalog/microsoft-perception.md) |",
        "",
        f"{len(both)} sessions appear in both lists. "
        "Full data for every listed session: [data/sessions.csv](data/sessions.csv), [data/sessions.json](data/sessions.json).",
        "<!-- CATALOG:END -->",
    ]
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    text = re.sub(r"<!-- CATALOG:START -->.*?<!-- CATALOG:END -->", "\n".join(block), text, flags=re.S)
    readme.write_text(text, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="Use a saved copy of the session feed instead of downloading it")
    args = ap.parse_args()
    raw = load(args.input)
    generated = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    rows = build(raw)
    for name, spec in PRODUCTS.items():
        hits = write_product_page(name, spec, rows, generated)
        print(f"{name}: {len(hits)} sessions")
    write_data(rows)
    update_readme(rows, len({s['sessionId'] for s in raw}), generated)


if __name__ == "__main__":
    main()
