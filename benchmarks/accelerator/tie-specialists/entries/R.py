from heapq import nsmallest
from operator import itemgetter


TITLE = "Bucket patterns by yarn total before sorting by code"
IDEA = (
    "Decode each distinct materials record once, append patterns with equal totals "
    "to a shared list, then concatenate by increasing total and sort stably by yarn code. "
    "A separate list per total costs space when most totals differ."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if len(rows) == 1:
        return (rows[0],)

    code = itemgetter(0)
    selected = rows
    if limit is not None and limit <= len(rows) // 8:
        # No larger code can enter the prefix. Keep the entire boundary tie.
        last = nsmallest(limit, map(code, rows))[-1]
        selected = (row for row in rows if row[0] <= last)

    records = {}
    totals = {}
    for row in selected:
        text = row[2]
        bucket = records.get(text)
        if bucket is None:
            bucket = totals.setdefault(secondary(row), [])
            records[text] = bucket
        bucket.append(row)

    ordered = []
    for total in sorted(totals):
        ordered.extend(totals[total])
    ordered.sort(key=code)
    if limit is not None and limit < len(ordered):
        del ordered[limit:]
    return tuple(ordered)
