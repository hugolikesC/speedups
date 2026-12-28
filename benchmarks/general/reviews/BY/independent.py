"""Run alone, or pass a directory containing the reviewed experiment.py."""

from collections import Counter
from itertools import accumulate, product
import sys


def fused(data, x, drain, area=True):
    """One pass over the source, accumulating two moments."""
    n = len(data)
    if not area:
        total = sum(data)
        return x + total - n * drain, total
    total = moment = 0
    for b in data:
        total += b
        moment += total
    return x + total - n * drain, moment + n * x - drain * (n * (n + 1) // 2)


def fold(data, x, drain, area, meter):
    n = len(data)
    if meter is not None:
        meter["items"] += (3 if area else 1) * n
        meter["reductions"] += 1
    total = sum(data)
    fee = sum(accumulate(data)) + n * x - drain * (n * (n + 1) // 2) if area else total
    return x + total - n * drain, fee


def peel(data, start=0, drain=0, area=True, *, period=1, min_skip=None, meter=None):
    """Protect the last complete group and partial tail from the period test."""
    n, p, x = len(data), period, start
    if min_skip is None:
        min_skip = 128
    if not area or n < 3 * p:
        return fold(data, x, drain, area, meter)
    copies = n // p - 1
    cut = copies * p
    if cut - p < max(2, min_skip):
        return fold(data, x, drain, area, meter)

    if meter is not None:
        meter["edges"] += 1
    if data[0] != data[p]:
        return fold(data, x, drain, area, meter)
    if meter is not None:
        meter["edges"] += 1
    if data[cut - 1] != data[cut - 1 - p]:
        return fold(data, x, drain, area, meter)
    view = memoryview(data)
    if meter is not None:
        meter["views"] += 2
        meter["prefix_calls"] += 1
        meter["offered"] += cut - p - 2
    if not data.startswith(view[p + 1:cut - 1], 1):
        return fold(data, x, drain, area, meter)

    if meter is not None:
        meter["views"] += 2
        meter["jumps"] += 1
    delta, fee = fold(view[:p], 0, drain, True, meter)
    body = cut * x + copies * fee + p * delta * (copies * (copies - 1) // 2)
    end, final = fold(view[cut:], x + copies * delta, drain, True, meter)
    return end, body + final


def check(methods):
    tested = 0
    for n in range(9):
        for word in product((0, 255), repeat=n):
            data = bytes(word)
            for p in range(1, n + 2):
                for area in (True, False):
                    start, drain = -(1 << 90), (1 << 66) - p
                    x, cost = start, 0
                    for b in data:
                        x += b - drain
                        cost += x if area else b
                    args = data, start, drain, area
                    assert fused(*args) == (x, cost)
                    for method in methods:
                        result = method(*args, period=p, min_skip=1)
                        assert result == (x, cost), (word, p, area, result)
                    tested += 1
    return tested


def strips(kind):
    # Eight equal-format columns per row. Each frame is materialized separately.
    for i in range(1024 if kind == "sweep" else 12):
        row = bytes(5 + (i + 3 * j) % 13 for j in range(8))
        data = row * 128
        pos = None
        if kind == "partial":
            data += row[:3]
            pos = len(data) - 2
        elif kind == "footer" or (kind == "mixed" and i % 3 == 2):
            pos = len(data) - 2
        elif kind == "edge":
            pos = len(data) - 1
        elif kind == "interior":
            pos = len(data) - len(row) - 2
        elif kind == "sweep":
            pos = i
        if pos is not None:
            data = data[:pos] + bytes([data[pos] + 1]) + data[pos + 1:]
        yield data, i % 3, len(row)


def trial(kind, methods):
    # Compare entire ordered histories after later calls, including changed drains.
    expected = []
    histories = [[] for _ in methods]
    meters = [Counter() for _ in methods]
    baseline = Counter()
    size = 0
    x = -31
    for data, drain, p in strips(kind):
        size += len(data)
        direct = fold(data, x, drain, True, baseline)
        x, charge = fused(data, x, drain)
        assert direct == (x, charge)
        expected.append((x, charge))
        for fn, out, meter in zip(methods, histories, meters):
            start = out[-1][0] if out else -31
            reply = fn(data, start, drain, period=p, meter=meter)
            assert type(reply) is tuple and all(type(v) is int for v in reply)
            out.append(reply)
    assert all(history == expected for history in histories)
    assert baseline["items"] == 3 * size
    print(kind, "frames", len(expected), "builtin", baseline["items"], "fused", 2 * size)
    for fn, m in zip(methods, meters):
        pairs = m["edges"] + m["offered"]
        work = m["items"] + 2 * pairs
        print(fn.__name__, "work", work, "pairs", pairs, "counters", dict(m))
        if kind == "mixed":
            assert work == (12 * 2064 if fn is peel else 3 * size)
        if kind == "sweep":
            assert m["jumps"] == (8 if fn is peel else 0)


def main():
    methods = [peel]
    if len(sys.argv) == 2:
        sys.path.insert(0, sys.argv[1])
        from experiment import jump
        methods.insert(0, jump)
    print("Exhaustive inputs", check(methods))
    for kind in ("pure", "mixed", "footer", "edge", "partial", "interior", "sweep"):
        trial(kind, methods)


if __name__ == "__main__":
    main()
