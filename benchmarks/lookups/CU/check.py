"""Standalone differential and workload checks."""

from workload import cases, special


def reference(pixels, request):
    answers = []
    for left, right in request:
        if left == right:
            answers.append((None, None))
            continue
        pos = left
        for i in range(left + 1, right):
            if pixels[i] < pixels[pos]:
                pos = i
        answers.append((pixels[pos], pos))
    return tuple(answers)


def check_reply(engine, pixels, request):
    expected = reference(pixels, request)
    actual = engine.apply(request)
    assert type(actual) is tuple and actual == expected
    for pair in actual:
        assert type(pair) is tuple
        if pair[0] is not None:
            assert type(pair[0]) is int and type(pair[1]) is int
    return actual, expected


def sample(seed):
    result = cases(seed)
    assert type(result) is dict and list(result) == ["strip-local-lows"]
    assert result == cases(seed)
    item = result["strip-local-lows"]
    assert type(item) is tuple
    pixels, requests = item
    n = len(pixels)
    assert type(pixels) is tuple and 1024 <= n <= 16384
    assert all(type(x) is int and 0 <= x <= 255 for x in pixels)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert requests[0][:2] == ((0, n), (n, n))
    assert pixels.count(min(pixels)) > 1
    total = 0
    broad = 0
    for j, request in enumerate(requests):
        assert type(request) is tuple and 0 < len(request) <= 80
        for span in request:
            assert type(span) is tuple
            left, right = span
            assert type(left) is int and type(right) is int
            assert 0 <= left <= right <= n
            total += right - left
        if len(request) >= 56 and all(r - l >= n // 5 or l == r for l, r in request):
            assert j == broad
            broad += 1
        else:
            assert all(r - l <= 31 for l, r in request)
    assert 10 <= broad <= 12
    assert 100_000 <= total <= 5_000_000
    return item


def check_samples():
    a, qa = sample(1)
    b, qb = sample(2)
    assert a != b and qa != qb
    x, y = special(a), special(b)
    saved = []
    for i in range(max(len(qa), len(qb))):
        if i < len(qa):
            saved.append(check_reply(x, a, qa[i]))
        if i < len(qb):
            saved.append(check_reply(y, b, qb[i]))
    check_reply(x, a, qa[0])
    check_reply(y, b, ())
    del x, y
    assert all(old == expected for old, expected in saved)
    assert (a, qa) == cases(1)["strip-local-lows"]
    assert (b, qb) == cases(2)["strip-local-lows"]


def check_edges():
    for pixels in (
        (255,), (0,) * 65, (91,) * 97,
        tuple(range(1, 131)), tuple(range(130, 0, -1)),
        (240, 3, 3, 99, 17) * 29,
        (0, 255) * 49,
    ):
        engine = special(pixels)
        n = len(pixels)
        check_reply(engine, pixels, ())
        for left in range(n + 1):
            spans = tuple((left, right) for right in range(left, n + 1))
            check_reply(engine, pixels, spans[::-1] + spans[:2])

    # A tied low straddles the probe boundary, and others lie in the tail.
    for low in (0, 1):
        pixels = tuple(low if i in (255, 256, 320, 580, 581) else 255
                       for i in range(583))
        engine = special(pixels)
        saved = check_reply(engine, pixels, ((0, 583), (256, 258), (0, 583)))
        ends = (0, 1, 2, 31, 32, 33, 64, 65, 191, 223, 255, 256, 257,
                319, 320, 321, 322, 512, 544, 576, 580, 581, 582, 583)
        for left in ends:
            check_reply(engine, pixels, tuple((left, r) for r in ends if r >= left))
        del engine
        assert saved[0] == saved[1]


if __name__ == "__main__":
    check_edges()
    check_samples()
    print("OK")
