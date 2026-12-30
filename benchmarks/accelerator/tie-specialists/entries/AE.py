from collections import defaultdict
from operator import itemgetter


TITLE = "Window buckets with stable wall groups"
IDEA = (
    "Six installation windows let us skip wall ordering beyond the requested "
    "prefix and sort only distinct wall codes in crowded windows. "
    "Partitioning still costs a full pass on an already ordered queue."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(0, 1)),)

    # Window numbers start at one. Append in check-in order.
    windows = ([], [], [], [], [], [], [])
    for row in rows:
        windows[row[0]].append(row)

    remaining = len(rows) if limit is None else min(limit, len(rows))
    wall_of = itemgetter(1)
    selected = []
    for window in windows:
        if not window:
            continue
        if remaining == 1:
            selected.append(min(window, key=wall_of))
            break
        # Eight halls with 24 walls each give at most 192 distinct codes.
        if len(window) < 4 * 192:
            window.sort(key=wall_of)
            groups = (window,)
        else:
            walls = defaultdict(list)
            for row in window:
                walls[row[1]].append(row)
            groups = map(walls.__getitem__, sorted(walls))

        for group in groups:
            if len(group) > remaining:
                selected.extend(group[:remaining])
                return tuple(selected)
            selected.extend(group)
            remaining -= len(group)
            if not remaining:
                return tuple(selected)
    return tuple(selected)
