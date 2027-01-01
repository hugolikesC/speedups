"""Check Python index rules at the start and end of a route.

An invalid destination can be harmless on the last move. Whether it is
read depends on which end of a leg is charged and how the loop finishes.
"""


def depart(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        total += weights[state]
        state = links[state]
    return total


def arrive(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        state = links[state]
        total -= weights[state]
    return total


def together(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        state, total = links[state], total + weights[state]
    return total


def settlement(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        total += weights[state]
        state = links[state]
    return total + weights[state]


def numbered(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        total += weights[state] + state
        state = links[state]
    return total


def cases():
    rows = []
    for start in (0, 2, -1, -3, -4, 3, True, 0.5, None, -(2**80)):
        rows.append((depart, (407, start, [1, 2, 0], [7, -3, 9]), {}))

    for fn in (depart, arrive, together):
        rows.append((fn, (0, -1, [], ()), {}))
        rows.append((fn, (405, -2, (-1, 0, -3), (2, -7, 4)), {}))
        # Both reads fail. List and tuple errors identify the first lookup.
        rows.append((fn, (1, 3, [0], (7,)), {}))

    # The 385th transition reaches the upper bound, just below the
    # negative bound, or exactly the first valid negative index.
    for destination in (385, -386, -385):
        path = list(range(1, 385)) + [destination]
        charges = [i % 11 - 4 for i in range(385)]
        for fn, steps in ((depart, 385), (depart, 386), (arrive, 385),
                          (together, 385), (settlement, 385)):
            rows.append((fn, (steps, 0, path.copy(), charges.copy()), {}))

    rows.extend([
        (depart, (-1, None, [], []), {}),
        (depart, (1, 0, [None], [13]), {}),
        (depart, (2, 0, [None], [13]), {}),
        (arrive, (1, 0, [None], [13]), {}),
        (together, (1, 0, [1.5], [13]), {}),
        (together, (2, 0, [1.5], [13]), {}),
        (settlement, (0, -1, [], [8]), {}),
        (settlement, (0, -2, [], [8]), {}),
        # Resolve negative indices against each sequence's own length.
        (depart, (512, -1, [0, 1], [4, -5, 8]), {}),
        (arrive, (513, 2, [0, 1, -1], [4, -5]), {}),
        (depart, (401,), dict(start=0, links=[0, 9], weights=[5, 6])),
        # A negative index and its positive alias have different labels.
        (numbered, (401, -1, [1, 1], [2, 3]), {}),
        (numbered, (401, 1, [1, -1], [2, 3]), {}),
    ])
    return rows
