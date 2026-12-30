"""Stable ranking with deferred secondary comparisons."""

from itertools import islice


class _Later:
    __slots__ = ("row", "secondary", "value")

    def __init__(self, row, secondary):
        self.row = row
        self.secondary = secondary
        self.value = None

    def __lt__(self, other):
        # None is outside the key domain. Each object represents one occurrence.
        if self.value is None:
            self.value = self.secondary(self.row)
        if other.value is None:
            other.value = other.secondary(other.row)
        return self.value < other.value


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    if len(rows) < 2:
        return rows
    if primary is secondary:
        ordered = sorted(rows, key=primary)
        if limit is not None:
            del ordered[limit:]
        return tuple(ordered)

    def key(row):
        return primary(row), _Later(row, secondary)

    if limit is None or limit >= len(rows):
        return tuple(sorted(rows, key=key))

    stream = iter(rows)
    pool = sorted(map(key, islice(stream, limit)))
    cutoff, last = pool[-1]
    capacity = 2 * limit
    for row in stream:
        first = primary(row)
        if first > cutoff:
            continue
        later = _Later(row, secondary)
        if first == cutoff and not later < last:
            continue
        pool.append((first, later))
        # The previous best prefix still rules out worse rows until we trim.
        if len(pool) == capacity:
            pool.sort()
            del pool[limit:]
            cutoff, last = pool[-1]

    if len(pool) > limit:
        pool.sort()
        del pool[limit:]
    return tuple(later.row for _, later in pool)
