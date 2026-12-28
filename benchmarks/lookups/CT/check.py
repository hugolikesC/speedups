"""Check the generated schedules and compare replies with a direct scan."""

from workload import cases, special


def sample(seed):
    data = cases(seed)
    assert list(data) == ["batch-schedules"] and data == cases(seed)
    spec, requests = data["batch-schedules"]
    n = len(spec)
    assert type(spec) is tuple and 1024 <= n <= 16384
    assert all(type(x) is int and -10**9 <= x <= 10**9 for x in spec)
    assert spec == spec[:48] * (n // 48)
    assert type(requests) is list and 64 <= len(requests) <= 100
    total = 0
    empty = tied = False
    for request in requests:
        assert type(request) is tuple and len(request) <= 80
        for pair in request:
            assert type(pair) is tuple
            left, right = pair
            assert type(left) is type(right) is int
            assert 0 <= left <= right <= n and left % 48 == right % 48 == 0
            total += right - left
            empty |= left == right
            tied |= right - left >= 96  # At least two copies of the minimum
    assert empty and tied and () in requests
    assert 100_000 <= total <= 5_000_000
    return spec, requests


def compare(engine, spec, request):
    expected = tuple(
        min(((spec[i], i) for i in range(left, right)), default=(None, None))
        for left, right in request
    )
    answer = engine.apply(request)
    assert type(answer) is tuple and answer == expected
    for pair in answer:
        assert type(pair) is tuple
        if pair[1] is not None:
            assert type(pair[0]) is type(pair[1]) is int
    return answer, expected


def stress(engine, spec):
    n = len(spec)
    for left in range(48, 96):
        spans = (0, 1, 2, 17, 24, 46, 47, 48, 49, 96)
        request = tuple((left, left + width) for width in spans)
        compare(engine, spec, ((left, n),) + request + ((left, n),))
    compare(engine, spec, tuple((i, n) for i in range(n - 48, n + 1)))


def main():
    a, batches_a = sample(1)
    b, batches_b = sample(2)
    assert a[:48] != b[:48] and batches_a != batches_b
    assert len(batches_a) == len(batches_b)
    first, second = special(a), special(b)
    saved = []
    for x, y in zip(batches_a, batches_b):
        saved.append(compare(first, a, x))
        saved.append(compare(second, b, y))
    stress(first, a)
    stress(second, b)
    del first, second
    assert all(answer == expected for answer, expected in saved)

    for plan in (
        (7,) * 48,
        tuple(range(48)),
        tuple(range(48, 0, -1)),
        (-10**9,) + (10**9,) * 46 + (-10**9,),
        (4, 1, 1, 5, -3, 0) * 8,
    ):
        spec = plan * 4
        stress(special(spec), spec)
    print("OK")


if __name__ == "__main__":
    main()
