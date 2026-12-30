from collections import defaultdict
from itertools import chain, islice


TITLE = "Stable tile buckets by sheet and local row"
IDEA = (
    "Tiles on a sheet share the same multiple-of-eight row base, so append "
    "them in input order to eight local row buckets and sort only the sheet IDs. "
    "Sparse sheets still pay for eight lists each."
)


def _new_sheet():
    return [], [], [], [], [], [], [], []


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()

    sheets = defaultdict(_new_sheet)
    for tile in rows:
        sheets[tile[0]][tile[2] & 7].append(tile)

    buckets = chain.from_iterable(map(sheets.get, sorted(sheets)))
    ordered = chain.from_iterable(buckets)
    if limit is not None and limit < len(rows):
        ordered = islice(ordered, limit)
    return tuple(ordered)
