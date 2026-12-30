from collections import defaultdict
from datetime import datetime, timezone
from heapq import heapify, heapreplace, nsmallest
from itertools import islice

TITLE = "Heap cutoff with stable survey field groups"
IDEA = (
    "Keep every target through the heap's cutoff field and compare UTC deadlines "
    "only within ties. One crowded field can still require storing every target."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    need = len(rows) if limit is None else min(limit, len(rows))
    fields = defaultdict(list)
    if 2 * need < len(rows):
        pending = iter(rows)
        heap = []
        for row in islice(pending, need):
            fields[row[0]].append(row)
            heap.append(-row[0])
        heapify(heap)
        cutoff = -heap[0]
        for row in pending:
            field = row[0]
            if field > cutoff:
                continue
            fields[field].append(row)
            if field < cutoff:
                heapreplace(heap, -field)
                if (boundary := -heap[0]) < cutoff:
                    # Every smaller field was represented in the heap.
                    del fields[cutoff]
                    cutoff = boundary
    else:
        for row in rows:
            fields[row[0]].append(row)

    dates = {}

    def deadline(row):
        text = row[1]
        value = dates.get(text)
        if value is None:
            value = datetime.fromisoformat(text).astimezone(timezone.utc)
            dates[text] = value
        return value

    result = []
    for field in sorted(fields):
        group = fields[field]
        left = need - len(result)
        if 4 * left < len(group):
            result.extend(nsmallest(left, group, key=deadline))
            break
        if len(group) > 1:
            group.sort(key=deadline)
        result.extend(group if len(group) <= left else group[:left])
        if len(result) == need:
            break
    return tuple(result)
