from itertools import islice
from operator import itemgetter

TITLE = "Minute slots with stable station tie breaks"
IDEA = (
    "For compact ranges, slot readings by minute and sort only ties by "
    "station, sharing cleanup by spelling. Crowded minutes need extra "
    "lists and sparse ranges fall back to two stable sorts."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return tuple(rows)
    minute = itemgetter(0)
    times = list(map(minute, rows))
    first = min(times)
    if limit == 1:
        earliest = (row for row in rows if row[0] == first)
        return (min(earliest, key=secondary),)
    span = max(times) - first + 1
    names = {}

    def station(row):
        raw = row[1]
        key = names.get(raw)
        if key is None:
            key = names[raw] = secondary(row)
        return key

    if span > 2 * n:
        ordered = sorted(rows, key=station)
        ordered.sort(key=minute)
    else:
        slots = [None] * span
        ties = {}
        for row in rows:
            i = row[0] - first
            head = slots[i]
            if head is None:
                slots[i] = row
            else:
                ties.setdefault(i, [head]).append(row)

        # Copy runs of singletons and gaps, replacing tied heads in full.
        ordered = slots
        if ties:
            ordered = []
            start = 0
            for i in sorted(ties):
                ordered.extend(slots[start:i])
                group = ties[i]
                group.sort(key=station)
                ordered.extend(group)
                start = i + 1
            ordered.extend(slots[start:])

    if len(ordered) != n:  # Every real row is a nonempty tuple.
        take = n if limit is None else min(n, limit)
        return tuple(islice(filter(None, ordered), take))
    return tuple(ordered) if limit is None or limit >= n else tuple(ordered[:limit])
