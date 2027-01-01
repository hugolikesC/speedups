"""Test which edge earns a charge, including negative fees and the closing leg.

Changing the sign, shifting one category lookup or skipping the first step
can change the answer. A free transition must still perform its lookups.
"""


def changes(n, start, links, kinds, fee):
    total = 0
    state = start
    for step in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total += fee
        state = destination
    return total


def same_zone(n, start, links, kinds):
    total = -9
    state = start
    for step in range(n):
        destination = links[state]
        if kinds[destination] == kinds[state]:
            total += 4
        state = destination
    return total


def rebate(n, start, links, kinds, fee):
    total = 11
    state = start
    for step in range(n):
        destination = links[state]
        if kinds[state] != kinds[destination]:
            total -= fee
        state = destination
    return total


def shifted(n, start, links, kinds, fee, offset):
    total = 0
    state = start
    for step in range(n):
        destination = links[state]
        if kinds[destination + offset] != kinds[state]:
            total += fee
        state = destination
    return total


def uphill(n, start, links, kinds, fee):
    total = 0
    state = start
    for step in range(n):
        destination = links[state]
        if kinds[destination] > kinds[state]:
            total += fee
        state = destination
    return total


def between_stops(n, start, links, kinds, fee):
    total = 0
    state = start
    for step in range(1, n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total += fee
        state = destination
    return total


def cases():
    # Two approach edges, then the final two edges of each lap change zone.
    links = [1, 2, 3, 4, 5, 2]
    kinds = [-3, -3, 4, 4, 4, -3]
    return (
        (changes, (0, 7, [], [], 9), {}),
        (changes, (1, 0, [1, 0], [8, 8], 6), {}),
        (changes, (385, 0, links[:], kinds[:], 11), {}),
        (changes, (386, 0, links[:], kinds[:]), {"fee": -11}),
        (changes, (387, 2, links[:], kinds[:], 11), {}),
        (same_zone, (386, 0, links[:], kinds[:]), {}),
        (same_zone, (599, 0, [0], [-5]), {}),
        (rebate, (387, 2, links[:], kinds[:], -2), {}),
        (rebate, (511, 0, [1, 0], [-1, 255], 5), {}),
        (changes, (601, 0, [256] + [0] * 256, [4] * 256 + [-6], 3), {}),
        (changes, (385, 0, list(range(1, 386)) + [0], [0] * 385 + [1], 7), {}),
        (changes, (385, 0, list(range(1, 386)), [0] * 385, 0), {}),
        (changes, (513, -1, [-1, 0], [8, -8], 2), {}),
        (changes, (517, 0, (1, 0), (0, 1), 1.25), {}),
        (changes, (513, 0, [1, 0], [True, 1], None), {}),
        (changes, (520, 0, [0, 2, 1], [7], 4), {}),
        (changes, (517, 0, [1.0, 0], [8, 9], 2), {}),
        (shifted, (611, 0, [1, 0], [2, 3], 5, -1), {}),
        (shifted, (2, 0, [1, 2, 0], [7, 8, 9], 6, 1), {}),
        (uphill, (517, 0, links[:], kinds[:], -6), {}),
        (between_stops, (386, 0, links[:], kinds[:], 11), {}),
        (between_stops, (1, 0, [], [], 3), {}),
    )
