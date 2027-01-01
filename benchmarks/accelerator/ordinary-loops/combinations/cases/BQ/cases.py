"""Moving earlier changes fees. Reversing the reads can change the first error."""


def crossings(n, start, links, kinds, fee):
    total = 0
    state = start
    for i in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total += fee
        state = destination
    return total


def stays(n, start, links, kinds, fee):
    total = 0
    state = start
    for i in range(n):
        destination = links[state]
        if kinds[destination] == kinds[state]:
            total += fee
        state = destination
    return total


def upgrades(n, start, links, kinds, fee):
    total = 0
    state = start
    for i in range(n):
        destination = links[state]
        if kinds[destination] > kinds[state]:
            total += fee
        state = destination
    return total


def refund(n, start, links, kinds, fee):
    total = 0
    state = start
    for i in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total -= fee
        state = destination
    return total


def move_first(n, start, links, kinds, fee):
    total = 0
    state = start
    for i in range(n):
        destination = links[state]
        state = destination
        if kinds[destination] != kinds[state]:
            total += fee
    return total


def conditional_move(n, start, links, kinds, fee):
    total = 0
    state = start
    for i in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total += fee
            state = destination
    return total


def express(n, start, links, kinds, fee):
    total = 0
    state = start
    for i in range(n):
        destination = links[links[state]]
        if kinds[destination] != kinds[state]:
            total += fee
        state = destination
    return total


def source_first(n, start, links, kinds, fee):
    total = 0
    state = start
    for i in range(n):
        destination = links[state]
        if kinds[state] != kinds[destination]:
            total += fee
        state = destination
    return total


def cases():
    variants = (crossings, stays, upgrades, refund, move_first,
                conditional_move, express, source_first)
    return [(fn, (517, 0, [1, 2, 3, 4, 2], [8, 4, 4, 1, 1], 7), {})
            for fn in variants] + [
        (crossings, (0, 3, [], [], None), {}),
        (crossings, (501, 0, [0], [9], None), {}),
        (crossings, (510, 0, [1, 0], [4, 5], None), {}),
        (stays, (539, 0, [1, 1], [4, 5]), {"fee": -3}),
        (crossings, (407, -1, [1, 0], [4, 5], 0.5), {}),
        (crossings, (407, 1, [0, 0], [6], 2), {}),
        (move_first, (407, 1, [0, 0], [6], 2), {}),
        (crossings, (411, 1, [0, None], [6], 2), {}),
        (source_first, (411, 1, [0, None], [6], 2), {}),
        (express, (1, 0, [1], [5, 8], 9), {}),
        (crossings, (1, 0, [1], [5, 8], 9), {}),
    ]
