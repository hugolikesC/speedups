"""Two synthetic exports from a travel guide's search index."""

from random import Random


_AREAS = (
    "Cedar Point", "East Wharf", "Green Hill", "Harbour View", "Lantern Quay",
    "North Gate", "Old Quarter", "Orchard End", "Riverbend", "South Bank",
    "West Bay", "Willow Vale",
)

_STOPS = (
    "Bell Tower", "Canal Road", "Fountain", "High Street", "Library",
    "Museum", "Old Bridge", "Station", "Theatre", "Town Hall",
)

# Each passage completes "Walk ... min to the ...".
_PASSAGES = (
    "market for fresh produce on Saturday mornings.",
    "marina for views of the boats from the pier.",
    "garden for a picnic under the fruit trees.",
    "gallery for a free tour of the print collection.",
    "trail for a signed loop along the water.",
    "tram stop for connections to the city centre.",
)

# Submitted prefixes after short pauses, including edits and backtracking.
_QUERIES = (
    "ma", "mar", "mark", "market", "mar", "mari", "marina",
    "ga", "gard", "garden", "ga", "gall", "gallery",
    "tra", "tram", "tra", "trai", "trail",
)


def _snippets(rng):
    stops = [(area, stop) for area in _AREAS for stop in _STOPS]
    guides = [[] for _ in stops]
    for passage in _PASSAGES:
        for index in rng.sample(range(len(stops)), rng.randint(38, 64)):
            minutes = rng.randint(2, 20)
            step_free = rng.choice((True, True, False, None))
            guides[index].append((minutes, passage, step_free))

    versions = {}
    snapshots = []
    for query in _QUERIES:
        table, values = {}, {}
        for index, (area, stop) in enumerate(stops):
            hits = (p for p in guides[index] if p[1].startswith(query))
            best = min(hits, default=None)  # Shortest walk, then passage text.
            if best is None:
                continue
            minutes, passage, step_free = best
            version = versions.setdefault((index, query), len(versions))
            table[f"{area}/{stop}"] = version
            lead = f"Walk {minutes} min to the "
            values[version] = {
                "title": f"{stop} · {area}",
                "snippet": lead + passage,
                "match": [len(lead), len(lead) + len(query)],
                "walk": {"minutes": minutes, "stepFree": step_free},
            }
        # The search service returns nearest matches first.
        ranked = sorted(table.items(), key=lambda item: values[item[1]]["walk"]["minutes"])
        snapshots.append((dict(ranked), values))
    return snapshots


# Language, route, optional legacy route, original heading, expanded heading.
_COFFEE = (
    ("en", "cafes", "coffee", "Cafés", "Neighbourhood cafés"),
    ("es", "cafeterías", None, "Cafeterías", "Cafeterías del barrio"),
    ("fr", "cafés", "cafe\u0301s", "Cafés", "Cafés du quartier"),
    ("ja", "喫茶店", "kissa", "喫茶店", "街の喫茶店"),
    ("ar", "المقاهي", None, "المقاهي", "مقاهي الحي"),
    ("ko", "카페", None, "카페", "동네 카페"),
    ("tr", "kahve", None, "Kafeler", "Semt kafeleri"),
    ("de", "kaffee", None, "Cafés", "Cafés im Viertel"),
)


def _titles(rng):
    pages = [(area, entry) for area in _AREAS for entry in _COFFEE]
    rng.shuffle(pages)
    snapshots = []
    published = 0
    for day in range(28):
        if day % 7 < 5:
            published += 4
        # Hold the second Friday's batch for review on Saturday only.
        visible = published - 4 if day == 12 else published
        table, values = {}, {}
        for i, (area, entry) in enumerate(pages):
            language, route, alias, original, expanded = entry
            revised = i < visible
            version = 2 * i + int(revised)
            path = f"/{language}/{area}/"
            table[path + route] = version
            if alias is not None:
                table[path + alias] = version
            values[version] = f"{expanded if revised else original} — {area}"
        snapshots.append((table, values))
    return snapshots


def cases(seed: int) -> dict[str, list[tuple[dict[str, int], dict[int, object]]]]:
    return {
        "guide-search-snippets": _snippets(Random(f"snippets/{seed}")),
        "multilingual-cafe-titles": _titles(Random(f"titles/{seed}")),
    }
