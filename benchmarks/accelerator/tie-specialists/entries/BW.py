from heapq import nsmallest
from itertools import groupby
from operator import itemgetter
import json


TITLE = "Stable reel groups with direct scan number extraction"
IDEA = (
    "Sort by reel first, then read scan numbers only in tied groups needed "
    "for the requested output. The two numeric fields allow direct extraction "
    "in either order, but escaped field names or spaces before the scan colon "
    "can require full JSON decoding."
)


def _scan(row):
    payload = row[2]
    # Locate the field by name regardless of its position in the object.
    _, marker, tail = payload.rpartition('"scan":')
    if not marker or payload.count(":") != 2:
        return json.loads(payload)["scan"]
    token, comma, _ = tail.partition(",")
    return int(token if comma else token.rstrip("} \t\n\r"))


def _take(group, count):
    if len(group) == 1:
        return group
    if count * count < len(group):
        return nsmallest(count, group, key=_scan)
    group.sort(key=_scan)
    if count < len(group):
        del group[count:]
    return group


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    count = len(rows) if limit is None else min(limit, len(rows))
    reel = itemgetter(0)
    ordered = sorted(rows, key=reel)
    if ordered[0][0] == ordered[-1][0]:
        return tuple(_take(ordered, count))

    answer = []
    for _, group in groupby(ordered, reel):
        answer.extend(_take(list(group), count - len(answer)))
        if len(answer) == count:
            break
    return tuple(answer)
