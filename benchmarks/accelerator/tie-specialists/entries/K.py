from operator import itemgetter


TITLE = "Oven ticket sort with pickup order repair"
IDEA = (
    "Sort by ticket, then repair a shared ticket only when adjacent pickup "
    "times decrease, including the whole ticket at a cutoff. Many small "
    "out-of-order groups can make the scan and repairs expensive."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return tuple(rows)
    if limit == 1:
        return (min(rows, key=itemgetter(0, 1)),)

    if n < 32:
        ordered = sorted(rows, key=itemgetter(0, 1))
    else:
        ordered = sorted(rows, key=itemgetter(0))
        if limit is not None and limit < n:
            # A later row on the boundary ticket can have an earlier pickup.
            stop = limit
            last = ordered[stop - 1][0]
            while stop < n and ordered[stop][0] == last:
                stop += 1
            del ordered[stop:]
            n = stop

        previous = None
        for i, row in enumerate(ordered):
            ticket = row[0]
            if ticket == previous and row[1] < ordered[i - 1][1]:
                # The first inversion triggers one stable repair of this run.
                lo, hi = i - 1, i + 1
                while lo and ordered[lo - 1][0] == ticket:
                    lo -= 1
                while hi < n and ordered[hi][0] == ticket:
                    hi += 1
                if hi - lo == 2:
                    ordered[lo], ordered[i] = row, ordered[lo]
                else:
                    group = ordered[lo:hi]
                    group.sort(key=itemgetter(1))
                    ordered[lo:hi] = group
            previous = ticket

    if limit is not None and limit < n:
        del ordered[limit:]
    return tuple(ordered)
