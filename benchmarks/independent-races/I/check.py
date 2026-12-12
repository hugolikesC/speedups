"""Independent posting-list checks and optional isolated CPU measurements."""

import argparse
from random import Random
from statistics import median
from time import process_time_ns
from types import GeneratorType

from fixtures import _source, cases, direct, marks, seek

if not __debug__:
    raise SystemExit("Run with Python assertions enabled.")


def finish(gen):
    assert type(gen) is GeneratorType
    yields = 0
    while True:
        try:
            step = next(gen)
        except StopIteration as end:
            assert type(end.value) is int
            return end.value, yields
        assert step is None
        yields += 1


def test_pair(a, b):
    expected = len(set(a) & set(b))
    args = ({"a": a, "b": b}, "a", "b")
    assert direct(*args) == expected
    for method in (marks, seek):
        assert finish(method(*args))[0] == expected


def boundaries(quick):
    bits = 4 if quick else 7
    sets = [tuple(j for j in range(bits) if mask & (1 << j)) for mask in range(1 << bits)]
    for a in sets:
        for b in sets:
            test_pair(a, b)

    # Singleton tails, exact probe counts and both sides of a search window.
    ids = tuple(range(9000))
    for size in (1, 23, 24, 25, 511, 512, 513, 1025, 4097, 4098, 4099, 8198):
        test_pair(ids[:size], ids[:size])
        test_pair(ids, (size,))
        test_pair((size,), ids)
    # Equal lengths preserve both argument orders at the exclusive stop.
    for offset in (4097, 4098, 4099, 8196):
        shifted = tuple(range(offset, offset + len(ids)))
        test_pair(ids, shifted)
        test_pair(shifted, ids)
    test_pair(ids[::2], ids[1::2])
    test_pair((0, 98_303), (1, 98_303))
    test_pair(ids[:513], ids[512:1025])
    for invalid in ((-1,), (98_304,)):
        for method in (direct, marks, seek):
            try:
                result = method({"a": invalid}, "a", "a")
                if method is not direct:
                    finish(result)
            except ValueError:
                continue
            raise AssertionError("accepted an out-of-range ID")


def verify(seed, measure):
    source, queries = _source(seed)
    for ids in source.values():
        assert len(ids) == 96 * 121
        assert all(x < y for x, y in zip(ids, ids[1:]))
    entries = list(cases(seed))
    assert len(entries) == len(queries) == 3
    for (name, baseline, factories), (slug, left, right) in zip(entries, queries):
        assert name == slug and name.startswith("i-")
        assert type(factories) is dict and tuple(factories) == ("marks", "seek")
        expected = len(set(source[left]) & set(source[right]))
        result = baseline()
        assert type(result) is int and result == expected
        blocks = []
        for make in factories.values():
            first, second = make(), make()
            assert first is not second and next(first) is None
            assert next(second) is None
            first.close()
            answer, rest = finish(second)
            assert answer == expected and finish(make()) == (answer, rest + 1)
            blocks.append(rest + 1)
        assert baseline() == expected
        if measure:
            timings = [[], [], []]
            methods = [baseline, *factories.values()]
            rng = Random(27)
            for _ in range(5):
                for j in rng.sample(range(3), 3):
                    fn = methods[j]
                    start = process_time_ns()
                    answer = finish(fn())[0] if j else fn()
                    timings[j].append((process_time_ns() - start) / 1000)
                    assert answer == expected
            print(name, expected, *blocks, *(f"{median(t):.1f}" for t in timings), sep="\t")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="use the smaller exhaustive domain")
    parser.add_argument("--time", action="store_true", help="report isolated median CPU microseconds")
    parser.add_argument("--seed", type=int, default=71)
    options = parser.parse_args()
    boundaries(options.quick)
    if options.time:
        print("case\tcount\tmarks_yields\tseek_yields\tdirect_us\tmarks_us\tseek_us")
    verify(options.seed, options.time)
    print("All checks passed.")
