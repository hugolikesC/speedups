"""Run python3 -B check.py on CPython 3.10 or later."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    counts = [0] * 6
    for i in range(len(data) - 3):
        if data[i] == 91 and data[i + 3] == 93:
            team = b"HA".find(data[i + 1])
            action = b"KEC".find(data[i + 2])
            if team >= 0 and action >= 0:
                counts[3 * team + action] += 1
    return tuple(counts), data[:3], data[-3:]


def exact(answer, wanted):
    assert type(answer) is tuple and answer == wanted
    counts, head, tail = answer
    assert type(counts) is tuple and len(counts) == 6
    assert all(type(n) is int and n.bit_length() <= 256 for n in counts)
    assert type(head) is type(tail) is bytes and len(repr(answer)) <= 8192


def splits(data, draw):
    want = reference(data)
    exact(scan(data), want)
    n = len(data)
    if n <= 300:
        cuts = range(n + 1)
    else:
        i = data.rfind(b"[")
        cuts = [0, n, n - 1, i, i + 1, i + 2, i + 3, int(draw() * n)]
    for pos in cuts:
        a, b = scan(data[:pos]), scan(data[pos:])
        exact(merge(a, b), want)
        mid = int(draw() * (pos + 1))
        x, y = scan(data[:mid]), scan(data[mid:pos])
        exact(merge(merge(x, y), b), want)
        exact(merge(x, merge(y, b)), want)


def replay(stream):
    forward, reverse = special(), special()
    saved = []
    for first, last in zip(stream, reversed(stream)):
        a, b = forward.apply(first), reverse.apply(last)
        expected_a, expected_b = reference(first), reference(last)
        exact(a, expected_a)
        exact(b, expected_b)
        saved.extend(((a, expected_a), (b, expected_b)))
    del forward, reverse
    for answer, expected in saved:
        exact(answer, expected)


def main():
    previous = {}
    for seed in (1, 2):
        draw = Random(seed).random
        job = cases(seed)
        assert type(job) is dict and len(job) == 1 and job == cases(seed)
        name, = job
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        stream = job[name]
        if previous:
            assert name in previous and stream != previous[name]
        previous = job
        assert type(stream) is tuple and 4 <= len(stream) <= 64
        assert all(type(d) is bytes and len(d) <= 131072 for d in stream)
        total = sum(map(len, stream))
        assert 80000 <= total <= 1600000
        adjacent = tuple(zip(stream, stream[1:]))
        repeats = sum(a == b for a, b in adjacent)
        assert repeats > len(adjacent) // 2
        assert any(a != b and len(a) == len(b) for a, b in adjacent)
        assert any(b.startswith(a) and b[len(a):] == b"]\n" for a, b in adjacent)
        replay(stream)
        for data in stream:
            splits(data, draw)

        tags = b"[HK][HE][HC][AK][AE][AC]"
        tiny = [b"", b"", b"[", b"[]", b"\x00[HK]\xff[HK]", b"[hk][AX][[AC]"]
        tiny.extend(tags[:k] for k in range(len(tags) + 1))
        tiny.extend((tags, tags[1:], tags[:-1], b"", bytes(range(256))))
        for n in range(32):
            raw = bytes(int(draw() * 256) for _ in range(2 * n))
            tiny.append(raw[:n] + tags + raw[n:])
        for data in tiny:
            splits(data, draw)
        replay(tiny)
        print("PASS seed", seed, len(stream), "polls", total, "bytes", repeats, "repeats")


if __name__ == "__main__":
    main()
