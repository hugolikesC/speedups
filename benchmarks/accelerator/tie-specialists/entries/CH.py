from bisect import bisect_right
from operator import itemgetter


TITLE = "Packed book numbers and active hold days"
IDEA = (
    "Multiplying the book number by 64 and subtracting active days gives a "
    "single sortable integer for waits from 0 to 63 days. A wait outside that "
    "range forces a fresh sort using both original keys."
)


def _packed(row):
    days = sum(row[2])
    if days >> 6:
        raise OverflowError
    return row[0] * 64 - days


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        first = min(map(itemgetter(0), rows))
        holds = (row for row in rows if row[0] == first)
        return (max(holds, key=lambda row: sum(row[2])),)

    partial = limit is not None and limit < len(rows)
    if partial and limit <= len(rows) // 4:
        # Every hold on the boundary book can still win a place.
        book = itemgetter(0)
        by_book = sorted(rows, key=book)
        end = bisect_right(by_book, by_book[limit - 1][0], lo=limit, key=book)
        del by_book[end:]
        rows = by_book

    try:
        ordered = sorted(rows, key=_packed)
    except OverflowError:
        ordered = sorted(rows, key=lambda row: (primary(row), secondary(row)))
    if partial:
        del ordered[limit:]
    return tuple(ordered)
