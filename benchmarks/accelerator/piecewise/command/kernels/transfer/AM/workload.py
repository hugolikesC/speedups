"""Square millimetres of stock trimmed from a run of cabinet door blanks."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = 10 * rng.randint(30, 65)
    height = 10 * rng.randint(45, 95)
    rough_width = width + 2 * rng.randint(2, 4)
    rough_height = height + 2 * rng.randint(3, 6)

    # While setting the rip fence, reduce the spare width by 1 mm per door.
    setup = rng.randint(4, 7)
    spare = ("if", "<", 0, 1, -setup, ("-", setup, "x"), 0)
    blank_width = ("+", rough_width, spare)

    # The setup jig and final stack clamp both grip a tab on the top edge.
    start = n - rng.randint(5, 7)
    jig = rng.randint(12, 22)
    clamp = rng.randint(15, 28)
    front = ("if", "<", 0, 1, -setup, jig, 0)
    back = ("if", ">=", 0, 1, -start, clamp, 0)
    tabs = ("+", front, back)
    if start < setup:
        # On short runs one tab serves both tools. Credit the shorter tab
        # on the inclusive overlap where (x - start)(x - last) <= 0.
        last = setup - 1
        credit = ("if", "<=", 1, -start - last, start * last, min(jig, clamp), 0)
        tabs = ("-", tabs, credit)

    blank_height = ("+", rough_height, tabs)
    return n, ("-", ("*", blank_width, blank_height), ("*", width, height))


def direct(n, expr):
    _, (_, blank_width, blank_height), (_, width, height) = expr
    _, rough_width, spare = blank_width
    _, rough_height, tabs = blank_height
    _, front, back = tabs[1] if tabs[0] == "-" else tabs
    setup, start = -front[4], -back[4]
    jig, clamp = front[5], back[5]
    initial_spare = spare[5][1]
    total = 0
    for x in range(n):
        raw_width = rough_width + max(0, initial_spare - x)
        tab = max(jig if x < setup else 0, clamp if x >= start else 0)
        # Cut the top and bottom first, then trim the two remaining sides.
        total += raw_width * (rough_height + tab - height) + height * (raw_width - width)
    return total
