"""Check the specialized sum against the original and closed forms."""

import importlib.util
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


LIMIT = 1_000_000
NAMES = ("bookings", "rules", "contents")


def load_application(path):
    spec = importlib.util.spec_from_file_location("booking_application", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(data, expected):
    # All the values inside these three tables are immutable.
    original = tuple(data.items())
    answer = solve(data)
    assert type(answer) is int and answer == expected, (answer, expected)
    assert tuple(data.items()) == original
    assert all(data[name] is table for name, table in original)


def arbitrary(seed):
    rng = Random(seed)
    shared = (-LIMIT, -5, -1, 0, 1, 2, 7, LIMIT, rng.randint(-LIMIT, LIMIT))

    def field():
        return rng.randint(-LIMIT, LIMIT) if rng.randrange(4) == 0 else rng.choice(shared)

    tables = {}
    for name in NAMES:
        rows = []
        size = rng.randrange(0 if seed % 4 == 0 else 1, 9)
        for _ in range(size):
            if rows and rng.randrange(5) == 0:
                rows.append(rng.choice(rows))
            elif rng.randrange(5) == 0:
                rows.append((field(),) * 4)
            else:
                rows.append(tuple(field() for _ in range(4)))
        rng.shuffle(rows)
        tables[name] = tuple(rows)
    return tables


def boundaries():
    values = (-LIMIT, -4, -3, -2, 0, 1, 2, 3, 4, LIMIT)
    bookings = tuple((1, a, i - 4, 9) for i, a in enumerate(values))
    rules = ((3, 7, -1, 1), (-3, 2, 4, 3), (0, 7, 2, 9), (-3, 7, 6, 7))
    contents = ((2, 4, 9, -1), (7, 5, -3, 2), (7, 5, -3, 2), (11, 0, 0, 0))
    for count in (1, 2, 3, 10, 27, 28, 40):
        # A span of seven first qualifies for the dense path at 28 bookings.
        yield dict(zip(NAMES, ((bookings * 4)[:count], rules, contents)))
    for threshold in (-LIMIT, 0, LIMIT):
        same = ((threshold, 7, 3, 0), (threshold, 2, -4, 0))
        for choice in (same[:1], same, same * 2, ((threshold, 11, 4, 0),)):
            yield dict(zip(NAMES, (bookings, choice, contents)))
    yield dict(zip(NAMES, (bookings, rules, ((7, 1, 2, 5), (7, 3, -5, 2)))))
    for name in NAMES:
        data = dict(zip(NAMES, (bookings, rules, contents)))
        data[name] = ()
        yield data


def large():
    n = 8192
    m = LIMIT
    items = ((0, 0, -m, m),) * n
    # Every booking and rule ties. All physical item copies contribute.
    data = dict(zip(NAMES, (((1, -m, m, 0),) * n, ((-m, 0, m, 0),) * n, items)))
    verify(data, -(n ** 3) * m ** 4)

    # Equal populations at each level give a triangular number of level pairs.
    for levels in (16, n):
        data = {
            "bookings": tuple((i, i % levels - levels // 2, m, 0) for i in range(n)),
            "rules": tuple((i % levels - levels // 2, 0, m, i) for i in reversed(range(n))),
            "contents": items,
        }
        pairs = (n // levels) ** 2 * (levels * (levels + 1) // 2)
        verify(data, -pairs * n * m ** 4)

    # Two attendance values against n distinct levels. Only the upper half
    # of the bookings qualifies, and each of those admits every rule.
    data = {
        "bookings": ((0, -m, m, 0), (0, m, m, 0)) * (n // 2),
        "rules": tuple((i - n // 2, 0, m, i) for i in range(n)),
        "contents": items,
    }
    verify(data, -(n // 2) * n * n * m ** 4)


def check(application):
    for seed in (0, 1, 2, 29):
        for n in (1, 2, 5, 11, 16, 32, 144, 257):
            data = application.generate(seed, n)
            verify(data, application.direct(data))
    for seed in range(512):
        data = arbitrary(seed)
        verify(data, application.direct(data))
    for data in boundaries():
        verify(data, application.direct(data))
    large()
    print("Application, random, boundary and large cases passed")


if __name__ == "__main__":
    check(load_application(sys.argv[1]))
