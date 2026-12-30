from bisect import bisect_left, bisect_right
from operator import itemgetter


def _one(rows, primary, secondary):
    it = iter(rows)
    best = next(it)
    first = primary(best)
    second = None
    for row in it:
        p = primary(row)
        if p < first:
            best, first, second = row, p, None
        elif p == first:
            if second is None:
                second = secondary(best)
            s = secondary(row)
            if s < second:
                best, second = row, s
    return (best,)


def rank(rows, primary, secondary, limit=None):
    k = len(rows) if limit is None else min(len(rows), limit)
    if not k:
        return ()
    if k == 1:
        return _one(rows, primary, secondary)

    def score(entry):
        if entry[2] is None:
            entry[2] = secondary(entry[1])
        return entry[2]

    first = itemgetter(0)
    batch = []
    capacity = 2 * k
    high = last = None
    for row in rows:
        p = primary(row)
        s = None
        if high is not None:
            if p > high:
                continue
            if last is not None and p == high:
                s = secondary(row)
                if s >= last:
                    continue
        batch.append([p, row, s])
        if len(batch) == capacity:
            batch.sort(key=first)
            high = batch[k - 1][0]
            last = None
            # Only a tie crossing the cut can change membership.
            if batch[k][0] == high:
                lo = bisect_left(batch, high, 0, k, key=first)
                hi = bisect_right(batch, high, k, key=first)
                batch[lo:hi] = sorted(batch[lo:hi], key=score)
                last = batch[k - 1][2]
            del batch[k:]

    batch.sort(key=first)
    size = len(batch)
    lo = 0
    while lo < k:
        hi = lo + 1
        while hi < size and batch[hi][0] == batch[lo][0]:
            hi += 1
        if hi > lo + 1:
            batch[lo:hi] = sorted(batch[lo:hi], key=score)
        lo = hi
    del batch[k:]
    return tuple(map(itemgetter(1), batch))
