from itertools import chain, islice


TITLE = "Stable paper size buckets with a raw label lookup"
IDEA = (
    "Within each paper weight, raw labels that normalize to the same size "
    "share one list of tickets in arrival order. Only distinct weight and "
    "size pairs need sorting, but the lookup tables add overhead when "
    "nearly every label is different."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    if len(rows) < 2:
        return tuple(rows)
    if len(rows) <= 16:
        # Avoid setting up two tables for a small batch.
        return tuple(sorted(rows, key=lambda r: (r[0], secondary(r)))[:limit])

    labels = {}
    groups = {}
    for row in rows:
        try:
            labels[row[0]][row[1]].append(row)
        except KeyError:
            # Resolve aliases before appending so complete ties stay interleaved.
            group = groups.setdefault((row[0], secondary(row)), [])
            labels.setdefault(row[0], {})[row[1]] = group
            group.append(row)

    if len(groups) == 1:
        return tuple(rows[:limit])
    ordered = chain.from_iterable(map(groups.__getitem__, sorted(groups)))
    if limit is None or limit >= len(rows):
        return tuple(ordered)
    return tuple(islice(ordered, limit))
