"""Stable two-key ranking by primary partitions."""

from collections import defaultdict


def _prefix(group, secondary, need):
    """Return the requested part of the final group, in stable order."""
    size = len(group)
    if size == 1:
        return group
    if need == 1:
        return (min(group, key=secondary),)
    if need * need < size:
        from heapq import nsmallest
        return nsmallest(need, group, key=secondary)
    group.sort(key=secondary)
    return group if need == size else group[:need]


def _small_keys(groups):
    """Visit primary keys in order until the caller has enough rows."""
    from heapq import heapify, heappop
    pending = list(groups)
    heapify(pending)
    while pending:
        yield heappop(pending)


def rank(rows, primary, secondary, limit=None):
    size = len(rows)
    if not size or limit == 0:
        return ()
    if size == 1:
        return rows
    if limit is None or limit > size:
        limit = size
    if primary is secondary:
        return tuple(_prefix(list(rows), primary, limit))

    groups = defaultdict(list)
    for row in rows:
        groups[primary(row)].append(row)

    # The smallest group by key may supply the entire requested prefix.
    # Its list is private, so it can also hold the accumulated output.
    result = groups.pop(min(groups))
    if len(result) >= limit:
        return tuple(_prefix(result, secondary, limit))
    if len(result) > 1:
        result.sort(key=secondary)

    need = limit - len(result)
    keys = _small_keys(groups) if need * need < len(groups) else sorted(groups)
    for key in keys:
        group = groups.pop(key)
        if len(group) >= need:
            result.extend(_prefix(group, secondary, need))
            break
        if len(group) > 1:
            group.sort(key=secondary)
        result.extend(group)
        need -= len(group)
    return tuple(result)
