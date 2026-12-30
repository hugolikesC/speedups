from operator import itemgetter


TITLE = "Shared assembly label buckets by cut length"
IDEA = (
    "Within each cut length, raw spellings point to a shared list for each "
    "normalized assembly label, so interleaved variants retain arrival order. "
    "If most labels are unique, the extra dictionaries may cost more than a direct sort."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    rows = tuple(rows)
    if len(rows) < 2:
        return rows
    if len(rows) < 32:
        # Two stable passes put length first without building composite keys.
        order = sorted(rows, key=secondary)
        order.sort(key=itemgetter(0))
        return tuple(order[:limit])

    by_length = {}
    current = None
    for row in rows:
        if row[0] != current:
            current = row[0]
            tables = by_length.get(current)
            if tables is None:
                tables = by_length[current] = ({}, {})
            spellings, labels = tables
            lookup = spellings.get

        bucket = lookup(row[1])
        if bucket is None:
            bucket = labels.setdefault(secondary(row), [])
            spellings[row[1]] = bucket
        bucket.append(row)

    result = []
    for length in sorted(by_length):
        labels = by_length[length][1]
        for name in sorted(labels):
            bucket = labels[name]
            if limit is not None and len(result) + len(bucket) >= limit:
                result.extend(bucket[:limit - len(result)])
                return tuple(result)
            result.extend(bucket)
    return tuple(result)
