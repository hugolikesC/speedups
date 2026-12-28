"""Replay the inspection traces and independently check range minima."""

from workload import cases, special


def reference(spec, request):
    out = []
    for left, right in request:
        if left == right:
            out.append((None, None))
        else:
            value = min(spec[left:right])
            out.append((value, spec.index(value, left, right)))
    return tuple(out)


def check_call(engine, spec, request):
    expected = reference(spec, request)
    answer = engine.apply(request)
    assert type(answer) is tuple and answer == expected
    for pair in answer:
        assert type(pair) is tuple
        assert pair == (None, None) or all(type(x) is int for x in pair)
    return answer, expected


def sample(seed):
    data = cases(seed)
    assert list(data) == ["strip-inspection"]
    spec, requests = data["strip-inspection"]
    n = len(spec)
    assert type(spec) is tuple and 1024 <= n <= 16384
    assert all(type(x) is int and -31 <= x <= 31 for x in spec)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert () in requests and spec[0] == spec[1] and (0, 2) in requests[0]
    total = 0
    for batch in requests:
        assert type(batch) is tuple and len(batch) <= 80
        for interval in batch:
            left, right = interval
            assert type(interval) is tuple and type(left) is type(right) is int
            assert 0 <= left <= right <= n
            total += right - left
        if batch:
            x, end = batch[-1]
            assert x == end and (0, x) in batch and (x, n) in batch
            assert batch[0] == batch[-5]
            assert all(left <= x <= right for left, right in batch[:-4])
    assert 100_000 <= total <= 5_000_000
    return spec, requests


def check_traces():
    a, forward = sample(1)
    b, backward = sample(2)
    assert a != b and forward != backward
    first, second = special(a), special(b)
    saved = []
    for batch in forward:
        saved.append(check_call(first, a, batch))
    for batch, other in zip(reversed(forward), backward):
        saved.append(check_call(second, b, other))
        check_call(first, a, batch)
    assert len(forward) == len(backward)
    for spec, engine in ((a, first), (b, second)):
        n = len(spec)
        for i in range(0, n, 17):
            probe = ((i, n), (i, i), (i, i + 1), (0, i), (i // 2, n - i // 2))
            check_call(engine, spec, probe)
    del engine, first, second
    assert all(answer == expected for answer, expected in saved)
    assert (a, forward) == sample(1) and (b, backward) == sample(2)


def check_transitions():
    # Try every ordered pair of intervals, including a cached tie moving out.
    for spec in ((7,), (4,) * 6, (3, -2, -2, 1, -2, -3, -3),
                 (0, 3, 2, 2, -1, 0), (10**9, 0, -(10**9), 10**9)):
        n = len(spec)
        intervals = [(l, r) for l in range(n + 1) for r in range(l, n + 1)]
        engine = special(spec)
        check_call(engine, spec, ())
        for prev in intervals:
            for cur in intervals:
                check_call(engine, spec, (prev, (n, n), cur, cur))


def check_stress():
    n = 1025
    for spec in (tuple(range(n)), tuple(reversed(range(n))), (0,) * n,
                 tuple(31 - i % 63 for i in range(n))):
        engine = special(spec)
        for i in range(0, n // 2):
            batch = ((i, n - i), (0, n), (i, n), (0, i), (n, n), (i, i + 1))
            check_call(engine, spec, batch)


def main():
    check_transitions()
    check_traces()
    check_stress()
    print("Inspection checks passed.")


if __name__ == "__main__":
    main()
