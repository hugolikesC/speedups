"""Independent small checks and exact wire examples for the first-run study."""
import itertools
import os
import sys
import random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import direct
import wire


def same(x, y):
    return (type(x) is type(y) and x == y and
            (type(x) is not tuple or all(same(a, b) for a, b in zip(x, y))))


def examples():
    yield ("rect", ((-5, -3), (1, 9), (1, 9)),
           ((0, 3, -5, 1), (0, 3, 1, 2), (1, 3, 2, 1)),
           ((1, -3), (2, 18), (0, 0)),
           "01000000 fdffffffffffffff 02000000 1200000000000000 00000000 0000000000000000")
    yield ("text", b"aaaa\x00a", ((0, 4, b"aa"), (1, 2, b"aa"), (2, 6, b"a\0a")),
           (3, 0, 1), "03000000 00000000 01000000")
    yield ("reach", ((0, 1, 1), (2,), (1,), ()),
           ((0, 2), (1, 0), (3, 3), (3, 0)), (True, False, True, False), "01000100")
    yield ("span", (-2, 7, 7), ((0, 3), (3, 3)), ((-2, 7, 12), (None, None, 0)),
           "feffffff 07000000 0c00000000000000 ffffff7f 00000080 0000000000000000")


def tiny(seed):
    rng = random.Random(seed)
    n = rng.randrange(10)
    vals = [-2**31, 2**31 - 1, 0, 0, -1, 1, 2, -2]
    a = tuple(rng.choices(vals, k=n))
    rows = tuple(zip(a, rng.choices(vals, k=n)))
    text = bytes(rng.choices((0, 98, 255), k=n))
    graph = tuple(tuple(rng.choices(range(n), k=rng.randrange(n+2))) for _ in a)
    edges = tuple(itertools.product(range(n), repeat=2))
    pairs = tuple(itertools.combinations_with_replacement(range(n+1), 2))
    rect = tuple(p + (rng.choice(vals), rng.choice(vals)) for p in pairs)
    words = (b"\0", b"b", b"\xff\xff", b"b\0", b"b"*64)
    searches = tuple(p + (rng.choice(words),) for p in pairs)
    yield "rect", rows, rect
    yield "span", a, pairs
    yield "text", text, searches
    yield "reach", graph, edges


def independent(kind, data, requests):
    if kind == "reach":
        paths = [set(vs) | {i} for i, vs in enumerate(data)]
        for k, row in enumerate(paths):
            for group in paths:
                if k in group:
                    group.update(row)
        return tuple(t in paths[s] for s, t in requests)
    if kind == "rect":
        def agg(weights):
            return len(weights), sum(weights)
        return tuple(agg([v for k, v in data[l:r] if lo <= k < hi])
                     for l, r, lo, hi in requests)
    if kind == "text":
        return tuple(sum(data.startswith(word, i) for i in range(l, r-len(word)+1))
                     for l, r, word in requests)
    answers = []
    for l, r in requests:
        row = sorted(data[l:r])
        answers.append((row[0], row[-1], sum(row)) if row else (None, None, 0))
    return tuple(answers)


def check(seed_count=200):
    if not __debug__:
        raise ValueError("enable assertions")
    rejected = comparisons = 0
    for kind, data, queries, expected, out in examples():
        encoded = wire.encode(kind, data, queries)
        assert same(wire.decode(encoded), (kind, data, queries))
        assert same(direct.SOLVE[kind](data, queries), expected)
        assert wire.output(kind, expected) == bytes.fromhex(out)
        for bad in [encoded + b"\0", b"X"+encoded[1:]] + [encoded[:i] for i in range(len(encoded))]:
            try:
                wire.decode(bad)
            except ValueError:
                rejected += 1
            else:
                raise AssertionError(kind)
    for seed in range(seed_count):
        for kind, data, queries in tiny(seed):
            raw = wire.encode(kind, data, queries)
            assert same(wire.decode(raw), (kind, data, queries))
            assert same(direct.SOLVE[kind](data, queries), independent(kind, data, queries))
            comparisons += len(queries)
    print(f"Matched {comparisons} answers, rejected {rejected} malformed files.")


if __name__ == "__main__":
    check()
