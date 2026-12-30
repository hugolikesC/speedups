from heapq import nsmallest
from operator import itemgetter


TITLE = "Stable wait ranking by ski lift report source"
IDEA = (
    "Three source codes select three lists, each ordered stably by wait time alone. "
    "Short prefixes skip sorting later sources and can use a heap for the last "
    "source needed, but allocating the lists adds work on tiny inputs."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(1, 2)),)

    groups = ([], [], [])
    for row in rows:
        groups[row[1]].append(row)

    wait = itemgetter(2)
    if limit is None or limit >= len(rows):
        for group in groups:
            group.sort(key=wait)
        live, staff, historical = groups
        live.extend(staff)
        live.extend(historical)
        return tuple(live)

    result = []
    for group in groups:
        needed = limit - len(result)
        if needed * 16 < len(group):
            result.extend(nsmallest(needed, group, key=wait))
            break
        group.sort(key=wait)
        if needed < len(group):
            result.extend(group[:needed])
            break
        result.extend(group)
        if len(result) == limit:
            break
    return tuple(result)
