"""Compare the specialist with the original comprehension on bounded inputs."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("supplied_workload", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(data, expected):
    snapshot = data.copy()
    answer = solve(data)
    assert data == snapshot and all(data[k] is v for k, v in snapshot.items())
    assert type(answer) is int and answer == expected, (data, answer, expected)


def compare(workload, data, known=None):
    assert max(map(len, data.values())) <= 64
    expected = workload.direct(data)
    if known is not None:
        assert expected == known
    verify(data, expected)


def independent(seed):
    rng = Random(seed)
    limits = (-1_000_000, -999_999, -2, -1, 0, 1, 2, 999_999, 1_000_000)

    def value():
        if rng.randrange(3):
            return rng.choice(limits)
        return rng.randint(-1_000_000, 1_000_000)

    courses = (value(), value(), value())
    patterns = (value(), value(), value())
    links = {
        "bookings": ((1, courses),),
        "blocks": ((0, courses), (1, patterns)),
        "slots": ((0, patterns),),
    }
    data = {}
    for index, (name, keys) in enumerate(links.items()):
        count = rng.randint(1, 8)
        if seed % 17 == index:
            count = 0
        elif name == "blocks" and seed % 5 == 0:
            count = 1
        rows = []
        for i in range(count):
            if rows and rng.randrange(5) == 0:
                rows.append(rng.choice(rows))
                continue
            row = [value() for _ in range(4)]
            for position, pool in keys:
                if i == 0 or seed % 4 == 0:
                    row[position] = pool[0]
                elif rng.randrange(4):
                    row[position] = rng.choice(pool)
            if rng.randrange(5) == 0:
                row[3] = row[2]
            rows.append(tuple(row))
        rng.shuffle(rows)
        data[name] = tuple(rows)
    return data


def fixtures(workload):
    # Negative keys, repeated blocks, signed differences and missing keys.
    bookings = ((0, -1, 5, 1), (3, -2, -2, 1), (0, -1, 5, 1))
    slots = ((-1, 0, 10, 2), (-1, 6, 3, 0), (-2, 4, 7, 7))
    blocks = ((-1, -1, 7, 5), (-2, -1, 0, 3), (-1, -1, 7, 5),
              (-1, -2, 4, 3), (1, -1, 9, 0), (-2, 2, 8, 0))
    compare(workload, dict(bookings=bookings, blocks=blocks, slots=slots), 173)
    for block, total in zip(blocks, (80, 45, 80, -32, 0, 0)):
        compare(workload, dict(bookings=bookings, blocks=(block,), slots=slots), total)

    cancelling = ((2, -1, 11, 1), (7, -1, 1, 11))
    compare(workload, dict(bookings=cancelling, blocks=blocks[:1], slots=slots), 0)
    compare(workload, dict(bookings=cancelling, blocks=blocks, slots=slots), 0)
    opposite = ((-1, 1, 5, 2), (-1, 5, 1, -2))
    compare(workload, dict(bookings=bookings, blocks=blocks, slots=opposite), 0)


def dense():
    # All 8192 cubed choices contribute the same negative value.
    n = 8192
    m = 1_000_000
    data = {
        "bookings": ((0, -1, m, -m),) * n,
        "blocks": ((-1, -2, -m, m),) * n,
        "slots": ((-2, -m, m, -m),) * n,
    }
    verify(data, -12 * (n * m) ** 3)
    data["blocks"] = data["blocks"][:1]
    verify(data, -12 * n**2 * m**3)


def main():
    workload = load_workload(sys.argv[1])
    for seed in (0, 1, 2, 13, 55, 131):
        for n in (1, 2, 3, 8, 9, 16, 27, 64):
            compare(workload, workload.generate(seed, n))
    for seed in range(512):
        data = independent(seed)
        compare(workload, data)
        compare(workload, {k: rows[::-1] for k, rows in data.items()})
    fixtures(workload)
    dense()
    print("48 generated queries, 512 independent cases and reversals, fixtures and dense totals passed.")


if __name__ == "__main__":
    main()
