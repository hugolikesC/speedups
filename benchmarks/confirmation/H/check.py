"""Independent correctness checks and fresh direct versus dictionary timings."""
import csv
import sys
from argparse import ArgumentParser
from itertools import combinations
from random import Random
from statistics import median
from time import perf_counter_ns

from cases import cases


def pairs(tile):
    return sum((a - b) ** 2 for a, b in combinations(tile, 2))


def quadrants(text):
    x, y = int(text[:4], 16), int(text[4:], 16)
    code, half = 0, 32768
    while half:
        code *= 4
        if x >= half:
            x -= half
            code += 1
        if y >= half:
            y -= half
            code += 2
        half //= 2
    return code


def intervals(values):
    n = len(values)
    return max(sum(values[i:j]) for i in range(n + 1) for j in range(i, n + 1))


def grid(points):
    x, y, u, v = points
    row = [1] * (abs(u - x) + 1)
    for _ in range(abs(v - y)):
        for i in range(1, len(row)):
            row[i] += row[i - 1]
    return row[-1]


REFERENCES = {
    "h-contrast": (pairs, [bytes(16), bytes([255]) * 16, bytes(range(16))]),
    "h-morton": (quadrants, ["00000000", "ffff0000", "0000ffff", "ffffffff"]),
    "h-excursion": (intervals, [[], [-4, -3], [4, -2, 3], [1, -10, 6, 3, -1]]),
    "h-paths": (grid, [(2, 2, 2, 2), (0, 3, 9, 3), (4, 4, 0, 8)]),
}


def direct(fn, items, key):
    return [fn(x) for x in items], len(items)


def reuse(fn, items, key):
    memo = {}
    out = []
    missing = object()
    for x in items:
        token = x if key is None else key(x)
        value = memo.get(token, missing)
        if value is missing:
            value = memo[token] = fn(x)
        out.append(value)
    return out, len(memo)


def verify(batches, seed):
    replay = list(cases(seed))
    assert len(batches) == len(replay) == 4
    assert [b[0] for b in batches] == list(REFERENCES)
    expected = {}
    for batch, other in zip(batches, replay):
        name, fn, make, key = batch
        assert type(batch) is tuple and name == other[0]
        left, right, fresh = make(), make(), other[2]()
        assert type(left) is list and 16 <= len(left) <= 8192
        assert left == right == fresh and left is not right
        assert len(set(map(id, left + right))) == 2 * len(left)
        original = left.copy()
        ref, edges = REFERENCES[name]
        for x in edges:
            assert fn(x) == ref(x)
        answers = [ref(x) for x in fresh]
        values, calls = direct(fn, left, key)
        assert calls == len(answers) and values == answers
        assert all(type(v) is int for v in values)
        assert [fn(x) for x in reversed(right)] == answers[::-1]
        tokens = left if key is None else [key(x) for x in left]
        count = len(set(tokens))
        assert reuse(fn, right, key) == (answers, count)
        assert left == right == fresh
        assert all(a is b for a, b in zip(original, left))
        if name == "h-contrast":
            assert count == 32 and 0 in answers
        elif name == "h-morton":
            assert count == len(set(answers)) == len(left)
        elif name == "h-excursion":
            assert all(type(x) is list and len(x) == 16 for x in left)
            assert len(set(tokens[:600] + tokens[1500:])) <= 8
            assert all(t == tuple(x) for t, x in zip(tokens, left))
        else:
            assert len(set(left)) == 96 and count == 12
            assert all(tokens.count(t) == 8 for t in set(tokens))
        expected[name] = answers, count
    return expected


def measure(batches, expected, seed):
    rng = Random(seed)
    records = []
    orders = [("direct", direct), ("reuse", reuse)]
    work = batches.copy()
    for trial in range(1, 12):
        rng.shuffle(work)
        for name, fn, make, key in work:
            answers, count = expected[name]
            rng.shuffle(orders)
            elapsed = {}
            for label, method in orders:
                items = make()
                start = perf_counter_ns()
                out, calls = method(fn, items, key)
                elapsed[label] = perf_counter_ns() - start
                assert out == answers
                assert calls == (len(items) if label == "direct" else count)
                del out, items
            records.append((seed, name, trial, orders[0][0], len(answers), count,
                            elapsed["direct"], elapsed["reuse"]))
    return records


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=271828)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--timings", action="store_true")
    mode.add_argument("--csv", action="store_true")
    args = parser.parse_args()
    batches = list(cases(args.seed))
    expected = verify(batches, args.seed)
    if args.csv or args.timings:
        records = measure(batches, expected, args.seed)
    if args.csv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("seed", "case", "trial", "first", "items", "keys",
                         "direct_ns", "reuse_ns"))
        writer.writerows(records)
        return
    for name, (answers, count) in expected.items():
        print(f"{name} passed, {len(answers)} items and {count} keys")
        if args.timings:
            rows = [r for r in records if r[1] == name]
            direct_ns, reuse_ns = (median(r[i] for r in rows) for i in (6, 7))
            print(f"  Median direct {direct_ns / 1000:.2f} us,"
                  f" reuse {reuse_ns / 1000:.2f} us, ratio {direct_ns / reuse_ns:.2f}x")


if __name__ == "__main__":
    main()
