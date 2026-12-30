from itertools import chain, islice
from operator import itemgetter


TITLE = "Stable week and fixture buckets with a moving cutoff"
IDEA = (
    "The 48 week and fixture combinations let a full prefix exclude later ties "
    "and whole weeks. A shortage of tools in the earliest combination can still "
    "force a scan of every record."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    if n < 48:
        return tuple(sorted(rows, key=itemgetter(1, 2))[:limit])

    # Weeks 0 through 7 and fixtures 1 through 6 give ranks 1 through 48.
    if limit is None or limit >= n:
        buckets = [[] for _ in range(49)]
        for row in rows:
            buckets[row[1] * 6 + row[2]].append(row)
        return tuple(chain.from_iterable(buckets))

    # Rank 49 is an empty sentinel. Allocate lists only for accepted ranks.
    buckets = [()] * 50
    cutoff = 49
    last_week = 7
    need = limit
    for row in rows:
        week = row[1]
        if week > last_week:
            continue
        key = week * 6 + row[2]
        if key >= cutoff:
            continue
        group = buckets[key]
        if group:
            group.append(row)
        else:
            buckets[key] = [row]

        # Need counts the remaining places strictly before the cutoff.
        need -= 1
        if not need:
            buckets[cutoff] = ()
            cutoff -= 1
            while not buckets[cutoff]:
                cutoff -= 1
            if cutoff == 1:
                return tuple(buckets[1])
            need = len(buckets[cutoff])
            # Fixture 1 is the first possible rank of each week.
            last_week = (cutoff - 2) // 6

    return tuple(islice(chain.from_iterable(buckets), limit))
