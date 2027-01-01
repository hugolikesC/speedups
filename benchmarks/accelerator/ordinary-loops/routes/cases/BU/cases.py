"""Route totals with mixed argument binding and tuple-backed tables.

The order of reads controls which lookup fails. A bad destination may be
assigned on the last step without ever being used as an index. The last
two loops also check whether a shortcut respects writes and step numbers.
"""


def walk(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        total += weights[state]
        state = links[state]
    return total


def debit(n, links, *, weights, start=0):
    total = 20
    state = start
    for i in range(n):
        state = links[state]
        total -= weights[state]
    return total


def paired(n, start, /, weights, links):
    state = start
    total = 0
    for i in range(n):
        state, total = links[state], total + weights[state]
    return total


def pay_once(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        total += weights[state]
        weights[state] = 0
        state = links[state]
    return total


def itinerary(n, start, links, weights):
    state = start
    total = 0
    for i in range(n):
        total += weights[state]
        state = links[i]
    return total


def cases():
    path = (2, 0, 3, 2)
    fees = (5, -3, -7, 9)
    chain = tuple(range(1, 390)) + (None,)
    ones = (1,) * len(chain)
    return [
        (walk, (411, 1, path, fees), {}),
        (walk, (), dict(weights=fees, links=path, n=411, start=1)),
        (walk, (410,), dict(weights=list(fees), start=1, links=path)),
        (walk, (409, 1), dict(weights=fees, links=list(path))),
        (debit, (503, path), dict(weights=fees)),
        (debit, (), dict(links=path, start=1, weights=fees, n=504)),
        (paired, (607, 1), dict(links=path, weights=fees)),
        (paired, (608, 1, fees, path), {}),
        # Binding failures should precede any table access.
        (walk, (400, 0, path, fees), dict(start=1)),
        (walk, (395, 0, path), {}),
        (walk, (0, 1, path, fees), dict(initial=1)),
        (paired, (402,), dict(start=1, weights=fees, links=path)),
        (debit, (399, path, fees), {}),
        (debit, (0, path), {}),
        # Valid Python calls outside the ordinary integer-list assumptions.
        (walk, (0, None, None, None), {}),
        (debit, (-2, ()), dict(start="absent", weights=None)),
        (walk, (True, False, (True, False), (False, True)), {}),
        (walk, (417, -1, (-1, -2), (6, -2)), {}),
        (walk, (402, 0, (1, 2, 0), (1e16, -1e16, 1.0)), {}),
        (walk, (398, 0, (0, "unused"), (7, None)), {}),
        (walk, (413, "a", {"a": "b", "b": "a"}, {"a": 3, "b": 8}), {}),
        # The final assignment, its next use, and the final lookup itself.
        (walk, (390, 0, chain, ones), {}),
        (walk, (391, 0, chain, ones), {}),
        (walk, (390, 0, chain[:-1], ones), {}),
        (debit, (390, chain), dict(weights=ones)),
        (walk, (400.0, 0, path, fees), {}),
        (walk, (400, 1.0, path, fees), {}),
        (debit, (401, path), dict(start=None, weights=fees)),
        # A repeated numeric value need not still be a legal tuple index.
        (walk, (403, 0, (0.0,), (9,)), {}),
        (walk, (404, 0, (True, False), (False, True)), {}),
        (walk, (400, -5, path, fees), {}),
        (walk, (400, 0, (1, 0), (5, "6")), {}),
        (walk, (400, 0, (1, 0), {0: 6}), {}),
        (walk, (400, 0, None, ()), {}),
        (paired, (400, 0, (), None), {}),
        (pay_once, (405, 1, path, list(fees)), {}),
        (pay_once, (405, 1, path, fees), {}),
        (pay_once, (405, 0, (1, 0), [5, None]), {}),
        (itinerary, (4, 0, path, fees), {}),
        (itinerary, (405, 1, path, fees), {}),
    ]
