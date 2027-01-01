"""A route can leave the table on its last move without a failed read.

Departure billing need not look up the final state. Arrival billing and
writes to a destination do. When a later lookup fails, earlier edits to
the caller's tables must remain visible. A circuit that closes its links
as it goes cannot safely replay a previous visit.
"""


def depart(n, start, links, fees):
    state = start
    total = 0
    for i in range(n):
        total += fees[state]
        state = links[state]
    return total


def arrive(n, start, links, fees):
    total = 20
    state = start
    for i in range(n):
        state = links[state]
        total -= fees[state]
    return total


def paired(n, start, links, fees):
    state = start
    total = 0
    for i in range(n):
        state, total = links[state], total + fees[state]
    return total


def close_links(n, start, links, fees):
    state = start
    total = 0
    for i in range(n):
        total += fees[state]
        # Read the old successor before closing the departing link.
        links[state], state = len(links), links[state]
    return total


def waive_next(n, start, links, fees):
    state = start
    total = 0
    for i in range(n):
        total += fees[state]
        # Python assigns state first, then indexes fees at the new state.
        state, fees[state] = links[state], 0
    return total


def _lane(last):
    return list(range(1, 512)) + [last]


def cases():
    batch = [
        (depart, (701, 0, [1, 2, 1], [4, 9, -2]), {}),
        (paired, (600, 0), {"links": (1, 0), "fees": (4, -7)}),
        (arrive, (521, 0, [1, 0, 500], [7, -3, 1]), {}),
        (arrive, (512, 0, _lane(-512), [7] + [1] * 511), {}),
        (arrive, (512, 0, _lane(512), [1] * 512 + [-8]), {}),
        (waive_next, (2, 0, [1, 2, 0], [3, 5, 7]), {}),
        (close_links, (1, 1, [1, 2, 0], [3, 5, 7]), {}),
    ]
    # The 512th move reaches the first missing index.
    for fn, n in ((depart, 512), (depart, 513), (arrive, 511),
                  (arrive, 512), (waive_next, 512)):
        batch.append((fn, (n, 0, _lane(512), [2] * 511 + [-9]), {}))

    # At step 513, adding None and reading a missing link compete.
    # The order of the two reads determines the exception class.
    for fn in (depart, paired):
        batch.append((fn, (513, 0, _lane(512), [1] * 512 + [None]), {}))

    # All links start valid. Only revisiting a closed stop exposes the edit.
    for n in (513, 514):
        batch.append((close_links, (n, 0, _lane(0), [1] * 512), {}))
    return batch
