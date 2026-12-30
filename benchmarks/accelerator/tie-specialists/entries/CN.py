from collections import defaultdict
from heapq import nsmallest
from itertools import groupby
from operator import itemgetter


TITLE = "Stable rack runs with local supplier code sorting"
IDEA = (
    "Merge runs of the same rack in arrival order, then sort only the racks "
    "needed for the requested tickets by cleaned supplier code. "
    "Interleaved racks create many short runs and add grouping overhead."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if len(rows) == 1:
        return (rows[0],)

    # The rack number is the first field. A rack may recur anywhere.
    racks = defaultdict(list)
    for number, run in groupby(rows, itemgetter(0)):
        racks[number].extend(run)

    remaining = len(rows) if limit is None else limit
    result = []
    for number in sorted(racks):
        tickets = racks.pop(number)
        size = len(tickets)
        if remaining < size:
            if remaining == 1:
                result.append(min(tickets, key=secondary))
            elif 16 * remaining < size:
                result.extend(nsmallest(remaining, tickets, key=secondary))
            else:
                tickets.sort(key=secondary)
                result.extend(tickets[:remaining])
            break
        if size > 1:
            tickets.sort(key=secondary)
        if result:
            result.extend(tickets)
        else:
            result = tickets
        remaining -= size
        if remaining == 0:
            break
    return tuple(result)
