from collections import defaultdict
from operator import itemgetter


TITLE = "Weekday buckets with stable start-time groups"
IDEA = (
    "Group listings by screening day and, on larger inputs, sort only the "
    "occupied start minutes within each day. Lists preserve feed order for "
    "simultaneous shows but can waste space when most start times differ."
)


def _groups(rows):
    # The day field runs from 1 through 7. Slot zero stays empty.
    if len(rows) < 7 * 64:
        days = [[] for _ in range(8)]
        for row in rows:
            days[row[0]].append(row)
        minute = itemgetter(1)
        for day in days:
            if day:
                day.sort(key=minute)
                yield day
    else:
        days = [defaultdict(list) for _ in range(8)]
        for row in rows:
            days[row[0]][row[1]].append(row)
        for day in days:
            for minute in sorted(day):
                yield day[minute]


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return tuple(rows)
    if limit == 1:
        return (min(rows, key=itemgetter(0, 1)),)
    if n < 32:
        ordered = sorted(rows, key=itemgetter(0, 1))
        if limit is not None and limit < n:
            del ordered[limit:]
        return tuple(ordered)

    ordered = []
    if limit is None or limit >= n:
        for group in _groups(rows):
            ordered.extend(group)
    else:
        for group in _groups(rows):
            remaining = limit - len(ordered)
            if len(group) >= remaining:
                ordered.extend(group[:remaining])
                break
            ordered.extend(group)
    return tuple(ordered)
