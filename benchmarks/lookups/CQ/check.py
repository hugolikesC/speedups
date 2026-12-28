"""Replay with python3 -B check.py from this directory."""

from workload import cases, special


def scan(spec, request):
    result = []
    for left, right in request:
        if left == right:
            result.append((None, None))
            continue
        first = left
        for i in range(left + 1, right):
            if spec[i] < spec[first]:
                first = i
        result.append((spec[first], first))
    return tuple(result)


def exercise(samples):
    engines = [special(spec) for spec, _ in samples]
    saved = []
    for i in range(max(len(requests) for _, requests in samples)):
        for j, (spec, requests) in enumerate(samples):
            if i >= len(requests):
                continue
            request = requests[i]
            expected = scan(spec, request)
            reply = engines[j].apply(request)
            assert reply == expected
            assert type(reply) is tuple and all(type(p) is tuple for p in reply)
            assert all(type(v) is int and type(k) is int
                       for v, k in reply if k is not None)
            saved.append((reply, expected))
    for j, (spec, requests) in enumerate(samples):
        assert engines[j].apply(()) == ()
        assert engines[j].apply(requests[0]) == scan(spec, requests[0])
        n = len(spec)
        fresh = ((0, n), (n, n), (n // 2, n), (n - 1, n), (0, 0))
        assert engines[j].apply(fresh) == scan(spec, fresh)
    del engines
    assert all(reply == expected for reply, expected in saved)


def generated(seed):
    sample = cases(seed)
    assert sample == cases(seed)
    assert list(sample) == ["shelf-price-history"]
    spec, requests = sample["shelf-price-history"]
    assert type(spec) is tuple and 1024 <= len(spec) <= 16384
    assert all(type(p) is int and -10**9 <= p <= 10**9 for p in spec)
    assert type(requests) is list and 64 <= len(requests) <= 100
    total = 0
    empty = tied = duplicate = False
    for request in requests:
        assert type(request) is tuple and len(request) <= 80
        duplicate |= len(set(request)) < len(request)
        for interval in request:
            assert type(interval) is tuple
            left, right = interval
            assert type(left) is int and type(right) is int
            assert 0 <= left <= right <= len(spec)
            total += right - left
            if left == right:
                empty = True
            elif not tied:
                window = spec[left:right]
                tied = window.count(min(window)) > 1
    assert 100_000 <= total <= 5_000_000
    assert empty and tied and duplicate
    return spec, requests


def exhaustive(spec):
    n = len(spec)
    queries = tuple((l, r) for l in range(n + 1) for r in range(l, n + 1))
    exercise([(spec, [queries, (), queries[::-1]])])


def main():
    one, two = generated(1), generated(2)
    assert one[0] != two[0]
    assert list(map(len, one[1])) != list(map(len, two[1]))
    exercise([one, two])

    for spec in ((0,), (5,) * 25, tuple(range(20)), (9, 3, 3, 8, 3, 3, 1),
                 (10**9, -10**9, 0, -10**9), (2, 1) * 12):
        exhaustive(spec)
    for count in (1, 2, 3, 4, 5, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65):
        exhaustive(tuple(range(count, -1, -1)))

    n = 16384
    wide = ((0, n), (1, n), (0, n - 1), (n - 1, n), (n, n), (0, n))
    middle = ((4097, 12288), (8191, 8193), (8192, n), (8193, n - 1))
    exercise([((4,) * 4096 + (2,) * 4096 + (4, 2) * 4096, [wide, middle]),
              (tuple(range(n, 0, -1)), [middle, wide])])
    print("OK")


if __name__ == "__main__":
    main()
