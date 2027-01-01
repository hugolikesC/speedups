"""Check the exact order of fare and route lookups.

An unused branch may be incomplete. A bad destination can also be harmless
on the last departure, while an arrival fee needs that index immediately.
Unequal table lengths make negative indices relative to different ends.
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
    total = 50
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


def stops_only(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        total += weights[state]
        if i + 1 < n:
            state = links[state]
    return total


def charge_once(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        total += weights[state]
        weights[state] = 0
        state = links[state]
    return total


def cases():
    batch = []
    for fn in (depart, arrive, together):
        batch.extend([
            (fn, (521, 0, [1, 2, 1], [9, -1, 4]), {}),
            (fn, (410, 1), {"links": (1, 2, 0), "weights": (4, -3, 2)}),
            (fn, (0, 99, [], []), {}),
            (fn, (401, 0, [1, 0, 72], [2, -4, "closed"]), {}),
            (fn, (401, 2, [1, 0, 72], [2, -4, "closed"]), {}),
            (fn, (1, 0, [None], [7]), {}),
            (fn, (2, 0, [None], [7]), {}),
            (fn, (407, 0, [0, "stale"], [9]), {}),
            (fn, (407, 0, [0], [9, None]), {}),
            (fn, (403, -1, [1, 0], [10, -6, 2]), {}),
            # An invalid addition and a missing link compete on the same step.
            (fn, (1, 0, [], [None]), {}),
        ])

    # The first missing entry lies just beyond a long, valid path.
    for n in (385, 386):
        batch.append((depart, (n, 0, list(range(1, 386)), [3] * 385), {}))
        batch.append((arrive, (n, 0, list(range(1, 386)), [3] * 386), {}))

    batch.extend([
        (depart, (1, 0, [1, 1], [10]), {}),
        (depart, (2, 0, [1, 1], [10]), {}),
        (depart, (461, 0, [0, 1], [3.5, None]), {}),
        (arrive, (1, 1, [0, 0], [10]), {}),
        (arrive, (1, 0, [1], [10, 12]), {}),
        (arrive, (2, 0, [1], [10, 12]), {}),
        (stops_only, (1, 0, [], [99]), {}),
        (stops_only, (2, 0, [], [99]), {}),
        (stops_only, (2, 0, [1], [3, 4]), {}),
        (stops_only, (3, 0, [1], [3, 4]), {}),
        (charge_once, (399, 0, [1, 0], [10, 7]), {}),
        (charge_once, (2, 0, [1], [10, 7]), {}),
        (charge_once, (1, 0, [0], (8,)), {}),
    ])
    return batch
