"""Check the inventory summaries against direct record-by-record counting."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    def marker(x):
        if x == 0:
            return 1
        return 2 if x == 255 else 0

    def count(offset):
        active = refill = sold_out = 0
        for i in range(offset, len(data) - 1, 2):
            if data[i] != 255:
                active += 1
                if data[i] == 0:
                    if data[i + 1] > 0:
                        refill += 1
                    else:
                        sold_out += 1
        return active, refill, sold_out

    first = marker(data[0]) if data else None
    last = marker(data[-1]) if data else None
    return len(data), first, last, count(0), count(1)


def same(actual, expected):
    assert type(actual) is type(expected) and actual == expected
    if type(actual) is tuple:
        for a, b in zip(actual, expected):
            same(a, b)
    elif type(actual) is int:
        assert actual.bit_length() <= 256
    else:
        assert actual is None


def splits(data, indices):
    expected = reference(data)
    same(scan(data), expected)
    for i in indices:
        same(merge(scan(data[:i]), scan(data[i:])), expected)


def small():
    desk = special()
    for n in range(6):
        for raw in product((0, 39, 255), repeat=n):
            data = bytes(raw)
            expected = reference(data)
            same(desk.apply(data), expected)
            splits(data, range(n + 1))
            for i in range(n + 1):
                for j in range(i, n + 1):
                    a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                    same(merge(merge(a, b), c), expected)
                    same(merge(a, merge(b, c)), expected)

    example = bytes((8, 3, 0, 9, 0, 0, 255, 6, 2))
    same(desk.apply(example), (9, 0, 0, (3, 1, 1), (4, 1, 0)))
    for data in (bytes(range(256)), bytes(reversed(range(256)))):
        splits(data, range(257))
    for data in (b"", b"\xff", b"\0", b"\1\2", b"\3\4", b""):
        same(desk.apply(data), reference(data))


def binary(seed):
    draw = Random(seed).random
    data = bytes(int(draw() * 256) for _ in range(4097))
    desk = special()
    for image in (data, data[:-1], data * 3, data[:1], b"", data[::-1]):
        same(desk.apply(image), reference(image))
        splits(image, (int(draw() * (len(image) + 1)) for _ in range(32)))
    large = (bytes((255, 0, 0, 0, 7, 1, 0, 255)) * 16384)
    for image in (large, large[:-1]):
        same(desk.apply(image), reference(image))
        splits(image, (0, 1, 7, 256, 4095, 65536, 65537, len(image) - 1, len(image)))


def verify(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
    name, frames = next(iter(jobs.items()))
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    assert type(frames) is tuple and 4 <= len(frames) <= 64
    assert all(type(d) is bytes and len(d) <= 131072 for d in frames)
    assert 80000 <= sum(map(len, frames)) <= 1600000
    forward, backward = special(), special()
    saved = []
    for data, other in zip(frames, reversed(frames)):
        expected = reference(data)
        assert len(repr(expected)) <= 8192
        same(scan(data), expected)
        answer = forward.apply(data)
        same(answer, expected)
        same(backward.apply(other), reference(other))
        saved.append((answer, expected))
    assert len({answer[3][0] for answer, _ in saved}) > 1
    del forward, backward
    for answer, expected in saved:
        same(answer, expected)
    for data in (frames[0], frames[-1]):
        splits(data, (0, 1, 2, 63, 64, 511, 1025, len(data) - 1, len(data)))
    return name, frames


def main():
    small()
    for seed in (1, 2):
        binary(seed)
        name, frames = verify(seed)
        if seed == 1:
            earlier = name, frames
        else:
            assert name == earlier[0] and frames != earlier[1]
    print("Inventory, split positions, associations and saved results passed.")


if __name__ == "__main__":
    main()
