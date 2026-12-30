from operator import itemgetter


TITLE = "Group aisles before sorting by order number"
IDEA = (
    "Collect lines in the eight aisle buckets in arrival order, concatenate "
    "from A through H and stably sort by order number alone. This avoids "
    "a pair key per line, but a short prefix can still require sorting "
    "the entire pick list."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(0, 1)),)

    if len(rows) < 32:
        ordered = sorted(rows, key=itemgetter(0, 1))
    else:
        aisles = {code: [] for code in "ABCDEFGH"}
        try:
            for row in rows:
                aisles[row[1]].append(row)
        except KeyError:
            # An expanded aisle catalogue can still use the exact pair order.
            ordered = sorted(rows, key=itemgetter(0, 1))
        else:
            ordered = []
            for group in aisles.values():
                ordered.extend(group)
            ordered.sort(key=itemgetter(0))

    if limit is not None and limit < len(ordered):
        return tuple(ordered[:limit])
    return tuple(ordered)
