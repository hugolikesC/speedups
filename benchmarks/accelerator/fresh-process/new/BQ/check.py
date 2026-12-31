"""Check the generated data contract and recording continuity."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check_case(seed, n, q):
    batch = generate(seed, n, q)
    assert type(batch) is tuple and len(batch) == 2
    values, requests = batch
    assert type(values) is tuple and 1 <= len(values) == n <= 131072
    assert type(requests) is tuple and 0 <= len(requests) == q <= 32768
    assert all(type(v) is int and -(2**31) <= v < 2**31 for v in values)
    for request in requests:
        assert type(request) is tuple and len(request) == 2
        left, right = request
        assert type(left) is int and type(right) is int
        assert 0 <= left < right <= n
    assert batch == generate(seed, n, q)
    more_values, more_requests = generate(seed, n, q + 3)
    assert more_values == values and more_requests[:q] == requests
    if n == 1:
        assert requests == ((0, 1),) * q
    return batch


def check():
    recordings = set()
    sessions = set()
    for seed in (0, 19, 325, 8071):
        previous = ()
        for n, q in ((1, 0), (1, 4), (127, 30), (3000, 700), (6400, 160)):
            values, requests = check_case(seed, n, q)
            assert values[:len(previous)] == previous
            previous = values
            if n == 3000:
                recordings.add(values)
                sessions.add(requests)
                assert min(values) < 0 < max(values)
                assert len({r - l for l, r in requests}) > 1
                assert any(
                    c - a == d - b == 5
                    for (a, b), (c, d) in zip(requests, requests[1:])
                )
    assert len(recordings) == len(sessions) == 4
    for n, q in ((0, 0), (-1, 1), (1, -1)):
        try:
            generate(0, n, q)
        except ValueError:
            continue
        raise AssertionError((n, q))


if __name__ == "__main__":
    check()
    print("Checks passed for four seeds and five sizes.")
