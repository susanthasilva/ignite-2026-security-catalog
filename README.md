# Ignite 2026 Security Catalog

A filtered catalog of **Microsoft Ignite 2026** sessions (San Francisco, November 17–20, 2026) covering:

- **Microsoft Purview**: data security, governance, and compliance
- **Microsoft Perception** (also called *Project Perception*): Microsoft's agentic security system, introduced at Ignite 2026. Microsoft's own session recaps describe it reaching general availability during the event week.

The catalog is built from the official session feed behind the Ignite session catalog
(`https://ignite.microsoft.com/api/session/all/en-US`). Recording and slide links point to Microsoft's own hosting.

## Summary

<!-- CATALOG:START -->
_Last built 2026-12-18 from 1423 Ignite 2026 sessions in the official feed._

| Product | Sessions | Tier 1 (title) | Tier 2 (core) | Tier 3 (related) | Tier 4 (tag only) | Catalog |
|---|---|---|---|---|---|---|
| Microsoft Purview | 126 | 11 | 41 | 74 | 0 | [catalog/microsoft-purview.md](catalog/microsoft-purview.md) |
| Microsoft Perception | 46 | 6 | 7 | 29 | 4 | [catalog/microsoft-perception.md](catalog/microsoft-perception.md) |

9 sessions appear in both lists. Full data for every listed session: [data/sessions.csv](data/sessions.csv), [data/sessions.json](data/sessions.json).
<!-- CATALOG:END -->

## How sessions were selected

Each session gets a tier for each product. A session can appear in both catalogs.

| Tier | Meaning |
|---|---|
| 1 – Primary | The product name is in the session title. |
| 2 – Core | The product is named in the official session abstract, **or** the session carries the product's official tag (for example `Microsoft Purview`, `Microsoft Purview Data Loss Prevention`, `Perception`) together with a context tag: for Purview, a security, governance, or compliance tag; for Perception, `Defend with AI`, `Defend with agents`, or `Agentic defense`, because the `Perception` tag is also used on unrelated sessions. |
| 3 – Related | The product is mentioned only in the post-event AI recap of the recording, or in the session's resource links (for example `aka.ms/PerceptionWeb`). The session may cover it only briefly. |
| 4 – Tag only | The session carries the product tag, but has no context tag and no mention of the product in its content. These are listed for completeness and are probably unrelated. For example, a few "AI readiness" sessions are tagged `Perception` in the generic sense of the word. |

Matching rules:

- "Purview" is matched case-insensitively.
- "Perception" is matched **case-sensitively** as a whole word, so generic uses ("perception systems", "changed perceptions") are not counted.
- Repeated instances of a session, such as labs that run several times, are merged into one row with every time slot listed.
- "(Overflow Viewing)" rooms are merged into their parent session.
- Times are shown in Pacific Time, the event's local time.

## Repository layout

| Path | Contents |
|---|---|
| `catalog/microsoft-purview.md` | Purview sessions by tier, with links to the session page, recording, and slides |
| `catalog/microsoft-perception.md` | Perception sessions by tier |
| `data/sessions.csv` | Every matched session with tiers, times, speakers, tags, and abstract (opens in Excel) |
| `data/sessions.json` | The same data as JSON |
| `scripts/build_catalog.py` | Rebuilds everything above from the live feed |

## Updating the catalog

Microsoft keeps adding recordings, slides, and AI recaps after the event. To refresh the catalog, run:

```bash
python3 scripts/build_catalog.py
```

The script needs Python 3.9 or later and no extra packages.

## Disclaimer

This is an unofficial, community-built index. Session content, titles, and links belong to Microsoft and may change.
