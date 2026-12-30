from bisect import bisect_right
from operator import itemgetter


TITLE = "Partition by performance date and resolve door times on ties"
IDEA = (
    "Filter by a date pivot only if enough rows remain, then cache door times for "
    "relevant date ties. A poor pivot can add a pass without reducing the sort."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    take = n if limit is None else min(limit, n)
    minutes = {}

    def opens(row):
        code = row[1]
        value = minutes.get(code)
        if value is None:
            minutes[code] = value = secondary(row)
        return value

    if take == 1:
        best = rows[0]
        for row in rows:
            if row[0] > best[0]:
                continue
            if row[0] < best[0] or (row[1] != best[1] and opens(row) < opens(best)):
                best = row
        return (best,)

    day = itemgetter(0)
    ordered = []
    if n >= 256 and 4 * take <= n:
        dates = sorted(map(day, rows[::n // 32]))
        pivot = dates[take * len(dates) // n + 3]
        ordered = [r for r in rows if r[0] <= pivot]
    if len(ordered) < take:
        ordered = list(rows)
    ordered.sort(key=day)

    stop = min(len(ordered), take + 1)  # Check ties across the cutoff.
    i = 1
    while i < stop:
        left, right = ordered[i - 1], ordered[i]
        if left[0] != right[0]:
            i += 1
            continue
        end = i + 1
        if end < len(ordered) and ordered[end][0] == left[0]:
            end = bisect_right(ordered, left[0], end + 1, key=day)
            group = ordered[i - 1:end]
            if i == take:
                ordered[i - 1] = min(group, key=opens)
            else:
                group.sort(key=opens)
                ordered[i - 1:end] = group
        elif left[1] != right[1] and opens(right) < opens(left):
            ordered[i - 1], ordered[i] = right, left
        i = end + 1
    return tuple(ordered) if take == len(ordered) else tuple(ordered[:take])
