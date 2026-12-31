"""Validate the immutable wind trace and its half-open window requests."""

from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    data = generate(seed, n, q)
    assert type(data) is tuple and len(data) == 2
    values, requests = data
    assert type(values) is tuple and len(values) == n
    assert type(requests) is tuple and len(requests) == q
    assert all(type(x) is int and -(2**31) <= x < 2**31 for x in values)
    assert all(-1670 <= x <= 1670 for x in values)
    for pair in requests:
        assert type(pair) is tuple and len(pair) == 2
        left, right = pair
        assert type(left) is int and type(right) is int
        assert 0 <= left < right <= n
        assert (n + 7) // 8 <= right - left <= (3 * n + 3) // 4
    assert generate(seed, n, q) == data
    assert generate(seed, n, 0) == (values, ())
    if n == 1:
        assert requests == ((0, 1),) * q
    if n >= 127 and q >= 30:
        assert len(set(values)) > 1
        assert len({r - l for l, r in requests}) > 1
        assert len({r for _, r in requests}) > 1
    return data


def main():
    state = random.getstate()
    traces = []
    for seed in (1, 2, 3, 17):
        for n, q in ((1, 0), (1, 4), (2, 7), (8, 16), (127, 30), (3000, 700)):
            values, requests = check(seed, n, q)
            if n == 3000:
                traces.append(values)
                assert generate(seed, n, 5) == (values, requests[:5])
                assert generate(seed, 127, 0)[0] == values[:127]
    assert len(set(traces)) == len(traces)
    assert any(min(values) < 0 < max(values) for values in traces)
    assert state == random.getstate()
    print("Wind workload checks passed")


if __name__ == "__main__":
    main()
