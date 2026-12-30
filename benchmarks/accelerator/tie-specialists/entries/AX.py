from operator import itemgetter


TITLE = "Lightness buckets and a stable sort for custom dye requests"
IDEA = (
    "Separate lightness buckets put stock first and let a stable sort on "
    "request number alone order the custom swatches. If all requests are "
    "distinct, distributing rows by lightness adds work without resolving ties."
)


def _flatten(buckets):
    rows = buckets[1]
    for bucket in buckets[2:]:
        rows.extend(bucket)
    return rows


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(0, 3)),)

    if len(rows) <= 20:
        ordered = sorted(rows, key=itemgetter(0, 3))
    else:
        # Lightness grades run from 1 to 10. Keep scan order in each bucket.
        stock = [[] for _ in range(11)]
        custom = [[] for _ in range(11)]
        for row in rows:
            (custom if row[0] else stock)[row[3]].append(row)

        # Stock is request zero. A prefix ending here needs no custom sort.
        ordered = _flatten(stock)
        if len(ordered) < len(rows) and (limit is None or len(ordered) < limit):
            tail = _flatten(custom)
            tail.sort(key=itemgetter(0))
            ordered.extend(tail)

    if limit is not None and limit < len(ordered):
        return tuple(ordered[:limit])
    return tuple(ordered)
