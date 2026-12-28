"""Standalone differential checks for both range-minimum controls."""

from random import Random

from controls import Basic, Whole


def scan(data, left, right):
    if left == right:
        return None, None
    winner = left
    for index in range(left + 1, right):
        if data[index] < data[winner]:
            winner = index
    return data[winner], winner


def check(data, engines, request):
    expected = tuple(scan(data, left, right) for left, right in request)
    replies = []
    for engine in engines:
        reply = engine.apply(request)
        assert type(reply) is tuple and reply == expected, (engine, request, reply, expected)
        for pair in reply:
            assert type(pair) is tuple
            assert all(item is None or type(item) is int for item in pair)
        replies.append(reply)
    return replies, expected


def boundaries(data):
    engines = Whole(data), Basic(data)
    n = len(data)
    points = [i for i in range(n + 1) if i % 64 in (0, 1, 2, 62, 63) or i == n]
    for left in points:
        check(data, engines, tuple((left, right) for right in points if left <= right))


def main():
    for n in (1, 63, 64, 65, 127, 128, 129, 193, 257):
        boundaries((7,) * n)
        boundaries(tuple(range(n)))
        boundaries(tuple(range(n, 0, -1)))

    # Ties inside and across blocks, with a smaller value just outside each end.
    values = [10**9] * 258
    values[0] = values[-1] = -(10**9)
    for i in (2, 63, 64, 65, 127, 128, 191, 192, 255, 256):
        values[i] = -9
    data = tuple(values)
    boundaries(data)
    engines = Whole(data), Basic(data)
    query = ((1, 257), (64, 257), (65, 192), (64, 128), (1, 257), (258, 258))
    saved, expected = check(data, engines, query)

    for seed in (1, 2):
        rng = Random(seed)
        other = tuple(rng.randrange(-15, 16) for _ in range(1024 + seed))
        peers = Whole(other), Basic(other)
        for _ in range(64):
            request = []
            for _ in range(24):
                left = rng.randrange(len(other) + 1)
                right = rng.randrange(left, len(other) + 1)
                request.append((left, right))
            check(other, peers, tuple(request))
            check(data, engines, ((0, 258), (1, 2), (256, 256)))
        check(other, peers, ())
    check(data, engines, ())
    check(data, engines, query)
    del engines
    assert all(reply == expected for reply in saved)
    print("Whole and Basic passed")


if __name__ == "__main__":
    main()
