"""Standalone differential checks for the operations log."""

from workload import cases, special


def reference(spec, request):
    answers = []
    for left, right in request:
        if left == right:
            answers.append((None, None))
            continue
        first = left
        for i in range(left + 1, right):
            if spec[i] < spec[first]:
                first = i
        answers.append((spec[first], first))
    return tuple(answers)


def exercise(spec, requests):
    engine = special(spec)
    other = special((7, -3, -3))
    probe = ((1, 3), (0, 1), (2, 2), (1, 3))
    saved = []
    for request in requests:
        expected = reference(spec, request)
        answer = engine.apply(request)
        assert type(answer) is tuple and answer == expected
        assert all(type(pair) is tuple and
                   all(x is None or type(x) is int for x in pair)
                   for pair in answer)
        saved.append((answer, expected))
        assert other.apply(probe) == ((-3, 1), (7, 0), (None, None), (-3, 1))
    assert engine.apply(()) == ()
    assert engine.apply(requests[0]) == saved[0][1]
    del engine, other
    assert all(answer == expected for answer, expected in saved)


def check_sample(seed):
    sample = cases(seed)
    assert sample == cases(seed)
    assert list(sample) == ["ops-log-windows"]
    spec, requests = sample["ops-log-windows"]
    n = len(spec)
    assert type(spec) is tuple and 1024 <= n <= 16384
    assert all(type(x) is int and -10**9 <= x <= 10**9 for x in spec)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert () in requests
    total = suffixes = audits = 0
    tied = empty = duplicate = False
    for request in requests:
        assert type(request) is tuple and len(request) <= 80
        duplicate |= len(set(request)) < len(request)
        for interval in request:
            assert type(interval) is tuple
            left, right = interval
            assert type(left) is int and type(right) is int
            assert 0 <= left <= right <= n
            total += right - left
            if left == right:
                empty = True
            elif right == n:
                suffixes += 1
                if not tied:
                    window = spec[left:right]
                    tied = window.count(min(window)) > 1
            elif left > 0:
                audits += 1
    assert 100_000 <= total <= 5_000_000
    assert suffixes > audits > 0 and tied and empty and duplicate
    # New windows exercise historical ranges and near-end cutoffs.
    probes = [tuple((left, right) for left in
                    (0, 1, right // 3, right - 1, right, 0))
              for right in range(1, n, 47)]
    exercise(spec, requests + probes)
    return spec, tuple(map(len, requests))


def main():
    for spec in (
        (0,), (4,) * 17, tuple(range(33)), tuple(range(65, 0, -1)),
        (-10**9, 10**9, -10**9, 3, 3, -10**9),
        (2, -1) * 32 + (-2,), (5,) * 7 + (0,) * 18 + (-1,),
    ):
        intervals = [(left, right) for right in range(len(spec) + 1)
                     for left in range(right + 1)]
        batches = [tuple(intervals[i:i + 64]) for i in range(0, len(intervals), 64)]
        exercise(spec, batches)
    first, shape1 = check_sample(1)
    second, shape2 = check_sample(2)
    assert first != second and shape1 != shape2
    print("OK")


if __name__ == "__main__":
    main()
