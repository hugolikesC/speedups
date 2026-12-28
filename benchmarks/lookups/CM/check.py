"""Standalone checks for the terrain profile workload."""

from random import Random

from workload import cases, special


def _reference(heights, request):
    return tuple(min(((heights[i], i) for i in range(left, right)),
                     default=(None, None))
                 for left, right in request)


def _check(heights, requests):
    engine = special(heights)
    other = special(heights[::-1])
    saved = []
    for request in requests:
        expected = _reference(heights, request)
        reply = engine.apply(request)
        assert type(reply) is tuple and reply == expected
        for pair in reply:
            assert type(pair) is tuple
            if pair[0] is not None:
                assert type(pair[0]) is type(pair[1]) is int
        saved.append((reply, expected))

    n = len(heights)
    edges = ((n, n), (0, 1), (0, n), (n - 1, n), (0, 1))
    assert other.apply(edges) == _reference(heights[::-1], edges)
    assert engine.apply(edges) == _reference(heights, edges)
    assert other.apply(()) == engine.apply(()) == ()
    del engine, other
    assert all(reply == expected for reply, expected in saved)


def _toys():
    for heights in (
        (7,), (0,) * 17, tuple(range(45)), tuple(range(45, 0, -1)),
        (4, 0, 0, 6, 2, 2, 5, 0, 3),
        (10**9, -10**9, 8, 4, -10**9, 9, 3),
        (0,) + (7, 5, 5, 9, 9, 5, 5, 8) * 8 + (4, 1),
    ):
        n = len(heights)
        _check(heights, (tuple((l, r) for r in range(n, l - 1, -1))
                         for l in range(n + 1)))


def _sample(seed):
    sample = cases(seed)
    assert list(sample) == ["terrain-profile"] and sample == cases(seed)
    heights, requests = sample["terrain-profile"]
    n = len(heights)
    assert type(heights) is tuple and 1024 <= n <= 16384
    assert all(type(h) is int and -10**9 <= h <= 10**9 for h in heights)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert () in requests and any(len(set(q)) < len(q) for q in requests)
    total = 0
    empty = tied = dry = False
    for request in requests:
        assert type(request) is tuple and len(request) <= 80
        for left, right in request:
            assert type(left) is type(right) is int and 0 <= left <= right <= n
            if left == right:
                empty = True
                continue
            assert n // 8 <= right - left <= 2 * n // 5
            total += right - left
            water = heights[left:right].count(0)
            tied |= water >= 2
            dry |= water == 0
    assert 100_000 <= total <= 5_000_000 and empty and tied and dry
    _check(heights, requests)

    # Unseen windows include arbitrary widths and clipped coastlines.
    rng = Random(seed)
    points = [int(rng.random() * (n + 1)) for _ in range(320)]
    extra = [tuple(sorted((a, b))) for a, b in zip(points[::2], points[1::2])]
    coast = heights.index(0)
    extra.extend(((0, coast), (0, coast + 1), (coast + 1, n), (n, n)))
    _check(heights, [tuple(extra)])
    return heights, tuple(map(len, requests))


def main():
    _toys()
    first, shape = _sample(1)
    second, other_shape = _sample(2)
    assert first != second and shape != other_shape
    print("Terrain profile checks passed.")


if __name__ == "__main__":
    main()
