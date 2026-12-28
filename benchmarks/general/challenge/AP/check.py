"""Pass the reviewed trial.py as the sole command-line argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from competitor import competitor


def reference(payload):
    kind, rules, rows = payload
    if kind == "notes":
        return tuple(all(word not in row for word in rules) for row in rows)
    if kind == "clip":
        return tuple(all(a * x + b * y <= c for a, b, c in rules) for x, y in rows)
    if kind == "calendar":
        return tuple(all((a & b) == 0 for a, b in zip(rules, row)) for row in rows)
    raise ValueError(kind)


def verify(payload, methods):
    expected = reference(payload)
    for method in methods:
        result = method(payload)
        assert type(result) is tuple and all(type(v) is bool for v in result)
        assert result == expected, (method.__name__, payload[0])
    return expected


def extras():
    yield "notes", (), ("", "abc")
    yield "calendar", (), ((), ())
    yield "clip", (), ((0, 0), (-1, 2))
    yield "notes", ("", "abc"), ("", "abc", "z.", "xyz")
    yield "notes", ("abc", "a b", "a bx", " s", "r r", "bc"), (
        "", "abc last", "ABC", "xxa bx", "abc.", " bc!!", "r r r", "x s", "a q"
    ) * 6
    yield "clip", ((0, 0, 0), (0, 0, 1)), ((1, 2), (-10, 300))
    yield "clip", ((0, 0, -1),), ((0, 0),) * 20
    yield "clip", ((3, 4, 25), (-3, -4, 25)), ((3, 4), (4, 4), (-3, -4), (0, 0))
    yield "clip", ((-2**120, 0, -1), (0, 1, 3)), ((1, 3), (1, 4), (0, 2)) * 25
    planes = ((1, 0, 2), (0, 1, 2), (-1, 0, 2), (0, -1, 2))
    path = ((3, 1), (-1, 3), (-3, -1), (1, -3))
    yield "clip", planes, path * 8 + ((2, 2), (1, 0), (3, 3)) * 9 + path[::-1] * 8
    high = 1 << 248
    wave = ((high, 0, 0), (0, 4, 0), (0, 0, 1))
    yield "calendar", (high, 4, 3), wave * 8 + ((0, 0, 0), (high, 4, 2)) * 8 + wave[::-1] * 6
    for seed in (1, 2):
        draw = Random(seed).random

        def rand(n):
            return int(draw() * n)

        for n in (1, 3, 8, 19):
            masks = tuple(1 << rand(6) for _ in range(n))
            requests = tuple(tuple(rand(8) for _ in masks) for _ in range(64))
            yield "calendar", masks, requests
            planes = tuple((rand(11) - 5, rand(11) - 5, rand(40) - 2) for _ in range(n))
            points = tuple((rand(21) - 10, rand(21) - 10) for _ in range(64))
            yield "clip", planes, points

            def string(length):
                return "".join("ab ."[rand(4)] for _ in range(length))

            phrases = tuple(string(2 + rand(4)) for _ in range(n))
            yield "notes", phrases, tuple(string(rand(35)) for _ in range(64))


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    methods = (target.direct, target.strong, target.optimized, competitor)
    saved = []
    for seed in (1, 2):
        for name, payload in target.cases(seed).items():
            expected = verify(payload, methods)
            saved.append((competitor(payload), expected))
            print(seed, name, "rows", len(expected), "passed rows", sum(expected))
    count = 0
    for payload in extras():
        verify(payload, methods)
        count += 1
    assert all(got == expected for got, expected in saved)
    print("OK", count, "additional jobs")


if __name__ == "__main__":
    main(sys.argv[1])
