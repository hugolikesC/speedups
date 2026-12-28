"""Replay the generated reports and exercise other valid windows."""

from workload import cases, special


def scan(days, request):
    result = []
    for left, right in request:
        if left == right:
            result.append((None, None))
            continue
        best = left
        for i in range(left + 1, right):
            if days[i] < days[best]:
                best = i
        result.append((days[best], best))
    return tuple(result)


def verify(days, requests):
    other = tuple(-v for v in days)
    engines = ((days, special(days)), (other, special(other)))
    saved = []
    for request in requests:
        for spec, engine in engines:
            expected = scan(spec, request)
            reply = engine.apply(request)
            assert type(reply) is tuple and reply == expected
            for pair in reply:
                assert type(pair) is tuple
                assert pair == (None, None) or all(type(v) is int for v in pair)
            saved.append((reply, expected))
    del engines, engine
    assert all(reply == expected for reply, expected in saved)


def sample(seed):
    data = cases(seed)
    assert list(data) == ["order-windows"] and data == cases(seed)
    days, requests = data["order-windows"]
    assert type(days) is tuple and 1024 <= len(days) <= 16384
    assert all(type(v) is int and abs(v) <= 10**9 for v in days)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert all(type(q) is tuple and len(q) <= 80 for q in requests)
    assert () in requests and any(len(q) > len(set(q)) for q in requests)
    windows = [w for q in requests for w in q]
    assert all(type(w) is tuple and len(w) == 2 for w in windows)
    for left, right in windows:
        assert type(left) is type(right) is int and 0 <= left <= right <= len(days)
    assert 100_000 <= sum(r - l for l, r in windows) <= 5_000_000
    assert len(set(windows)) <= 64
    assert any(l == r for l, r in windows)
    assert any(l < r and days[l:r].count(min(days[l:r])) > 1 for l, r in windows)

    # More distinct windows than the cache can hold, even in a single call.
    fresh = tuple((i, i + 1 + i % 37) for i in range(300))
    verify(days, requests + [fresh, fresh[::-1], requests[1], requests[-1]])
    return days, [len(q) for q in requests]


def main():
    a, shapes_a = sample(1)
    b, shapes_b = sample(2)
    assert a != b and shapes_a != shapes_b
    for days in [(0,), (5,) * 8, (-10**9, 7, -10**9, -10**9, 10**9)]:
        windows = tuple((i, j) for i in range(len(days) + 1)
                        for j in range(i, len(days) + 1))
        verify(days, [(), windows, windows[::-1] + windows, (), windows])
    print("OK")


if __name__ == "__main__":
    main()
