"""Local checks for the harvest report generator."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    batch = generate(seed, n, q)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == generate(seed, n, q)
    values, requests = batch
    assert type(values) is tuple and len(values) == n
    assert type(requests) is tuple and len(requests) == q
    assert all(type(v) is int and 0 <= v < 2**31 for v in values)
    assert values == generate(seed, n + 1, 0)[0][:n]

    # A weekly rest day limits a run to six picking days on each side
    # of a plot boundary. Even the shortest complete plot lasts eight weeks.
    run = 0
    for v in values:
        run = run + 1 if v else 0
        assert run <= 12
    for request in requests:
        assert type(request) is tuple and len(request) == 2
        left, right = request
        assert type(left) is int and type(right) is int
        assert 0 <= left < right <= n and right - left <= 98
    if n == 1:
        assert requests == ((0, 1),) * q
    if n >= 127:
        assert min(values) == 0 < max(values)
    return batch


def main():
    seeds = (17, 6641, 93103)
    for n, q in ((1, 0), (1, 4), (7, 12), (127, 30), (3000, 700)):
        runs = tuple(check(seed, n, q) for seed in seeds)
        if n >= 127:
            assert len({v for v, _ in runs}) == len(seeds)
            assert len({r for _, r in runs}) == len(seeds)
    for n, q in ((0, 1), (1, -1)):
        try:
            generate(17, n, q)
        except ValueError:
            continue
        raise AssertionError("invalid dimensions accepted")
    print("All checks passed")


if __name__ == "__main__":
    main()
