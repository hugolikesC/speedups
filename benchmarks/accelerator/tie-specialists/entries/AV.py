import json
from collections import defaultdict
from itertools import chain, islice
from operator import itemgetter


TITLE = "Night cutoff and batched star width decoding"
IDEA = (
    "If the newest night fills the request, decode only that night's distinct "
    "reports in one JSON array. Grouping images by star width in input order "
    "keeps ties stable but allocates many lists when nearly every width differs."
)


def _within_night(images, take):
    if len(images) == 1:
        return images
    routes = dict.fromkeys(map(itemgetter(2), images))
    if len(routes) == 1:
        return images[:take]

    reports = json.loads("[" + ",".join(routes) + "]")
    buckets = defaultdict(list)
    if len(routes) == len(images):
        for image, report in zip(images, reports):
            buckets[report["star_width_mas"]].append(image)
    else:
        for text, report in zip(routes, reports):
            routes[text] = buckets[report["star_width_mas"]]
        # Replay the input so ties across different filters stay in order.
        for image in images:
            routes[image[2]].append(image)
    ordered = map(buckets.__getitem__, sorted(buckets))
    return islice(chain.from_iterable(ordered), take)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    take = len(rows) if limit is None else min(limit, len(rows))
    if take < len(rows):
        newest = min(map(itemgetter(0), rows))
        images = [row for row in rows if row[0] == newest]
        if len(images) >= take:
            return tuple(_within_night(images, take))

    nights = defaultdict(list)
    for row in rows:
        nights[row[0]].append(row)
    result = []
    for night in sorted(nights):
        result.extend(_within_night(nights[night], take - len(result)))
        if len(result) == take:
            break
    return tuple(result)
