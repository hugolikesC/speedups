"""Check routes that settle into a self-loop or never take a step.

Departure, arrival and parallel updates can differ both in price and in
which lookup fails first. Two variants stop early or consume each fee.
"""


def departing(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        total += weights[state]
        state = links[state]
    return total


def arriving(n, start, links, weights):
    state = start
    total = 11
    for i in range(n):
        state = links[state]
        total -= weights[state]
    return total


def parallel(n, start, links, weights):
    state = start
    total = -3
    for i in range(n):
        state, total = links[state], total + weights[state]
    return total


def until_parked(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        total += weights[state]
        if links[state] == state:
            break
        state = links[state]
    return total


def consume(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        total += weights[state]
        weights[state] = 0
        state = links[state]
    return total


def cases():
    # State 385 is first reached on transfer 385 and stays fixed.
    chain = tuple(range(1, 386)) + (385,)
    charges = (-2, 3) * 192 + (-7, 5)
    broken = chain[:-1] + (386,)
    tests = []
    for fn in (departing, arriving, parallel):
        tests.append((fn, (0, 10, [], []), {}))
        tests.append((fn, (601, 0, [0], [-7]), {}))
        tests.append((fn, (811, 2, [1, 1, 0], [13, -3, 5]), {}))
        for n in (384, 385, 386, 773):
            tests.append((fn, (n, 0, chain, charges), {}))

    tests.extend([
        (departing, (601, 0, [0], [0]), {}),
        (departing, (-1, None, None, None), {}),
        (parallel, (0, None), {"links": None, "weights": None}),
        (arriving, (0.0, 0, [0], [1]), {}),
        (departing, (1, 0, [], []), {}),
        # A final out-of-range destination need not be dereferenced.
        (departing, (386, 0, broken, charges), {}),
        (departing, (387, 0, broken, charges), {}),
        (arriving, (386, 0, broken, charges), {}),
        (parallel, (386, 0, broken, charges), {}),
        (departing, (1, 0, [1], [5]), {}),
        (departing, (2, 0, [1], [5]), {}),
        (arriving, (1, 0, [1], [5]), {}),
        (parallel, (1, 0, [None], [7]), {}),
        (parallel, (2, 0, [None], [7]), {}),
        # Two different failing operations depend on evaluation order.
        (departing, (1, 0, [], [None]), {}),
        (parallel, (1, 0, [], [None]), {}),
        (arriving, (405, -1, (-1,), (5,)), {}),
        (departing, (420, 0, [1, 1, 20], [1, 2]), {}),
        (parallel, (501, True, [0, 1], [0, 1]), {}),
        (departing, (700, 0, [0], [0.1]), {}),
        (departing, (509, 0, [0], [10**26]), {}),
        (parallel, (769, 0), {"weights": [4, 9, -9], "links": [1, 2, 1]}),
        (departing, (417, 0, {0: 1, 1: 1}, {0: 6}), {}),
        (until_parked, (630, 0, [0], [6]), {}),
        (until_parked, (773, 0, chain, charges), {}),
        (consume, (526, 0, [1, 1], [6, 4]), {}),
        (consume, (499, 0, [1, 7], [4, 8]), {}),
        (consume, (0, 0, [0], (5,)), {}),
        (consume, (1, 0, [0], (5,)), {}),
    ])
    return tests
