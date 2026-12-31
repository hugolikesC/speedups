"""Validate structure, the isolated rise and reflected range answers."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stress


LOW = -2147483648
HIGH = 2147483647


def reference(values, window):
    left, right = window
    part = values[left:right]
    if not part:
        return None, None, 0
    return min(part), max(part), sum(part)


def check_case(case):
    assert type(case) is tuple and len(case) == 3
    name, values, requests = case
    assert type(name) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", name)
    assert type(values) is tuple and 3 <= len(values) <= 4096
    assert all(type(x) is int and LOW <= x <= HIGH for x in values)
    assert LOW in values and HIGH in values
    n = len(values)
    assert type(requests) is tuple and 1 <= len(requests) <= 240
    for window in requests:
        assert type(window) is tuple and len(window) == 2
        left, right = window
        assert type(left) is int and type(right) is int
        assert 0 <= left <= right <= n

    rises = tuple(i for i in range(1, n) if values[i - 1] < values[i])
    assert len(rises) == 1
    dip = name.endswith("_dip")
    assert dip or name.endswith("_peak")
    p = rises[0] - 1 if dip else rises[0]
    assert 0 < p < n - 1 and values[p - 1] == values[p + 1]
    assert (values[p] < values[p - 1]) == dip
    fixed = values[:p] + (values[p - 1],) + values[p + 1:]
    assert all(a >= b for a, b in zip(fixed, fixed[1:]))
    for window in ((0, 0), (0, n), (n, n), (p, p + 1), (p - 1, p + 2)):
        assert window in requests
    if n <= 20:
        assert len(set(requests)) == (n + 1) * (n + 2) // 2
    else:
        for window in ((0, p), (0, p + 1), (0, p + 2), (p - 1, n), (p, n), (p + 1, n)):
            assert window in requests
    low, high, total = reference(values, (p - 1, p + 2))
    assert (low if dip else high) == values[p]
    assert total == 2 * values[p - 1] + values[p]


def check_pair(first, second):
    name, values, requests = first
    other, reflected, windows = second
    assert name.endswith("_dip") and other == name[:-4] + "_peak"
    assert len(values) == len(reflected) and len(requests) == len(windows)
    assert all(x + y == -1 for x, y in zip(values, reversed(reflected)))
    n = len(values)
    for (left, right), window in zip(requests, windows):
        assert window == (n - right, n - left)
        low, high, total = reference(values, (left, right))
        expected = (None, None, 0) if left == right else (
            -1 - high, -1 - low, -total - (right - left)
        )
        assert reference(reflected, window) == expected


def main():
    cases = tuple(stress.cases())
    assert len(cases) == 12 and cases == tuple(stress.cases())
    for case in cases:
        check_case(case)
    assert len({case[0] for case in cases}) == len(cases)
    assert sum(len(v) >= 3000 and len(q) == 240 for _, v, q in cases) >= 2
    for first, second in zip(cases[::2], cases[1::2]):
        check_pair(first, second)
    datasets = {name: values for name, values, _ in cases}
    assert reference(datasets["tiny_dip"], (0, 3)) == (LOW, HIGH, 2147483646)
    assert reference(datasets["tiny_peak"], (0, 3)) == (LOW, HIGH, -2147483649)
    assert reference(datasets["balanced_dip"], (0, 52)) == (LOW, HIGH, 0)
    assert reference(datasets["fringe_dip"], (0, 4055)) == (HIGH, HIGH, 4055 * HIGH)
    assert reference(datasets["fringe_dip"], (0, 4057)) == (LOW + 1, HIGH, 4055 * HIGH)
    assert reference(datasets["fringe_dip"], (4055, 4055)) == (None, None, 0)
    print("Passed 12 cases and", sum(len(q) for _, _, q in cases), "range checks")


if __name__ == "__main__":
    main()
