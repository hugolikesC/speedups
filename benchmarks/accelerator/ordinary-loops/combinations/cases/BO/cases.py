"""Route fees with argument binding, exact large products and delayed errors.

Python binds the call before visiting any stops. An unused fee need not
support addition. A loop counter can replace a fee argument, and changing
a destination's category can alter the next crossing.
"""


def crossing(n, start, links, kinds, fee=7):
    total = 0
    state = start
    for step in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total += fee
        state = destination
    return total


def local(n, start, /, links, kinds, *, fee=-11):
    total = 13
    state = start
    for step in range(n):
        destination = links[state]
        if kinds[destination] == kinds[state]:
            total += fee
        state = destination
    return total


def numbered(n, start, links, kinds, fee):
    total = 0
    state = start
    for fee in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total += fee
        state = destination
    return total


def relabel(n, start, links, kinds, fee):
    total = 0
    state = start
    for step in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total += fee
            kinds[destination] = kinds[state]
        state = destination
    return total


def cases():
    route = [1, 2, 3, 1]
    sites = [8, 8, 13, 13]
    return [
        (crossing, (601, 0, route, sites), {}),
        (crossing, (), dict(kinds=sites, fee=10**15, links=route, n=513, start=1)),
        (crossing, (997, 0, [1, 0], [2, 3], 2**80 + 1), {}),
        (local, (704, 0, route, sites), {}),
        (local, (700, 0), dict(links=route, kinds=sites, fee=-(10**24 + 1))),
        # Duplicate, positional-only, keyword-only and missing arguments.
        (crossing, (533, 0, route, sites), {"start": 1}),
        (local, (523,), dict(start=0, links=route, kinds=sites)),
        (local, (500, 0, route, sites, 9), {}),
        (crossing, (0, 0, []), {}),
        (crossing, (0, None, None, None, None), {}),
        (crossing, (512.0, 0, route, sites), {}),
        (crossing, (502, 0, [1, 0], [1, 2], 0.1), {}),
        (crossing, (501, 0, [1, 0], [1, True], None), {}),
        (crossing, (500, 0, route, sites, None), {}),
        (crossing, (512, 0, [1, 0.0], [4, 5], 1), {}),
        # A zero fee does not suppress destination lookups.
        (crossing, (700, 0, [1, 2], [6, 6], 0), {}),
        (crossing, (1, 0, [1, 0], {}, 0), {}),
        (crossing, (741, True, [1, 0], ["a", "b"], True), {}),
        (numbered, (700, 0, route, sites, 10**9), {}),
        (numbered, (1, 1, route, sites, None), {}),
        (relabel, (623, 0, [1, 2, 0], [1, 4, 7], 3), {}),
        (relabel, (2, 0, [1, 2, 0], (1, 4, 7), 3), {}),
    ]
