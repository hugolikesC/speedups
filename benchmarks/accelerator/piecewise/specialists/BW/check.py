"""Compare daily scans and independent sums from three samples per interval."""

import importlib.util
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def load(path):
    spec = importlib.util.spec_from_file_location("assigned_workload", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    return workload


def sample(node, day):
    if type(node) is int:
        return node
    if node == "x":
        return day
    if node[0] == "if":
        _, relation, a, b, c, yes, no = node
        value = a * day**2 + b * day + c
        assert relation in ("<", "<=")
        take = value < 0 if relation == "<" else value <= 0
        return sample(yes if take else no, day)
    assert node[0] in ("+", "*")
    left, right = sample(node[1], day), sample(node[2], day)
    return left + right if node[0] == "+" else left * right


def promotion(rule, n):
    _, op, a, b, c, _, _ = rule
    assert op == "<" and a > 0 and b > 0
    low, high = 0, n
    while low < high:
        mid = (low + high) // 2
        if a * mid**2 + b * mid + c < 0:
            low = mid + 1
        else:
            high = mid
    assert low == n or a * low**2 + b * low + c >= 0
    assert low == 0 or a * (low - 1)**2 + b * (low - 1) + c < 0
    return low


def reference(n, expr):
    if not n:
        return 0
    narrow = expr[2][2][2]
    cuts = sorted({0, n, n // 3, 2 * n // 3 + 1,
                   promotion(narrow, n), promotion(narrow[6], n)})
    result = 0
    for start, stop in zip(cuts, cuts[1:]):
        size = stop - start
        if size < 3:
            result += sum(sample(expr, t) for t in range(start, stop))
            continue
        y0, y1, y2 = (sample(expr, start + i) for i in range(3))
        linear = y1 - y0
        second = y2 - 2 * y1 + y0
        last = y0 + (size - 1) * linear + comb(size - 1, 2) * second
        assert last == sample(expr, stop - 1)
        result += size * y0 + comb(size, 2) * linear + comb(size, 3) * second
    return result


def equality_case(n):
    # A valid layout that reaches the first capacity exactly on day 31.
    payload, step = 1024, 64
    initial = 2**17 - 31 * step
    count = ("*", ("+", "x", 1), ("+", initial, ("*", step, "x")))
    assert sample(count, 31) * payload == 2**32
    a, b, c = payload * step, payload * (initial + step), payload * initial
    larger = ("if", "<", a, b, c - 2**64, 8, 16)
    index = ("if", "<", a, b, c - 2**32, 4, larger)
    first, last = n // 3, 2 * n // 3
    copies = ("if", "<=", 1, -first - last, first * last, 2, 1)
    return ("*", copies, ("*", count, ("+", payload, index)))


def check(workload):
    direct_count = control_count = 0
    maximum = 10**15
    for seed in range(-6, 6):
        for days in (0, 1, 2, 3, 4, 5, 8, 12, 24, 31, 32, 33, 48,
                     63, 64, 85, 117, 149, 160, 194, 250, 360, 551, 1024):
            n, expr = workload.generate(seed, days)
            result = solve(n, expr)
            assert type(result) is int
            assert result == workload.direct(n, expr) == reference(n, expr), (seed, n)
            direct_count += 1

        _, example = workload.generate(seed, maximum)
        second = promotion(example[2][2][2][6], maximum)
        assert 1 < second < maximum // 3
        # Move the final snapshot and both migration endpoints across
        # the promotion without simulating the intervening days.
        lengths = {maximum, maximum - 1, 10**12 + 7}
        for pivot in (second, 3 * second, (3 * second + 1) // 2):
            lengths.update(range(pivot - 2, pivot + 3))
        for days in sorted(lengths):
            n, expr = workload.generate(seed, days)
            result = solve(n, expr)
            assert type(result) is int and result == reference(n, expr), (seed, n)
            control_count += 1

    for n in (30, 31, 32, 33, 46, 47, 48, 92, 93, 94, 95, 96):
        expr = equality_case(n)
        assert solve(n, expr) == workload.direct(n, expr) == reference(n, expr)
    print(f"{direct_count} generated scans, {control_count} long controls, 12 exact-capacity checks")


if __name__ == "__main__":
    check(load(sys.argv[1]))
