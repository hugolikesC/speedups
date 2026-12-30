from collections import defaultdict
from heapq import nsmallest


TITLE = "Stable standings by fleet with a partial final fleet"
IDEA = (
    "Group entries by fleet in arrival order, then score only the fleets needed "
    "for the result and use a heap for a short prefix of the last fleet. "
    "When every entry belongs to one fleet, grouping adds a pass without "
    "reducing the size of the sort."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()

    fleets = defaultdict(list)
    for row in rows:
        fleets[row[0]].append(row)

    remaining = len(rows) if limit is None else min(limit, len(rows))
    result = []
    for name in sorted(fleets):
        entries = fleets[name]
        size = len(entries)
        if remaining < size:
            if remaining == 1:
                result.append(min(entries, key=secondary))
            elif 16 * remaining <= size:
                result.extend(nsmallest(remaining, entries, key=secondary))
            else:
                entries.sort(key=secondary)
                result.extend(entries[:remaining])
            break

        if size > 1:
            entries.sort(key=secondary)
        result.extend(entries)
        remaining -= size
        if not remaining:
            break
    return tuple(result)
