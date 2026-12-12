"""Check exact route lengths by a scalar queue search. No scheduler required."""

from argparse import ArgumentParser
from collections import deque
from random import Random

if __package__:
    from . import fixtures
else:
    import fixtures


def reference(raw, width, source, goal):
    """A separate FIFO on coordinate pairs, with explicit bounds checks."""
    height = len(raw) * 8 // width

    def open_cell(y, x):
        return raw[y * (width // 8) + x // 8] & (1 << (x % 8))

    start, end = divmod(source, width), divmod(goal, width)
    if not open_cell(*start) or not open_cell(*end):
        return -1
    queue = deque([(start, 0)])
    seen = {start}
    while queue:
        position, distance = queue.popleft()
        if position == end:
            return distance
        y, x = position
        for r, c in ((y-1, x), (y+1, x), (y, x-1), (y, x+1)):
            if (0 <= r < height and 0 <= c < width
                    and (r, c) not in seen and open_cell(r, c)):
                seen.add((r, c))
                queue.append(((r, c), distance + 1))
    return -1


def finish(generator):
    while True:
        try:
            item = next(generator)
        except StopIteration as stop:
            return stop.value
        assert item is None


def exact(actual, expected):
    assert type(actual) is int and actual == expected, (actual, expected)


def check_cases(seed):
    examples = list(fixtures.cases(seed))
    assert len(examples) == 3
    rng = Random(seed)
    for (label, direct, factories), layout in zip(examples, ("chicane", "spur", "bank")):
        assert label == "o-" + layout and tuple(factories) == ("wave", "rows")
        request = fixtures._field(rng, layout)
        expected = reference(*request)
        exact(direct(), expected)
        for make in factories.values():
            a, b = make(), make()
            assert a is not b and next(a) is None
            a.close()
            exact(finish(b), expected)
            exact(finish(make()), expected)
        exact(direct(), expected)
        print(label, expected)


def check_request(request):
    expected = reference(*request)
    exact(fixtures._direct(*request), expected)
    exact(finish(fixtures._wave(*request)), expected)
    exact(finish(fixtures._rows(*request)), expected)


def exhaustive():
    # Every 3 by 3 occupancy pattern, including disconnected free regions,
    # reversed queries, equal endpoints and paths of either parity.
    count = 0
    for mask in range(512):
        raw = bytes([0, *((mask >> shift & 7) << 1 for shift in (0, 3, 6)), 0])
        cells = [8*(i//3 + 1) + (i%3 + 1) for i in range(9) if mask >> i & 1]
        for source in cells:
            for goal in cells:
                check_request((raw, 8, source, goal))
                count += 1
    assert count == 11520
    print(count, "small routes verified")


def strip_boundary():
    # The apparent gap in a wall is closed on its west side. The useful
    # route turns 8, 9 or 10 rows below the start, testing the crop limit.
    width, height = 24, 48
    for turn in (8, 9, 10):
        rows = [(1 << (width - 1)) - 2] * height
        rows[0] = rows[-1] = 0
        for y in range(1, 15 + turn):
            rows[y] &= ~(1 << (11 if y == 15 else 12))
        raw = b"".join(r.to_bytes(3, "little") for r in rows)
        for x in (19, 20):
            a, b = 15*width + 4, 15*width + x
            for source, goal in ((a, b), (b, a)):
                windows = fixtures._windows(rows, width, source, goal)
                assert len(windows) == 2 and windows[0][2] == x - 4 + 18
                request = raw, width, source, goal
                exact(reference(*request), x - 4 + 2*turn)
                check_request(request)
    # A route exists inside the strip, but a shorter route leaves it.
    # The three nearby openings alternate. Two remote openings line up.
    width = 48
    rows = [0] + [(1 << 47) - 2] * 46 + [0]
    for x, near in ((14, 29), (24, 19), (34, 29)):
        for y in range(1, 47):
            if y not in (15, 33, near):
                rows[y] &= ~(1 << x)
    raw = b"".join(row.to_bytes(6, "little") for row in rows)
    a, b = 24*width + 4, 24*width + 43
    first, stop, limit = fixtures._windows(rows, width, a, b)[0]
    strip = bytes(6*first) + raw[6*first:6*stop] + bytes(6*(48-stop))
    exact(reference(strip, width, a, b), 69)
    exact(reference(raw, width, a, b), 57)
    assert limit == 57
    check_request((raw, width, a, b))
    print("13 strip boundary and fallback routes verified")


def random_boards():
    rng = Random(408)
    for i in range(64):
        width = rng.choice((16, 24, 40, 72))
        height = rng.choice((12, 63, 64, 65, 95))
        inside = (1 << (width - 1)) - 2
        rows = [0] + [inside & ~(rng.getrandbits(width) & rng.getrandbits(width))
                      for _ in range(height-2)] + [0]
        endpoints = []
        for _ in range(2):
            x, y = rng.randrange(1, width-1), rng.randrange(1, height-1)
            rows[y] |= 1 << x
            endpoints.append(y * width + x)
        raw = b"".join(r.to_bytes(width // 8, "little") for r in rows)
        check_request((raw, width, *endpoints))
    print("64 random routes verified")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--quick", action="store_true", help="Only run the three examples")
    options = parser.parse_args()
    check_cases(options.seed)
    if not options.quick:
        exhaustive()
        strip_boundary()
        random_boards()
