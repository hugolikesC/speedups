from operator import itemgetter


TITLE = "Hex colour buckets with stable arm ordering"
IDEA = (
    "Partition by successive hex digits and refine only the bucket containing "
    "the last requested lamp. Stable sorts by arm length and then colour keep "
    "mount ties in input order, though long common prefixes can force extra scans."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(0, 1)),)

    need = len(rows) if limit is None else min(limit, len(rows))
    colour = itemgetter(0)
    length = itemgetter(1)
    result = []
    digit = 1  # The initial hash mark is common to every colour.
    while digit < 7 and len(rows) >= 64 and 2 * need < len(rows):
        buckets = {c: [] for c in "0123456789ABCDEF"}
        for row in rows:
            buckets[row[0][digit]].append(row)
        digit += 1
        for group in buckets.values():
            if not group:
                continue
            if len(group) >= need:
                rows = group
                break
            group.sort(key=length)
            if digit < 7:
                group.sort(key=colour)
            result.extend(group)
            need -= len(group)

    # A partition leaves a private list. Copy only an unpartitioned input.
    tail = list(rows) if digit == 1 else rows
    tail.sort(key=length)
    if digit < 7:
        tail.sort(key=colour)
    del tail[need:]
    if not result:
        return tuple(tail)
    result.extend(tail)
    return tuple(result)
