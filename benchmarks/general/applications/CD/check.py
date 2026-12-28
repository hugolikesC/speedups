"""Independent byte-by-byte reference and checks for arbitrary fragment cuts."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    counts = [0] * 18
    strokes = [0] * 18
    for i, value in enumerate(data):
        if value:
            counts[i % 18] += 1
            strokes[i % 18] += value
    return len(data), tuple(zip(counts, strokes))


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == 2
    length, totals = actual
    assert type(length) is int and type(totals) is tuple and len(totals) == 18
    for pair in totals:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(i) is int and i.bit_length() <= 256 for i in pair)
    assert len(repr(actual)) <= 8192 and actual == expected


def fragments():
    reader = special()
    samples = (b'', b'\x00', b'\xff', bytes(17), bytes(18),
               b'\x03' + bytes(17) + b'\x05', bytes(range(256)))
    for data in samples:
        expected = reference(data)
        same(reader.apply(data), expected)
        same(scan(data), expected)
        for cut in range(len(data) + 1):
            left, right = data[:cut], data[cut:]
            a, b = scan(left), scan(right)
            same(a, reference(left))
            same(b, reference(right))
            same(merge(a, b), expected)

    for seed in (1, 2):
        rng = Random(seed)
        data = bytes(int(rng.random() * 256) for _ in range(103))
        expected = reference(data)
        for start in range(18):
            for width in range(18):
                end = start + width
                a, b, c = scan(data[:start]), scan(data[start:end]), scan(data[end:])
                same(merge(merge(a, b), c), expected)
                same(merge(a, merge(b, c)), expected)
                same(reader.apply(data[start:end]), reference(data[start:end]))

    data = bytes(range(256)) * 512
    expected = reference(data)
    same(scan(data), expected)
    same(reader.apply(data), expected)
    for cut in (0, 7, 18, 253, 65537, 131071, len(data)):
        same(merge(scan(data[:cut]), scan(data[cut:])), expected)


def snapshots():
    previous = None
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        name, data = next(iter(jobs.items()))
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in ' -' for c in name)
        assert type(data) is tuple and 4 <= len(data) <= 64
        assert all(type(s) is bytes and len(s) <= 131072 for s in data)
        assert 80000 <= sum(map(len, data)) <= 1600000
        if previous is not None:
            assert name == previous[0] and data != previous[1]
        previous = name, data

        first, other = special(), special()
        expected = tuple(map(reference, data))
        for i, current in enumerate(data):
            result = first.apply(current)
            same(result, expected[i])
            saved.append((result, expected[i]))
            same(scan(current), expected[i])
            same(other.apply(data[-1 - i]), expected[-1 - i])
            same(first.apply(current), expected[i])
            cut = (37 * i + 5) % len(current)
            same(merge(scan(current[:cut]), scan(current[cut:])), expected[i])
            assert sum(n for n, _ in result[1]) == (i + 1) * 48
        del first, other
    for answer, expected in saved:
        same(answer, expected)


if __name__ == '__main__':
    fragments()
    snapshots()
    print('All checks passed')
