"""Standalone differential and contract checks for the meter workload."""

from workload import cases, special


def reference(spec, request):
    result = []
    for left, right in request:
        if left == right:
            result.append((None, None))
        else:
            value = min(spec[left:right])
            result.append((value, spec.index(value, left, right)))
    return tuple(result)


def verify(engine, spec, request):
    expected = reference(spec, request)
    reply = engine.apply(request)
    assert type(reply) is tuple and reply == expected
    for pair in reply:
        assert type(pair) is tuple
        assert all(x is None or type(x) is int for x in pair)
    return reply, expected


def sample(seed):
    data = cases(seed)
    assert type(data) is dict and list(data) == ["meter-floor"]
    assert data == cases(seed)
    spec, requests = data["meter-floor"]
    n = len(spec)
    assert type(spec) is tuple and n == 4096
    assert all(type(v) is int and 0 <= v <= 15 for v in spec)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert () in requests and (0, 2) in requests[1] and spec[0] == spec[1]
    total = tied = nonempty = 0
    for request in requests:
        assert type(request) is tuple and len(request) <= 80
        for interval in request:
            assert type(interval) is tuple
            left, right = interval
            assert type(left) is type(right) is int
            assert 0 <= left <= right <= n and right - left <= 48
            total += right - left
            if left < right:
                window = spec[left:right]
                nonempty += 1
                tied += window.count(min(window)) > 1
    assert 100_000 <= total <= 5_000_000
    assert tied * 2 > nonempty
    return spec, requests


def stress(spec):
    n = len(spec)
    edges = ((n, n), (0, n), (n - 1, n), (0, 0), (0, n))
    probes = tuple((i, min(n, i + width))
                   for i in (0, 1, n // 2, n - 1)
                   for width in (0, 1, 2, 3, 4, 5, 7, 16, 49, n))
    engine = special(spec)
    old, expected = verify(engine, spec, edges)
    verify(engine, spec, probes[::-1])
    verify(engine, spec, ())
    verify(engine, spec, edges)
    del engine
    assert old == expected


def main():
    for spec in ((7,), (3,) * 64, (4, 2, 2, 5, 2, 1, 1, 0),
                 (10**9, -10**9) * 32, tuple(range(128)),
                 tuple(range(4095, -1, -1))):
        stress(spec)

    a, ra = sample(1)
    b, rb = sample(2)
    assert a != b and ra != rb and len(ra) == len(rb)
    first, second = special(a), special(b)
    saved = []
    for qa, qb in zip(ra, rb):
        saved.append(verify(first, a, qa))
        saved.append(verify(second, b, qb))
    verify(first, a, rb[-1])
    verify(second, b, ra[-1])
    del first, second
    assert all(reply == expected for reply, expected in saved)
    stress(a)
    stress(b)
    print("meter-floor checks passed")


if __name__ == "__main__":
    main()
