"""A true swap preserves the number of shared timetable entries.

Reversing both sides of an unpacking assignment still swaps the ranges.
Repeated targets can instead leave both names bound to one range. A
slice can remove a shared endpoint. A generator target named like the
other timetable hides it, so membership raises only if a tick is visited.
"""


def shorter(a, b, s, c, d, t):
    first = range(a, b, s)
    other = range(c, d, t)
    if len(first) > len(other):
        first, other = other, first
    return sum(tick in other for tick in first)


def reversed_targets(a, b, s, c, d, *, t=-3):
    first = range(a, b, s)
    other = range(c, d, t)
    if len(other) < len(first):
        [other, first] = [first, other]
    return sum(1 for tick in first if tick in other)


def longer(a, b, s, c, d, t):
    first = range(a, b, s)
    other = range(c, d, t)
    if len(first) < len(other):
        other, first = first, other
    return sum(tick in other for tick in first)


def copied_source(a, b, s, c, d, t):
    first = range(a, b, s)
    other = range(c, d, t)
    if len(first) > len(other):
        other, first = first, first
    return sum(tick in other for tick in first)


def repeated_target(a, b, s, c, d, t):
    first = range(a, b, s)
    other = range(c, d, t)
    if len(first) > len(other):
        first, first = first, other
    return sum(tick in other for tick in first)


def skip_opening(a, b, s, c, d, t):
    first = range(a, b, s)
    other = range(c, d, t)
    if len(first) > len(other):
        first, other = other, first[1:]
    return sum(1 for tick in first if tick in other)


def shadowed(a, b, s, c, d, t):
    first = range(a, b, s)
    other = range(c, d, t)
    if len(first) > len(other):
        other, first = first, other
    return sum(other in other for other in first)


def cases():
    wide = (0, 1800, 2, 1797, -1, -3)
    narrow = wide[3:] + wide[:3]
    tie = (0, 1200, 2, 1199, 0, -2)
    empty = (0, 1000, 1, 4, 4, -1)
    return [
        (shorter, wide, {}),
        (shorter, narrow, {}),
        (shorter, tie, {}),
        (shorter, (0, 0, 1, 7, 1, 0), {}),
        (reversed_targets, wide[:5], {}),
        (reversed_targets, narrow[:5], {"t": 2}),
        (reversed_targets, (2, 7, 3, 5, 2), {}),
        (longer, narrow, {}),
        (longer, empty, {}),
        (copied_source, wide, {}),
        (copied_source, narrow, {}),
        (repeated_target, wide, {}),
        (skip_opening, wide, {}),
        (skip_opening, narrow, {}),
        (shadowed, wide, {}),
        (shadowed, empty, {}),
    ]
