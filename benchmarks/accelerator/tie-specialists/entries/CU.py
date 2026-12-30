from collections import defaultdict


TITLE = "Watering schedule with a partial radix sort"
IDEA = (
    "Group runs by day, then split a large cutoff day by the first character "
    "of the folded label after leading whitespace so only needed groups get "
    "full name normalization. A shared initial adds a pass without pruning."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    if len(rows) < 2:
        return tuple(rows)
    target = len(rows) if limit is None else min(limit, len(rows))
    days = defaultdict(list)
    for row in rows:
        days[row[0]].append(row)

    result = []
    for day in sorted(days):
        runs = days[day]
        needed = target - len(result)
        if len(runs) > 64 and len(runs) > 3 * needed:
            # Whitespace collapse preserves the first nonspace folded character.
            # The empty key sorts before any nonempty label.
            initials = defaultdict(list)
            for row in runs:
                initials[row[1].casefold().lstrip()[:1]].append(row)
            groups = map(initials.__getitem__, sorted(initials))
        else:
            groups = (runs,)

        for group in groups:
            needed = target - len(result)
            if needed == 1:
                result.append(min(group, key=secondary))
                return tuple(result)
            if len(group) > 1:
                group.sort(key=secondary)
            if len(group) >= needed:
                result.extend(group[:needed])
                return tuple(result)
            result.extend(group)
    return tuple(result)
