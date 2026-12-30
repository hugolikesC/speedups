from heapq import nsmallest
from itertools import chain, islice
from operator import itemgetter


TITLE = "Interleaved forecast buckets by station"
IDEA = (
    "For closely spaced station numbers, append forecasts to station buckets "
    "for each observed lead hour and interleave the buckets in hour order. "
    "Sparse stations or many lead hours can waste space, so the method "
    "limits the bucket count and falls back to stable field sorts."
)


def _order(rows):
    station = itemgetter(0)
    n = len(rows)
    if n >= 256:
        low = min(rows, key=station)[0]
        span = max(rows, key=station)[0] - low + 1
        if 2 * span <= n:
            hours = {}
            for row in rows:
                try:
                    buckets = hours[row[1]]
                except KeyError:
                    if (len(hours) + 1) * span > n:
                        break
                    buckets = hours[row[1]] = [[] for _ in range(span)]
                buckets[row[0] - low].append(row)
            else:
                count = len(hours)
                if count == 1:
                    return chain.from_iterable(buckets)
                ordered = [None] * (span * count)
                for i, hour in enumerate(sorted(hours)):
                    ordered[i::count] = hours[hour]
                return chain.from_iterable(ordered)

    # The stable station sort preserves the hour order within each station.
    ordered = sorted(rows, key=itemgetter(1))
    ordered.sort(key=station)
    return ordered


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    if limit is not None and (limit == 1 or limit <= n // 32):
        return tuple(nsmallest(limit, rows, key=itemgetter(0, 1)))
    ordered = _order(rows)
    if limit is not None and limit < n:
        ordered = islice(ordered, limit)
    return tuple(ordered)
