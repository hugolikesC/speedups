from collections import defaultdict
from heapq import heapify, heappop
from operator import itemgetter


TITLE = "Trade package buckets with stable cost ordering"
IDEA = (
    "A single winner takes one scan. For longer prefixes, group lines by package "
    "and sort costs only in packages that contribute rows, though a cutoff inside "
    "a large package can still require sorting that whole package."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    needed = len(rows) if limit is None else min(limit, len(rows))
    if needed == 1:
        source = iter(rows)
        winner = next(source)
        first = winner[0]
        for row in source:
            label = row[0]
            if label <= first and (label < first or row[1] > winner[1]):
                first, winner = label, row
        return (winner,)

    packages = defaultdict(list)
    for row in rows:
        packages[row[0]].append(row)

    if needed < len(packages):
        queue = list(packages)
        heapify(queue)
        # Each package supplies at least one line.
        order = (heappop(queue) for _ in range(needed))
    else:
        order = sorted(packages)

    result = []
    cost = itemgetter(1)
    for label in order:
        group = packages[label]
        if needed == 1:
            result.append(max(group, key=cost))
            break
        if len(group) > 1:
            group.sort(key=cost, reverse=True)
        if needed < len(group):
            result.extend(group[:needed])
            break
        result.extend(group)
        needed -= len(group)
        if not needed:
            break
    return tuple(result)
