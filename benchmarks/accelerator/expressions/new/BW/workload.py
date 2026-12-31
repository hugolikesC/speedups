"""Compare open visitor space across alternative trade fair bookings."""

from random import Random


def _visitor_space():
    unpack, pack = ("col", 0, 2), ("col", 0, 3)
    modules, assembly, covered = (("col", 1, k) for k in (1, 2, 3))
    width, depth = ("col", 2, 1), ("col", 2, 2)
    start, end, pause = (("col", 3, k) for k in (1, 2, 3))
    open_area = ("-", ("*", width, depth), covered)
    rental = ("-", ("-", end, start), pause)
    preparation = ("+", ("+", unpack, pack), ("*", modules, assembly))
    return ("*", open_area, ("-", rental, preparation))


def generate(seed, n):
    """Create n candidate displays across exhibitors in a multi-hall fair."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 display configurations")
    draw = Random(seed).randrange
    exhibitors = []
    displays = []
    for exhibitor in range((n + 2) // 3):
        sector = draw(8)
        complexity = draw(1, 5)
        unpack = 5 * (complexity + draw(1, 5))
        pack = 5 * (complexity + draw(2))
        exhibitors.append((sector, exhibitor, unpack, pack))

        # Offer compact, regular and extended versions of the same display.
        for version in range(min(3, n - len(displays))):
            modules = draw(1, 3) + 2 * version
            minutes = complexity + draw(1, 4)
            occupied = modules * draw(1, 4) + complexity
            displays.append((exhibitor, modules, minutes, occupied))

    booths = []
    sessions = []
    spaces = (2 * n + 2) // 3
    for hall in range((spaces + 23) // 24):
        depth = draw(3, 7)
        share = draw(5, 9)
        for _ in range(min(24, spaces - len(booths))):
            width = draw(2, 10)
            cap = width * depth * share // 10
            booths.append((hall, width, depth, cap))

        # A session on each trading day. Equal clock times still count separately.
        for _ in range(1 + draw(min(n, 4))):
            start = draw(16, 21) * 30
            end = start + draw(8, 17) * 30
            pause = draw(3) * 15
            sessions.append((hall, start, end, pause))

    tables = tuple(exhibitors), tuple(displays), tuple(booths), tuple(sessions)
    edges = ((0, 1, "==", 0), (1, 3, "<=", 3), (2, 0, "==", 0))
    return tables, edges, 0, _visitor_space()
