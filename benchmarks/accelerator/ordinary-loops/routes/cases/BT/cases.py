"""Check route charges with shared tables, changing entries and two-hop moves."""


def depart(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        total += weights[state]
        state = links[state]
    return total


def arrive(n, start, links, weights):
    state = start
    total = 7
    for i in range(n):
        state = links[state]
        total -= weights[state]
    return total


def simultaneous(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        total, state = total + weights[state], links[state]
    return total


def increase(n, start, links, weights):
    state = start
    total = 0
    charges = weights
    for i in range(n):
        total += weights[state]
        charges[state] += 1
        state = links[state]
    return total


def shorten(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        links[state] = links[links[state]]
        total += weights[state]
        state = links[state]
    return total


def double_step(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        total += weights[state]
        state = links[state]
        state = links[state]
    return total


def midpoint(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        state = links[state]
        total += weights[state]
        state = links[state]
    return total


def shared(fn, n, table):
    return fn, (n, 0, table, table), {}


def cases():
    ring = (1, 2, 3, 0)
    fees = (12, -5, 8, -3)
    return (
        (depart, (513, 0, list(ring), list(fees)), {}),
        (depart, (401, -1, (-1, -2), (3, 7)), {}),
        (depart, (0, None, [], []), {}),
        (depart, (409, 0, [1, 0, 80], [5, -8]), {}),
        (depart, (1, 0, [5], [8]), {}),
        (depart, (2, 0, [5], [8]), {}),
        (depart, (2, 0, [1.0, 0], [4, 5]), {}),
        shared(depart, 519, [1, 2, 0]),
        (arrive, (531, 1), {"links": ring, "weights": fees}),
        (arrive, (1, 0, [5], [8]), {}),
        (arrive, (2, 0, [1], [6, 7]), {}),
        shared(arrive, 390, [1, 0]),
        (simultaneous, (517, 0, ring, fees), {}),
        (simultaneous, (1, 0, [], [None]), {}),
        shared(simultaneous, 509, [1, 2, 1]),
        (increase, (410, 0, [0, 1, 2], [0, 1, 2]), {}),
        shared(increase, 3, [0, 1, 2]),
        shared(increase, 4, [0, 1, 2]),
        (increase, (1, 0, [], [4]), {}),
        (shorten, (11, 0, list(ring), list(ring)), {}),
        shared(shorten, 11, list(ring)),
        (shorten, (3, 0, [1, 2, 0], [6]), {}),
        (shorten, (1, 0, ring, fees), {}),
        (double_step, (407, 0, ring, fees), {}),
        (midpoint, (407, 0, ring, fees), {}),
        (double_step, (1, 0, [1], [6]), {}),
        (midpoint, (1, 0, [1], [6, None]), {}),
        (double_step, (5, 0, [1, 0], [3]), {}),
        (midpoint, (5, 0, [1, 0], [3]), {}),
        shared(double_step, 13, [1, 2, 0]),
    )
