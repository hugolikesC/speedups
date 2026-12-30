from collections import defaultdict


TITLE = "Deferred gift title comparison by match tier"
IDEA = (
    "For one result, keep the rows tied at the lowest tier seen so far and compare "
    "cleaned titles only after the scan. Longer prefixes visit groups in tier order, "
    "but a single large tie can require storing and cleaning every row."
)


def _first(group, secondary):
    return group[0] if len(group) == 1 else min(group, key=secondary)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    if limit == 1:
        rest = iter(rows)
        first = next(rest, None)
        if first is None:
            return ()
        best = first[0]
        tied = [first]
        for row in rest:
            if row[0] <= best:
                if row[0] < best:
                    best = row[0]
                    tied = [row]
                else:
                    tied.append(row)
        return (_first(tied, secondary),)

    groups = defaultdict(list)
    for row in rows:
        groups[row[0]].append(row)
    result = []
    for tier in sorted(groups):
        group = groups[tier]
        if limit == 1:
            result.append(_first(group, secondary))
            break
        if len(group) > 1:
            group.sort(key=secondary)
        if limit is not None:
            if limit < len(group):
                result.extend(group[:limit])
                break
            limit -= len(group)
        result.extend(group)
        if limit == 0:
            break
    return tuple(result)
