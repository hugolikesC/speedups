"""Independent run counting and exact checks for the reservation summaries."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def _reference(data):
    head = tail = total = count3 = count7 = 0
    first3 = first7 = -1
    for i, code in enumerate(data):
        if code != 46:
            tail = 0
            continue
        total += 1
        tail += 1
        if head == i:
            head += 1
        if tail >= 3:
            count3 += 1
            if first3 < 0:
                first3 = i - 2
        if tail >= 7:
            count7 += 1
            if first7 < 0:
                first7 = i - 6
    return (len(data), min(6, head), min(6, tail), total,
            (count3, first3), (count7, first7))


def _exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            _exact(a, b)
    else:
        assert type(actual) is int and actual.bit_length() <= 256
        assert actual == expected


def _verify(data, desk, cuts):
    expected = _reference(data)
    _exact(scan(data), expected)
    answer = desk.apply(data)
    _exact(answer, expected)
    assert len(repr(answer)) <= 8192
    for cut in cuts:
        _exact(merge(scan(data[:cut]), scan(data[cut:])), expected)
    for i, j in zip(cuts, cuts[1:]):
        a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
        _exact(merge(merge(a, b), c), expected)
        _exact(merge(a, merge(b, c)), expected)
    return answer, expected


def main():
    desk, second = special(), special()
    saved = []
    earlier = None
    for seed in (1, 2):
        generated = cases(seed)
        assert type(generated) is dict and len(generated) == 1 and generated == cases(seed)
        label, snapshots = next(iter(generated.items()))
        assert type(label) is str and 1 <= len(label) <= 60 and label.isascii()
        assert all(c.isalnum() or c in " -" for c in label)
        assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
        assert all(type(d) is bytes and len(d) <= 131072 for d in snapshots)
        assert 80000 <= sum(map(len, snapshots)) <= 1600000
        if earlier is not None:
            assert label == earlier[0] and snapshots != earlier[1]
        earlier = label, snapshots
        rng = Random(seed)
        for data in snapshots:
            n = len(data)
            cuts = [0, 1, 4, 5, 6, 7, 38, 74, 75, 76, 77, n - 1, n]
            cuts.extend(int(rng.random() * (n + 1)) for _ in range(20))
            saved.append(_verify(data, desk, sorted(cuts)))
            other = bytes(46 if rng.random() < 0.6 else int(rng.random() * 256)
                          for _ in range(151))
            saved.append(_verify(other, second, range(152)))

    for data in (b"", b"1000|........\n", b"...\n....", b"...M....", b"...H....",
                 b"...B....", b"...B....", bytes(range(256)), b"\xff\0.......\x01",
                 b"." * 31, b"....X......Y.....", b""):
        saved.append(_verify(data, desk, range(len(data) + 1)))
    for n in range(10):
        for codes in product((0, 46), repeat=n):
            _verify(bytes(codes), second, range(n + 1))
    saved.append(_verify(b"." * 131072, second, (0, 3, 6, 7, 65535, 131071, 131072)))
    del desk, second
    for answer, expected in saved:
        _exact(answer, expected)
    print("Complete replies, arbitrary splits, associativity and saved answers passed.")


if __name__ == "__main__":
    main()
