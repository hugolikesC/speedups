from collections import defaultdict
from itertools import chain, islice


TITLE = "Season groups and stable stock margin buckets"
IDEA = (
    "Split the four display seasons in arrival order and decode stock only for "
    "seasons needed by the prefix. Large groups share a decimal lookup table "
    "and sort only distinct margins, which adds overhead when margins rarely tie."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    stop = len(rows) if limit is None else min(len(rows), limit)
    seasons = ([], [], [], [])
    for row in rows:
        seasons[row[0]].append(row)

    result = []
    numbers = None
    for group in seasons:
        if not group:
            continue
        need = stop - len(result)
        if len(group) == 1:
            result.append(group[0])
        elif len(group) <= 67:
            # At most 67 usual margins, from -24 through 42.
            if need == 1:
                result.append(min(group, key=secondary))
                break
            group.sort(key=secondary)
            result.extend(group if need >= len(group) else group[:need])
        else:
            if numbers is None:
                numbers = {str(i): i for i in range(49)}
            buckets = defaultdict(list)
            for row in group:
                stock, held, target = row[3].split("|")
                try:
                    margin = numbers[stock] - numbers[held] - numbers[target]
                except KeyError:
                    margin = int(stock) - int(held) - int(target)
                buckets[margin].append(row)
            ordered = map(buckets.__getitem__, sorted(buckets))
            result.extend(islice(chain.from_iterable(ordered), need))
        if len(result) == stop:
            break
    return tuple(result)
