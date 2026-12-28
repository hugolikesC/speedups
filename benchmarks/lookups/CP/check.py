"""Bounded, untimed checks for the machine-status generator and specialist."""

from itertools import product

from workload import cases, special


def reference(spec, request):
    answers = []
    for left, right in request:
        if left == right:
            answers.append((None, None))
            continue
        best = left
        for i in range(left + 1, right):
            if spec[i] < spec[best]:
                best = i
        answers.append((spec[best], best))
    return tuple(answers)


def verify(engine, spec, request):
    actual = engine.apply(request)
    assert type(actual) is tuple and actual == reference(spec, request)
    for pair in actual:
        assert type(pair) is tuple
        if pair[0] is not None:
            assert type(pair[0]) is int and type(pair[1]) is int
    return actual


def sample(seed):
    data = cases(seed)
    assert type(data) is dict and list(data) == ["machine-status"]
    assert data == cases(seed)
    spec, requests = data["machine-status"]
    n = len(spec)
    assert type(spec) is tuple and 1024 <= n <= 16384
    assert all(type(v) is int and 0 <= v <= 2 for v in spec)
    assert type(requests) is list and 64 <= len(requests) <= 100
    engine = special(spec)
    total = wide = short = 0
    empty = tied = False
    for request in requests:
        assert type(request) is tuple and len(request) <= 80
        for interval in request:
            assert type(interval) is tuple
            left, right = interval
            assert type(left) is int and type(right) is int and 0 <= left <= right <= n
            length = right - left
            total += length
            if length == 0:
                empty = True
            elif length <= 16:
                short += 1
                values = spec[left:right]
                tied |= values.count(min(values)) > 1
            else:
                assert 20 * length >= 19 * n
                wide += 1
        verify(engine, spec, request)
    assert empty and tied and () in requests
    assert wide == 12 and short > 100 * wide
    assert 100_000 <= total <= 5_000_000
    verify(engine, spec, tuple((i, n - i) for i in range(0, n // 2, 127)))
    assert data == cases(seed)
    return spec, tuple(map(len, requests))


def exhaustive():
    for n in range(1, 7):
        request = tuple((i, j) for j in range(n, -1, -1) for i in range(j + 1))
        for spec in product(range(3), repeat=n):
            engine = special(spec)
            verify(engine, spec, request + request[::-1])
            verify(engine, spec, ())


def interleave():
    n = 16384
    normal = (2,) * n
    faults = (0, 1, 1) + (2,) * (n - 6) + (1, 0, 0)
    a, b = special(normal), special(faults)
    request = ((1, n - 2), (1, n), (3, n - 3), (3, n - 2), (3, n - 1),
               (0, n), (n, n), (n - 1, n), (1, n))
    saved_a = verify(a, normal, request)
    saved_b = verify(b, faults, request)
    verify(a, normal, request[::-1])
    verify(b, faults, ())
    verify(b, faults, request[::-1])
    verify(a, normal, request)
    verify(b, faults, request)
    del a, b
    assert saved_a == reference(normal, request)
    assert saved_b == reference(faults, request)


def main():
    first, shape1 = sample(1)
    second, shape2 = sample(2)
    assert first != second and shape1 != shape2
    exhaustive()
    interleave()
    print("Machine-status checks passed.")


if __name__ == "__main__":
    main()
