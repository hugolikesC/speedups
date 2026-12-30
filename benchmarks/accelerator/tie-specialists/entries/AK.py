"""Stable selection for relay entries."""

from operator import itemgetter


TITLE = "Relay seeding with club checks on tied times"
IDEA = (
    "Sort by time and normalize club spellings only for ties that affect the "
    "requested places, including teams tied across the cutoff. A large group "
    "with one qualifying time can still require a second sort of most entries."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return tuple(rows)
    take = n if limit is None else min(n, limit)
    time_key = itemgetter(0)
    labels = {}

    def club(row):
        raw = row[1]
        name = labels.get(raw)
        if name is None:
            name = labels[raw] = secondary(row)
        return name

    if take == 1:
        fastest = min(map(time_key, rows))
        tied = [row for row in rows if row[0] == fastest]
        return (tied[0] if len(tied) == 1 else min(tied, key=club),)

    ordered = sorted(rows, key=time_key)
    previous = ordered[0][0]
    # Look one place beyond the prefix to catch a tie at its last position.
    stop = min(n, take + 1)
    i = 1
    while i < stop:
        mark = ordered[i][0]
        if mark != previous:
            previous = mark
            i += 1
            continue
        start = i - 1
        i += 1
        while i < n and ordered[i][0] == mark:
            i += 1
        if i == start + 2:
            left, right = ordered[start], ordered[start + 1]
            if left[1] != right[1] and club(right) < club(left):
                ordered[start], ordered[start + 1] = right, left
        elif start + 1 == take:
            ordered[start] = min(ordered[start:i], key=club)
        else:
            tied = ordered[start:i]
            tied.sort(key=club)
            ordered[start:i] = tied
    return tuple(ordered) if take == n else tuple(ordered[:take])
