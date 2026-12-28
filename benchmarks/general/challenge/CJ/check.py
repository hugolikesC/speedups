"""Run with the path to the reviewed trial.py as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
from sys import argv

from competitor import competitor


def same(a, b):
    assert type(a) is type(b)
    if type(a) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            same(x, y)
    else:
        assert type(a) is int and a == b


def main(path):
    spec = spec_from_file_location("subject", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    checked = 0

    def verify(payload, all_methods=False):
        nonlocal checked
        expected = target.direct(payload)
        got = competitor(payload)
        same(got, expected)
        assert len(got) == len(payload[2])
        if all_methods:
            same(target.strong(payload), expected)
            same(target.optimized(payload), expected)
            saved.append((got, expected))
        checked += 1

    for seed in (1, 2):
        cases = target.cases(seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        for payload in cases.values():
            verify(payload, True)
        draw = Random(seed).random

        def pick(n):
            return int(draw() * n)

        def leg():
            return pick(4), pick(17) - 8, pick(17) - 8

        def mask():
            return sum(pick(256) << (8 * j) for j in range(21))

        for n in (1, 2, 3, 7, 8, 9, 15, 16, 17, 31, 63, 127, 128, 129, 255, 256):
            idx = [0, n - 1, n - 1, 0] + [pick(n) for _ in range(33)]
            text = "".join("()."[pick(3)] for _ in range(n))
            verify(("text", text, tuple((i, "()."[pick(3)]) for i in idx)), True)
            verify(("route", tuple(leg() for _ in range(n)),
                    tuple((i, leg()) for i in idx)), True)
            verify(("roster", tuple(mask() for _ in range(n)),
                    tuple((i, mask()) for i in idx)), True)

    for tag, initial in (("text", "."), ("route", ((1, 0, 0),)), ("roster", (0,))):
        verify((tag, initial, ()), True)

    for n in range(1, 7):
        for word in product("().", repeat=n):
            edits = tuple((i, c) for i in range(n) for c in ("(", ")", ".", word[i]))
            verify(("text", "".join(word), edits))
    for n in (127, 128, 256):
        edits = tuple((i, c) for c in ")(" for i in range(n - 1, -1, -1))
        verify(("text", "(" * n, edits))
        full = (1 << 168) - 1
        masks = tuple((i, m) for m in (full, 0) for i in range(n))
        verify(("roster", (0,) * n, masks))
    big = 1 << 110
    for a, b, c in product(range(4), repeat=3):
        route = ((a, big, -7), (b, -big, 2), (c, 9, big))
        changes = tuple((i, (t, -big + t, big + i)) for t in range(4)
                        for i in (1, 2, 0, 2, 2))
        verify(("route", route, changes))
    for got, expected in saved:
        same(got, expected)
    print(f"Passed {checked} jobs, including all four cases under both seeds.")


if __name__ == "__main__":
    main(argv[1])
