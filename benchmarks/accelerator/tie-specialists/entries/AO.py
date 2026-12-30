from heapq import nsmallest
from itertools import chain
from operator import itemgetter


TITLE = "Group panel tag aliases before sorting by site"
IDEA = (
    "Normalize each raw panel tag once, append readings to shared lists for equivalent "
    "tags and use stable site ordering on the lists in tag order. Many distinct tags "
    "can make the extra lists and tag sort expensive."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if len(rows) == 1:
        return (rows[0],)

    by_tag = {}
    aliases = {}
    for row in rows:
        raw = row[1]
        try:
            aliases[raw].append(row)
        except KeyError:
            # Append aliases together immediately to preserve ties across spellings.
            bucket = by_tag.setdefault(secondary(row), [])
            aliases[raw] = bucket
            bucket.append(row)

    tags = sorted(by_tag)
    site = itemgetter(0)
    if limit is not None and limit < len(rows):
        stream = chain.from_iterable(by_tag[tag] for tag in tags)
        return tuple(nsmallest(limit, stream, key=site))

    ordered = []
    for tag in tags:
        ordered.extend(by_tag[tag])
    ordered.sort(key=site)
    return tuple(ordered)
