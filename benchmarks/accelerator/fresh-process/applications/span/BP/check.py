"""Check the generated series and the shape of its review requests."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    values, requests = result
    assert type(values) is tuple and len(values) == n
    assert type(requests) is tuple and len(requests) == q
    assert result == generate(seed, n, q)
    assert generate(seed, n, q // 2) == (values, requests[:q // 2])
    assert generate(seed, n + 1, 0)[0][:n] == values

    stopped = 0
    restarts = set()
    for i, delta in enumerate(values):
        assert type(delta) is int and -(1 << 31) <= delta < (1 << 31)
        assert -150 <= delta <= -80 or -7 <= delta <= 25
        if stopped and delta > -80:
            restarts.add(i)
            assert delta >= 3
        stopped = stopped + 1 if delta <= -80 else 0
        assert stopped <= 5

    for request in requests:
        assert type(request) is tuple and len(request) == 2
        left, right = request
        assert type(left) is int and type(right) is int
        assert 0 <= left <= right <= n

    if (n, q) == (3000, 700):
        assert any(l in restarts or r in restarts for l, r in requests)
        assert any(r - l > 96 for l, r in requests)
        assert any(0 < r - l < 96 for l, r in requests)
        assert any(l % 96 and r % 96 and l < r for l, r in requests)
        starts = [l for l, _ in requests if l % 96 == 0]
        ends = [r for _, r in requests if r % 96 == 0 or r == n]
        assert len(set(starts)) < len(starts)
        assert len(set(ends)) < len(ends)
    if n == 1 and q == 64:
        assert set(requests) == {(0, 0), (0, 1), (1, 1)}


if __name__ == "__main__":
    for seed in (1, 2, 3, 71):
        for n, q in ((1, 0), (1, 4), (1, 64), (96, 7), (97, 0),
                     (127, 30), (193, 99), (3000, 700)):
            check(seed, n, q)
    assert generate(1, 127, 30) != generate(2, 127, 30)
    print("Production series and range checks passed for four seeds.")
