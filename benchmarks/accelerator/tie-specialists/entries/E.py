from heapq import nsmallest
from operator import itemgetter


TITLE = "Minimum stock code with deferred dispatch decoding"
IDEA = (
    "For one result, keep only the first offer per JSON string tied at the "
    "lowest stock code and decode those offers after the scan. Larger prefixes "
    "decode only tied groups but still require sorting the whole catalogue by code."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        stream = iter(rows)
        first = next(stream)
        lowest = first[0]
        ties = None
        for row in stream:
            if row[0] <= lowest:
                if row[0] < lowest:
                    first = row
                    lowest = row[0]
                    ties = None
                else:
                    if ties is None:
                        ties = {first[3]: first}
                    ties.setdefault(row[3], row)
        # Equal JSON implies equal dispatch days. Insertion order breaks ties.
        if ties is not None and len(ties) > 1:
            first = min(ties.values(), key=secondary)
        return (first,)

    days = {}

    def dispatch(row):
        text = row[3]
        value = days.get(text)
        if value is None:
            days[text] = value = secondary(row)
        return value

    ordered = sorted(rows, key=itemgetter(0))
    n = len(ordered)
    take = n if limit is None else min(limit, n)
    start = 0
    while start < take:
        code = ordered[start][0]
        stop = start + 1
        while stop < n and ordered[stop][0] == code:
            stop += 1
        if stop > start + 1:
            group = ordered[start:stop]
            if stop > take:
                ordered[start:take] = nsmallest(take - start, group, key=dispatch)
                break
            group.sort(key=dispatch)
            ordered[start:stop] = group
        start = stop
    del ordered[take:]
    return tuple(ordered)
