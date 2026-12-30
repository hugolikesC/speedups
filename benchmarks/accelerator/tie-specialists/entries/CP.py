from collections import defaultdict
from heapq import nsmallest


TITLE = "Select toy trains within car count groups"
IDEA = (
    "Group trains by car count and stop collecting sets with more than one car "
    "once enough one-car sets fill the prefix, using stable heap selection for "
    "a small cut through a large group. A full ranking pays for the groups "
    "and still computes nearly every coupled length."
)


def _single(row):
    return row[1] + row[2][0]


def _pair(row):
    first, second = row[2]
    return row[1] + first + second


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if len(rows) == 1:
        return (rows[0],)
    needed = len(rows) if limit is None else min(len(rows), limit)
    groups = defaultdict(list)
    stream = iter(rows)
    for row in stream:
        size = len(row[2])
        groups[size].append(row)
        if size == 1 and len(groups[1]) == needed:
            for rest in stream:
                size = len(rest[2])
                if size <= 1:
                    groups[size].append(rest)
            break

    result = []
    for size in sorted(groups):
        group = groups[size]
        key = _single if size == 1 else _pair if size == 2 else secondary
        if len(group) > 1:
            if needed == 1:
                result.append(min(group, key=key))
                break
            if 16 * needed < len(group):
                result.extend(nsmallest(needed, group, key=key))
                break
            group.sort(key=key)
        if len(group) >= needed:
            result.extend(group[:needed])
            break
        result.extend(group)
        needed -= len(group)
    return tuple(result)
