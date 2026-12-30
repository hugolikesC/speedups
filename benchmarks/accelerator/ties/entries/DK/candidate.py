"""Stable ranking by primary groups and local secondary order."""
from collections import defaultdict


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if len(rows) == 1:
        return rows

    left = len(rows) if limit is None else min(limit, len(rows))
    groups = defaultdict(list)
    for row in rows:
        groups[primary(row)].append(row)

    order = (min(groups),) if left == 1 else sorted(groups)
    result = []
    for key in order:
        group = groups.pop(key)
        size = len(group)
        if size > 1 and primary is not secondary:
            if left == 1:
                result.append(min(group, key=secondary))
                break
            if left * left < size:
                # Only the final group can need a short, stable prefix.
                from heapq import nsmallest
                group = nsmallest(left, group, key=secondary)
            else:
                group.sort(key=secondary)

        if len(group) > left:
            group = group[:left]
        if result:
            result.extend(group)
        else:
            # The first list belongs to this call and can hold the output.
            result = group
        left -= len(group)
        if not left:
            break
    return tuple(result)
