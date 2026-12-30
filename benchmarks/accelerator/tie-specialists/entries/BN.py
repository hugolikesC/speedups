from collections import defaultdict
from operator import itemgetter


TITLE = "Market date groups with stable unloading windows"
IDEA = (
    "Group reservations by date in input order and sort by unloading minute "
    "only on days needed for the requested prefix. A separate list per date "
    "can be expensive when most dates have just one reservation."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(0, 2)),)

    by_date = defaultdict(list)
    for row in rows:
        by_date[row[0]].append(row)

    remaining = len(rows) if limit is None else min(limit, len(rows))
    minute = itemgetter(2)
    result = []
    for date in sorted(by_date):
        group = by_date[date]
        if remaining == 1:
            # The first minimum also wins a tie at the cutoff.
            result.append(min(group, key=minute))
            break
        count = len(group)
        if count > 1:
            group.sort(key=minute)
        if count > remaining:
            result.extend(group[:remaining])
            break
        result.extend(group)
        remaining -= count
        if not remaining:
            break
    return tuple(result)
