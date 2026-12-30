from collections import defaultdict


TITLE = "Lowest berth with deferred commodity normalization"
IDEA = (
    "For one lot, keep the first row for each spelling at the lowest berth seen "
    "and normalize only the final contenders. Larger requests group by berth "
    "and share normalized names, with extra dictionary work when names are unique."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()

    if limit == 1:
        stream = iter(rows)
        first = next(stream)
        berth = first[0]
        contenders = None
        for row in stream:
            if row[0] <= berth:
                if row[0] < berth:
                    first, berth, contenders = row, row[0], None
                elif row[1] != first[1]:
                    if contenders is None:
                        contenders = {first[1]: first}
                    contenders.setdefault(row[1], row)
        if contenders is None:
            return (first,)
        # Distinct spellings can normalize to a tie. Retain insertion order.
        return (min(contenders.values(), key=secondary),)

    groups = defaultdict(list)
    for row in rows:
        groups[row[0]].append(row)
    names = {}

    def commodity(row):
        value = names.get(row[1])
        if value is None:
            value = names[row[1]] = secondary(row)
        return value

    result = []
    left = len(rows) if limit is None else min(limit, len(rows))
    for berth in sorted(groups):
        lots = groups[berth]
        if len(lots) > 1:
            if left == 1:
                result.append(min(lots, key=commodity))
                break
            lots.sort(key=commodity)
        if left < len(lots):
            result.extend(lots[:left])
            break
        result.extend(lots)
        left -= len(lots)
        if not left:
            break
    return tuple(result)
