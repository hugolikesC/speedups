"""Validate the public generator and its recording boundaries."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    values, requests = result
    assert type(values) is tuple and len(values) == n
    assert type(requests) is tuple and len(requests) == q
    assert all(type(v) is int and -(1 << 31) <= v < (1 << 31) for v in values)
    for request in requests:
        assert type(request) is tuple and len(request) == 2
        left, right = request
        assert type(left) is int and type(right) is int
        assert 0 <= left < right <= n
    assert result == generate(seed, n, q)
    if n == 1:
        assert requests == ((0, 1),) * q
    if n == 3000:
        assert min(values) < max(values) < 0
        widths = {r - l for l, r in requests}
        assert {15, 30, 60, 180, 1440} <= widths
        assert any(0 < l < r < n and r - l not in (15, 30, 60, 180, 1440)
                   for l, r in requests)
        assert generate(seed, n, 17) == (values, requests[:17])
    return result


def main():
    recordings = set()
    reports = set()
    for seed in (1, 2, 37, 83):
        one, _ = check(seed, 1, 0)
        assert check(seed, 1, 4)[0] == one
        short, _ = check(seed, 127, 30)
        full, requests = check(seed, 3000, 700)
        assert full[:127] == short and short[:1] == one
        recordings.add(full)
        reports.add(requests)
    assert len(recordings) == len(reports) == 4
    for n, q in ((0, 0), (1, -1)):
        try:
            generate(1, n, q)
        except ValueError:
            continue
        raise AssertionError("Invalid size was accepted")
    print("Generator checks passed")


if __name__ == "__main__":
    main()
