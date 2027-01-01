"""A stop change can depend on distinct departure and arrival labels.

Lookup order can decide the first exception. Reversing a move, changing the
fee or exchanging the labels themselves can affect every subsequent charge.
"""


def credit(n, start, links, tags, fee):
    amount = 17
    stop = start
    for step in range(n):
        target = links[stop]
        if tags[stop] == tags[target]:
            amount += fee
        stop = target
    return amount


def toll(n, start, links, tags):
    amount = 1
    stop = start
    for step in range(n):
        target = links[stop]
        if tags[target] != tags[stop]:
            amount += 6
        stop = target
    return amount


def interchange(n, start, links, outgoing, incoming, fee):
    amount = 0
    stop = start
    for step in range(n):
        target = links[stop]
        if incoming[target] != outgoing[stop]:
            amount += fee
        stop = target
    return amount


def rising_fee(n, start, links, tags, fee):
    amount = 0
    stop = start
    for step in range(n):
        target = links[stop]
        if tags[target] != tags[stop]:
            amount += fee
            fee += 2
        stop = target
    return amount


def moved_early(n, start, links, tags):
    amount = 1
    stop = start
    for step in range(n):
        target = links[stop]
        stop = target
        if tags[target] != tags[stop]:
            amount += 6
    return amount


def reversed_move(n, start, links, tags):
    amount = 1
    stop = start
    for step in range(n):
        target = links[stop]
        if tags[target] != tags[stop]:
            amount += 6
        target = stop
    return amount


def exchange(n, start, links, tags):
    amount = 1
    stop = start
    for step in range(n):
        target = links[stop]
        if tags[target] != tags[stop]:
            amount += 6
            tags[stop], tags[target] = tags[target], tags[stop]
        stop = target
    return amount


def cases():
    links = [2, 4, 1, 3, 5, 2]
    tags = [5, 2, 5, 9, 2, 7]
    return (
        (credit, (803, 0, links[:], tags[:]), {"fee": -4}),
        (credit, (715, 3, links[:], tags[:], 3), {}),
        (toll, (803, 0, links[:], tags[:]), {}),
        (toll, (0, 5, [], []), {}),
        (credit, (500, 0, ["exit"], [], 1), {}),
        (toll, (500, 0, ["exit"], []), {}),
        (interchange, (701, 0, [1, 2, 0], [3, 7, 11], [11, 3, 7], 8), {}),
        (interchange, (701, 0, [1, 2, 0], [11, 3, 7], [3, 7, 11], 8), {}),
        (interchange, (2, 0, [1, 2, 0], [5, 5], [5, 5], 3), {}),
        (rising_fee, (803, 0, links[:], tags[:], -2), {}),
        (rising_fee, (3, 0, [1, 2, 0], [1, 2, 3], 0), {}),
        (moved_early, (803, 0, links[:], tags[:]), {}),
        (moved_early, (1, 1, [0, 0], [4]), {}),
        (reversed_move, (803, 0, links[:], tags[:]), {}),
        (reversed_move, (803, 2, links[:], tags[:]), {}),
        (exchange, (803, 0, links[:], tags[:]), {}),
        (exchange, (1, 0, [1, 0], [2, 8]), {}),
        (exchange, (2, 0, [1, 2, 0], (2, 8, 5)), {}),
    )
