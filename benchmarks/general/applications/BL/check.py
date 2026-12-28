"""Independent byte-by-byte checks, including splits inside command headers."""

from random import Random

from workload import cases, merge, scan, special


def _reference(data):
    states = {}
    for prev, current in zip(data, data[1:]):
        if prev == 30 and current >= 128:
            states[current % 64] = current <= 191
    seen = sum(2**i for i in states)
    opened = sum(2**i for i in states if states[i])
    return seen, opened, data[0] if data else -1, data[-1:] == b'\x1e'


def _verify(result, expected):
    assert type(result) is tuple and tuple(map(type, result)) == (int, int, int, bool)
    assert all(n.bit_length() <= 256 for n in result[:3])
    assert len(repr(result)) <= 8192
    assert result == expected, (result, expected)


def _splits(data, positions):
    expected = _reference(data)
    _verify(scan(data), expected)
    for i in positions:
        x, y = data[:i], data[i:]
        _verify(merge(scan(x), scan(y)), expected)
        j = (len(data) - i) // 2
        a, b, c = scan(x), scan(y[:j]), scan(y[j:])
        _verify(merge(merge(a, b), c), expected)
        _verify(merge(a, merge(b, c)), expected)


def _online(snapshots):
    forward, reverse = special(), special()
    saved = []
    for x, y in zip(snapshots, reversed(snapshots)):
        for board, data in ((forward, x), (reverse, y)):
            expected = _reference(data)
            _verify(scan(data), expected)
            result = board.apply(data)
            _verify(result, expected)
            saved.append((result, expected))
    del forward, reverse, board
    for result, expected in saved:
        _verify(result, expected)


def main():
    edge = (b'', b'\x1e', b'\x1e\x80', b'\x1e\x80', b'\x1e\x80\x1e',
            b'\x1e\x80\x1e\xc0', b'\x1e\xc0', b'\x1e\x1e\xff',
            b'\x1e\x7f\x80', b'\xff', b'', b'\x1e\xbf', b'x\x1e\xbf',
            b'\x1e\x80\x1e\xff\x1e\xc0\x1e\xbf')
    _online(edge)
    for data in edge:
        _splits(data, range(len(data) + 1))
    for tag in range(256):
        _splits(bytes((30, tag, 30, 128, 30, tag)), range(7))
    _online((b'', b'\x1e'*131071, b'\x1e'*131071 + b'\x81', b'', bytes(range(256))*512))

    first = cases(1)
    for seed in (1, 2):
        suite = cases(seed)
        assert type(suite) is dict and len(suite) == 1 and suite == cases(seed)
        assert tuple(suite) == tuple(first) and (seed == 1 or suite != first)
        name, snapshots = next(iter(suite.items()))
        assert type(name) is str and 1 <= len(name) <= 60 and name.isascii()
        assert all(c.isalnum() or c in ' -' for c in name)
        assert type(snapshots) is tuple and 4 <= len(snapshots) <= 64
        assert all(type(x) is bytes and len(x) <= 131072 for x in snapshots)
        assert 80000 <= sum(map(len, snapshots)) <= 1600000
        _online(snapshots)
        for data in snapshots[1::8]:
            mid = len(data) // 2
            _splits(data, (0, 1, 31, mid, data.index(b'\x1e', mid) + 1, len(data)))
        rng = Random(seed)
        binary = tuple(bytes(int(rng.random()*256) for _ in range(n))
                       for n in (0, 1, 2, 17, 63, 128, 255))
        _online(binary)
        for data in binary:
            _splits(data, range(len(data) + 1))
            _online(tuple(data[:i] for i in range(len(data) + 1)))
        print(seed, len(snapshots), 'snapshots', sum(map(len, snapshots)), 'bytes')
    print('ok')


if __name__ == '__main__':
    main()
