"""Route charges depend on the comparisons and lookups actually made.

Adding a float zero changes the result type only on a charged step.
Equal labels can be distinct objects, while a change to a shared label
is visible through every reference to it. An unused bad link or amount
must not cause an exception.
"""


def moved(n, start, links, labels, amount):
    bill = 3
    state = start
    for step in range(n):
        destination = links[state]
        if labels[destination] != labels[state]:
            bill += amount
        state = destination
    return bill


def stayed(n, start, links, labels, amount):
    bill = 0
    state = start
    for step in range(n):
        destination = links[state]
        if labels[destination] == labels[state]:
            bill += amount
        state = destination
    return bill


def changed_object(n, start, links, labels):
    count = 0
    state = start
    for step in range(n):
        destination = links[state]
        if labels[destination] is not labels[state]:
            count += 1
        state = destination
    return count


def stamp(n, start, links, labels):
    count = 0
    state = start
    for step in range(n):
        destination = links[state]
        if labels[destination] == labels[state]:
            count += 1
            labels[destination][0] += 1
        state = destination
    return count


def cases():
    route = [1, 2, 3, 1, 0]
    sites = [1, 1, 4, 4, 2]
    both = [2, 0, 3, 1]
    ring = (1, 2, 3, 0)
    badge = [5]
    badges = (badge, badge, [5], (5,))
    numeric = [False, 0, 0.0]
    branch = (1, 0, "missing")
    chain = list(range(1, 401)) + [None]
    zones = [0] * 400 + [1]
    stamp_card = [6]
    return [
        (moved, (675, 4, route, sites, 5), {}),
        (stayed, (675, 4, route, sites, -4), {}),
        (moved, (523, 0, both, both, -3), {}),
        (stayed, (600, 1, tuple(route), tuple(sites), True), {}),
        (moved, (455, 2, ring, ["a", "b", "b", "c"], 0.3), {}),
        (moved, (476, 0, [1, 0], ["sea", "sea"], 0.0), {}),
        (moved, (476, 0, [1, 0], ["sea", "sky"], 0.0), {}),
        (moved, (516, 0, ring, badges, 11), {}),
        (changed_object, (516, 0, ring, badges), {}),
        (stayed, (11, 0, (1, 0), [{"a": 1}, {"a": True}], 2.5), {}),
        (moved, (740, 0, [1, 2, 0], numeric, (1,)), {}),
        (stayed, (2, 0, [1, 2, 0], numeric, (1,)), {}),
        (moved, (9, 0, [1, 0], ["5", 5], "2"), {}),
        (moved, (540, 0, branch, [2, 3, None], 4), {}),
        (moved, (540, 2, branch, [2, 3, None], 4), {}),
        # First change on step 400, first invalid destination on step 401.
        (moved, (399, 0, chain, zones, {}), {}),
        (moved, (400, 0, chain, zones, {}), {}),
        (moved, (400, 0, chain, zones, 8), {}),
        (moved, (401, 0, chain, zones, 8), {}),
        (stamp, (429, 0, (1, 0), [stamp_card, stamp_card]), {}),
        (stamp, (430, 0, (1, 0), [[6], [6]]), {}),
        (stamp, (1, 0, [1, 0], [(6,), (6,)]), {}),
    ]
