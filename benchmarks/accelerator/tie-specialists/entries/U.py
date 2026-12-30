from operator import itemgetter


TITLE = "Shared destination buckets and a stable post sort"
IDEA = (
    "Normalize each printed destination once and append spelling variants to the "
    "same bucket in arrival order, then combine buckets alphabetically and sort "
    "stably by post number. Mostly distinct destinations add dictionary and list "
    "overhead with little reuse."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if len(rows) == 1:
        return (rows[0],)

    spellings = {}
    destinations = {}
    for row in rows:
        text = row[1]
        bucket = spellings.get(text)
        if bucket is None:
            bucket = destinations.setdefault(secondary(row), [])
            spellings[text] = bucket
        bucket.append(row)

    ordered = []
    for name in sorted(destinations):
        ordered.extend(destinations[name])

    by_post = itemgetter(0)
    if limit == 1:
        return (min(ordered, key=by_post),)
    ordered.sort(key=by_post)
    if limit is not None and limit < len(ordered):
        del ordered[limit:]
    return tuple(ordered)
