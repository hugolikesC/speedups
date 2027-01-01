"""A route can use sequence offsets, mapping keys or a membership test.

A float equal to an integer can change the sum's type and cannot index a
tuple. Unvisited entries need no lookup. A string tests for substrings,
whereas a tuple tests for whole elements, even when it holds a range.
"""


def depart(n, start, links, fares):
    state = start
    total = 7
    for i in range(n):
        total += fares[state]
        state = links[state]
    return total


def arrive(n, start, links, fares):
    state = start
    total = 7
    for i in range(n):
        state = links[state]
        total -= fares[state]
    return total


def shared(n, start, table):
    state = start
    total = 0
    for i in range(n):
        state, total = table[state], total + table[state]
    return total


def visits(n, start, links, watched):
    state = start
    count = 0
    for i in range(n):
        count += state in watched
        state = links[state]
    return count


def boxed_range(n):
    slots = range(0, n, 1)
    booked = range(0, n, 2)
    return sum(slot in (booked,) for slot in slots)


def cases():
    return [
        (depart, (601, 0, (1, 2, 0), [7, -11, 19]), {}),
        (arrive, (1001, 1), {"links": [2, 0, 1], "fares": (1, -3, 5)}),
        (shared, (799, 1, (2, 0, 1)), {}),
        (depart, (507, 0, (1, 0), (1, 1.0)), {}),
        (arrive, (601, 0, (1.0, 0), (17, 18)), {}),
        (depart, (512, 0, (1, 0, "unused"), (4, -3, (9,))), {}),
        (arrive, (665, -1, (1, -1, 0), (11, 13, 17)), {}),
        (depart, (518, 0, "10", (14, 8)), {}),
        (arrive, (1, 0, "10", {"1": 17, "0": 13}), {}),
        (depart, (514, 0, (1, 0), "32"), {}),
        (arrive, (563, "A", {"A": "B", "B": "A"}, {"A": 3, "B": 7}), {}),
        (depart, (2, 0, (1, 2), (8, 9)), {}),
        (visits, (501, "AB", {"AB": "A", "A": "AB"}, "AB"), {}),
        (visits, (501, "AB", {"AB": "A", "A": "AB"}, ("A", "B")), {}),
        (visits, (5, 0, (1, 0), "01"), {}),
        (boxed_range, (751,), {}),
    ]
