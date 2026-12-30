from collections import defaultdict
from operator import itemgetter


TITLE = "Zone selection with case-folded initial buckets"
IDEA = (
    "Use the lowest zone alone when it suffices and retain names through the cutoff initial. "
    "If most names share a normalized initial, bucketing can save few key calls."
)


def _shortlist(group, left):
    buckets = defaultdict(list)
    initials = {}
    for row in group:
        name = row[1]
        first = name[:1]
        bucket = initials.get(first)
        if bucket is None:
            if first.isascii() and not first.isspace():
                bucket = initials[first] = buckets[first.casefold()]
            else:
                # A character may expand when folded. Keep one output character.
                bucket = buckets[name.casefold().lstrip()[:1]]
        bucket.append(row)

    # Retain the whole boundary bucket. Complete ties never cross buckets.
    order = iter(sorted(buckets))
    kept = buckets[next(order)]
    while len(kept) < left:
        kept.extend(buckets[next(order)])
    return kept


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    left = len(rows) if limit is None else min(limit, len(rows))
    zones = defaultdict(list)
    if 2 * left <= len(rows):
        first = min(map(itemgetter(0), rows))
        group = [row for row in rows if row[0] == first]
        if len(group) >= left:
            zones[first] = group
    if not zones:
        for row in rows:
            zones[row[0]].append(row)

    out = []
    for zone in sorted(zones):
        group = zones[zone]
        if len(group) >= 32 and len(group) > 2 * left:
            group = _shortlist(group, left)
        if len(group) > 1:
            if left == 1:
                out.append(min(group, key=secondary))
                break
            group.sort(key=secondary)
        out.extend(group if len(group) <= left else group[:left])
        left -= len(group)
        if left <= 0:
            break
    return tuple(out)
