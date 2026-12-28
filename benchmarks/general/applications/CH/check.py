"""Independent row ranks, boundary checks and online snapshot replay."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def _reference(data):
    lines = data.split(b"\n")[:-1]
    ranks = [i for i, line in enumerate(lines) if line.endswith(b"!")]
    p = len(ranks)
    # Under a stable priority-first partition the new ranks are 0 through p-1.
    return len(lines) - p, p, sum(ranks) - p * (p - 1) // 2, data[:1], data[-1:]


def _equal(result, want):
    assert type(result) is tuple and result == want
    assert tuple(map(type, result)) == (int, int, int, bytes, bytes)
    assert all(x.bit_length() <= 256 for x in result[:3])
    assert len(repr(result)) <= 8192


def _cuts(data, cuts, engine):
    want = _reference(data)
    _equal(scan(data), want)
    got = engine.apply(data)
    _equal(got, want)
    for k in cuts:
        _equal(merge(scan(data[:k]), scan(data[k:])), want)
    return got, want


def main():
    engine, other = special(), special()
    saved = []
    for n in range(6):
        for digits in product((0, 10, 33, 255), repeat=n):
            data = bytes(digits)
            _, want = _cuts(data, range(n + 1), engine)
            if n <= 4:
                for i in range(n + 1):
                    for j in range(i, n + 1):
                        a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                        _equal(merge(merge(a, b), c), want)
                        _equal(merge(a, merge(b, c)), want)

    example = b"A.\nB!\nC.\nD!\n"
    _equal(scan(example), (2, 2, 3, b"A", b"\n"))
    full = b"\n" * 65536 + b"!\n" * 32768
    saved.append(_cuts(full, (0, 65535, 65537, 131071, 131072), other))
    assert saved[-1][0][2] == 2**31
    previous = None
    for seed in (1, 2):
        rng = Random(seed)
        raw = bytes(range(256)) + bytes(int(rng.random() * 256) for _ in range(512))
        raw += b"!\n!\r\n\x00!\nunfinished!"
        saved.append(_cuts(raw, range(len(raw) + 1), other))

        generated = cases(seed)
        assert type(generated) is dict and len(generated) == 1
        assert generated == cases(seed)
        name, snapshots = next(iter(generated.items()))
        assert type(name) is str and name.isascii() and 0 < len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
        assert all(type(s) is bytes and len(s) <= 131072 for s in snapshots)
        size = sum(map(len, snapshots))
        assert 80000 <= size <= 1600000
        if previous:
            assert previous[0] == name and previous[1] != snapshots
        previous = name, snapshots
        for s in snapshots:
            cuts = (0, 1, len(s) // 2, s.find(b"!\n") + 1, len(s) - 1, len(s))
            saved.append(_cuts(s, cuts, engine))
            summary = scan(b"")
            for start in range(0, len(s), 137):
                summary = merge(summary, scan(s[start:start + 137]))
            _equal(summary, saved[-1][1])
            _equal(other.apply(example), _reference(example))
        print(seed, len(snapshots), size)

    del engine, other
    for got, want in saved:
        _equal(got, want)
    print("All checks passed.")


if __name__ == "__main__":
    main()
