from collections import defaultdict
from heapq import nsmallest


TITLE = "Defer quote parsing until the first design is known"
IDEA = (
    "For one slot, track the lowest design code and keep the first offer "
    "for each distinct quote under that code, parsing only the final contenders. "
    "Many distinct quotes for the winning design still need storage and decoding."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()

    if limit == 1:
        offers = iter(rows)
        first = next(offers)
        code = first[0]
        contenders = None
        for row in offers:
            if row[0] > code:
                continue
            if row[0] != code:
                code = row[0]
                first = row
                contenders = None
            elif row[2] != first[2]:
                if contenders is None:
                    contenders = {first[2]: first}
                contenders.setdefault(row[2], row)
        if contenders is None:
            return (first,)
        return (min(contenders.values(), key=secondary),)

    # Every earlier design contributes at least one position to the prefix.
    groups = defaultdict(list)
    for row in rows:
        groups[row[0]].append(row)
    need = len(rows) if limit is None else min(limit, len(rows))
    codes = sorted(groups) if need >= len(groups) else nsmallest(need, groups)
    result = []
    for code in codes:
        group = groups[code]
        if len(group) > need:
            result.extend(nsmallest(need, group, key=secondary))
            break
        if len(group) > 1:
            group.sort(key=secondary)
        result.extend(group)
        need -= len(group)
        if not need:
            break
    return tuple(result)
