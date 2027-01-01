"""Check signed route charges, which endpoint is billed and when a lookup fails."""


def depart(n, start, links, weights):
    state = start
    total = 13
    for i in range(n):
        total += weights[state]
        state = links[state]
    return total


def refund(n, start, links, weights):
    state = start
    total = 13
    for i in range(n):
        total -= weights[state]
        state = links[state]
    return total


def arrive(n, start, links, weights):
    state = start
    total = 13
    for i in range(n):
        state = links[state]
        total += weights[state]
    return total


def arrive_refund(n, start, links, weights):
    state = start
    total = 13
    for i in range(n):
        state = links[state]
        total -= weights[state]
    return total


def move_and_charge(n, start, links, weights):
    state = start
    total = 13
    for i in range(n):
        state, total = links[state], total + weights[state]
    return total


def refund_and_move(n, start, links, weights):
    state = start
    total = 13
    for i in range(n):
        total, state = total - weights[state], links[state]
    return total


def charge_next(n, start, links, weights):
    state = start
    total = 13
    for i in range(n):
        state, total = links[state], total + weights[links[state]]
    return total


def reverse_difference(n, start, links, weights):
    state = start
    total = 13
    for i in range(n):
        total, state = weights[state] - total, links[state]
    return total


def cases():
    calls = []
    for fn in (depart, refund, arrive, arrive_refund, move_and_charge,
               refund_and_move, charge_next, reverse_difference):
        calls.append((fn, (1, 0, [1, 0], [-7, 23]), {}))
        calls.append((fn, (391, 0, [1, 2, 3, 4, 2], [31, -19, 3, -12, 7]), {}))
        calls.append((fn, (386, 1, (2, 0, 3, 1), (100, -3, -100, 3)), {}))

    # A final jump may leave the tables without requiring another lookup.
    for fn in (depart, arrive, move_and_charge, refund_and_move, charge_next):
        calls.append((fn, (2, 0, [1, 5], [9, -2]), {}))
        calls.append((fn, (3, 0, [1, 5], [9, -2]), {}))
    for fn in (depart, arrive):
        calls.append((fn, (385, 0, list(range(1, 386)), [1, -3] * 192 + [8]), {}))

    # When both lookups or operations fail, the first exception depends on order.
    for fn in (depart, arrive, move_and_charge, refund_and_move):
        calls.append((fn, (400, 0, [], [None]), {}))

    calls.extend([
        (arrive_refund, (0, 9, [], []), {}),
        (move_and_charge, (-3, None, None, None), {}),
        (refund_and_move, (3.0, 0, [0], [1]), {}),
        (charge_next, (2, 0, [1, None], [8, 9]), {}),
        (depart, (399, -1, [-1, 0], [8, -5]), {}),
        (arrive, (400, True, [True, False], [7, -9]), {}),
        (refund, (391, 0, [0, 99], [0, None]), {}),
        (depart, (400, 0, [1, 2, 3, 0], [1e16, 1.0, -1e16, -1.0]), {}),
        (arrive_refund, (513, 0), {"links": [1, 0], "weights": [2**80, -2**80]}),
        (move_and_charge, (385, 0), {"weights": [-11], "links": [0]}),
    ])
    return calls
