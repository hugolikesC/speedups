from collections import defaultdict
from itertools import chain, islice


TITLE = "Stable bird name and walk buckets"
IDEA = (
    "Normalize each spelling once and append variants to the same name bucket "
    "in arrival order. Visiting names alphabetically before grouping by walk "
    "leaves only distinct keys to sort, but even a short prefix requires two full passes."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    if len(rows) < 2:
        return tuple(rows)

    by_name = defaultdict(list)
    spellings = {}
    for row in rows:
        text = row[1]
        bucket = spellings.get(text)
        if bucket is None:
            # The name key depends only on the raw spelling.
            bucket = spellings[text] = by_name[secondary(row)]
        bucket.append(row)

    # Stable distribution on the primary key preserves the name order
    # within each walk, including arrival order for complete ties.
    by_walk = defaultdict(list)
    for name in sorted(by_name):
        for row in by_name[name]:
            by_walk[row[0]].append(row)

    ordered = chain.from_iterable(map(by_walk.__getitem__, sorted(by_walk)))
    if limit is not None and limit < len(rows):
        ordered = islice(ordered, limit)
    return tuple(ordered)
