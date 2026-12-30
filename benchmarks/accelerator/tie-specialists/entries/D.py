from itertools import islice
from operator import itemgetter


TITLE = "Ticket offsets with stable urgency groups"
IDEA = (
    "Use a table of ticket offsets for compact ranges and sort only shared "
    "tickets by urgency. Wide ranges cost a scan before the fallback to "
    "stable field sorts."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(0, 1)),)

    n = len(rows)
    if limit is not None and limit >= n:
        limit = None
    if n < 64:
        ordered = sorted(rows, key=itemgetter(0, 1))
    else:
        ticket = itemgetter(0)
        urgency = itemgetter(1)
        low = min(rows, key=ticket)[0]
        span = max(rows, key=ticket)[0] - low + 1
        if span > 2 * n:
            ordered = sorted(rows, key=urgency)
            ordered.sort(key=ticket)
        else:
            slots = [None] * span
            shared = False
            for row in rows:
                index = row[0] - low
                prior = slots[index]
                if prior is None:
                    slots[index] = row
                elif type(prior) is tuple:
                    slots[index] = [prior, row]
                    shared = True
                else:
                    prior.append(row)

            if not shared:
                return tuple(islice(filter(None, slots), limit))

            ordered = []
            for group in slots:
                if type(group) is tuple:
                    ordered.append(group)
                elif group is not None:
                    group.sort(key=urgency)
                    ordered.extend(group)
                if limit is not None and len(ordered) >= limit:
                    break

    return tuple(ordered if limit is None else ordered[:limit])
