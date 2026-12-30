from heapq import nsmallest

TITLE = "Stable trainset ordering by minute of day"
IDEA = (
    "Multiplying the trainset number by 1440 and adding the minute of day gives one integer key that preserves both priorities and complete ties. "
    "A heap can select a short prefix, though nearly ordered cards can make a full stable sort cheaper."
)


def _slot(card):
    return card[0] * 1440 + card[1]


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit is None or limit >= len(rows):
        return tuple(sorted(rows, key=_slot))
    if limit == 1:
        return (min(rows, key=_slot),)
    if limit <= len(rows) // 16:
        return tuple(nsmallest(limit, rows, key=_slot))
    ordered = sorted(rows, key=_slot)
    del ordered[limit:]
    return tuple(ordered)
