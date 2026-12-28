"""Run with python3 -B check.py from this directory."""

from itertools import product
from random import Random

import trial


def legal(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for item in value:
            legal(item, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) in (bytes, bool, type(None))


def oracle(payload):
    tag, data, queries = payload
    if tag == "log":
        def find(q):
            return next((i for i in range(len(data) - len(q) + 1)
                         if all(a == 63 or a == b for a, b in zip(q, data[i:i + len(q)]))), -1)
        return tuple(map(find, queries))
    if tag == "catalog":
        rows = tuple(zip(*data))
        return tuple(next((i for i, row in enumerate(rows)
                           if all(row[k] >= v for k, v in q)), -1) for q in queries)
    free = {(x, y) for y, row in enumerate(data) for x, v in enumerate(row) if v == 46}
    return tuple(sum(all((x + a, y + b) in free for a, b in shape)
                     for y in range(len(data)) for x in range(len(data[0])))
                 for shape in queries)


def check(payload):
    expected = oracle(payload)
    for fn in (trial.optimized, trial.strong, trial.direct):
        got = fn(payload)
        assert got == expected and type(got) is tuple
        assert all(type(v) is int for v in got)


def main():
    names = trial.label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    saved = []
    previous = {}
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert list(cases) == ["first", "second", "third", "adverse"]
        assert cases == trial.cases(seed)
        for name, payload in cases.items():
            assert payload != previous.get(name)
            legal(payload)
            before = repr(payload)
            assert len(before) < 1 << 20
            expected = trial.direct(payload)
            legal(expected)
            for fn in (trial.strong, trial.optimized):
                got = fn(payload)
                assert got == expected
                legal(got)
                saved.append((got, expected))
            assert repr(payload) == before
        previous = cases
        rng = Random(seed)
        for _ in range(60):
            n = int(15 * rng.random())
            fields = tuple(rng.randbytes(n) for _ in range(4))
            reqs = tuple(tuple((int(4 * rng.random()), int(256 * rng.random()))
                               for _ in range(k)) for k in range(8))
            check(("catalog", fields, reqs))

    masks = tuple(bytes(q) for n in range(5) for q in product(b"ab?", repeat=n))
    for n in range(6):
        for text in product(b"ab", repeat=n):
            check(("log", bytes(text), masks))
    check(("log", b"\xff\x00\xff", (b"?\x00?", b"\xff", b"\x00?", b"????")))
    check(("log", b"a" * 8 + b"bcde", (b"a?", b"?b", b"b?", b"?a", b"?z", b"?d")))
    check(("catalog", (bytes(range(16)),), tuple(((0, k),) for k in (0, 7, 8, 3, 16, 1, 15))))
    check(("catalog", (b"\xff\xff\x00", b"\x00\xff\x00"),
           ((), ((0, 255),), ((1, 255), (1, 0)), ((0, 0),))))
    shapes = (((0, 0),), ((0, 1), (1, 0)), ((0, 0), (1, 0), (0, 1)),
              ((0, 0), (2, 0)), ((0, 0), (6, 0)), ((0, 3), (1, 0)))
    for cells in product(b".#", repeat=6):
        check(("floor", (bytes(cells[:3]), bytes(cells[3:])), shapes))
    for payload in (("log", b"", ()), ("floor", (b".",), ()), ("catalog", (b"",), ())):
        check(payload)
    assert all(got == expected for got, expected in reversed(saved))
    print("PASS: both seeds, masked logs, catalog thresholds, board edges and saved replies")


if __name__ == "__main__":
    main()
