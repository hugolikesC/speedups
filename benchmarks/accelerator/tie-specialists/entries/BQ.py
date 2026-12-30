"""Stable ordering of glaze stock by recipe and remaining mass."""

from collections import defaultdict


TITLE = "Stable glaze buckets by recipe and net mass"
IDEA = (
    "Decode each distinct scale ticket once and remember its destination bucket "
    "for each recipe. Different tickets with the same net mass share a bucket in "
    "arrival order, but nearly unique readings can make the extra tables costly."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    if len(rows) < 2:
        return tuple(rows)

    masses = {}
    buckets = {}
    routes = defaultdict(dict)
    recipe = rows[0][0]
    destinations = routes[recipe]
    for row in rows:
        if row[0] != recipe:
            recipe = row[0]
            destinations = routes[recipe]
        ticket = row[2]
        bucket = destinations.get(ticket)
        if bucket is None:
            mass = masses.get(ticket)
            if mass is None:
                mass = masses[ticket] = secondary(row)
            bucket = buckets.setdefault((recipe, mass), [])
            destinations[ticket] = bucket
        bucket.append(row)

    result = []
    for key in sorted(buckets):
        bucket = buckets[key]
        if limit is not None and len(result) + len(bucket) > limit:
            result.extend(bucket[:limit - len(result)])
            break
        result.extend(bucket)
    return tuple(result)
