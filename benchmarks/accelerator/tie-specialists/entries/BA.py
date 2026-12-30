from bisect import bisect_right
from itertools import chain, islice
from operator import itemgetter


TITLE = "Stable shipper groups with shared waybill mass buckets"
IDEA = (
    "Sort by shipper and decode only tied groups that reach the requested prefix. "
    "Identical waybills share one mass calculation and different waybills with equal "
    "mass enter the same bucket in order, but distinct masses add dictionary overhead."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return tuple(rows)
    take = n if limit is None else min(n, limit)
    shipper = itemgetter(0)
    ordered = sorted(rows, key=shipper)
    parsed = {}

    def mass(row):
        text = row[2]
        value = parsed.get(text)
        if value is None:
            value = parsed[text] = secondary(row)
        return value

    start = 0
    while start < take:
        account = ordered[start][0]
        end = start + 1
        if end == n or ordered[end][0] != account:
            start = end
            continue
        if end + 1 == n or ordered[end + 1][0] != account:
            if mass(ordered[start]) > mass(ordered[end]):
                ordered[start], ordered[end] = ordered[end], ordered[start]
            start = end + 1
            continue

        # Include all contenders even when the cutoff splits this account.
        end = bisect_right(ordered, account, start + 3, key=shipper)
        group = ordered[start:end]
        if take == start + 1:
            ordered[start] = min(group, key=mass)
            break

        buckets = {}
        dispatch = {}
        for row in group:
            text = row[2]
            bucket = dispatch.get(text)
            if bucket is None:
                bucket = dispatch[text] = buckets.setdefault(mass(row), [])
            bucket.append(row)
        stop = min(take, end)
        ranked = chain.from_iterable(map(buckets.__getitem__, sorted(buckets)))
        ordered[start:stop] = islice(ranked, stop - start)
        start = end
    return tuple(ordered[:take])
