"""Differential checks for maintenance event summaries and full polls."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    lines = data.split(b'\n')
    complete = lines[:-1]
    counts = tuple(sum(line.startswith(tag) for line in complete)
                   for tag in (b'NEW\t', b'WRK\t', b'HLD\t', b'FIX\t'))
    return counts, lines[0][:4], lines[-1][:4] if complete else None


def same(actual, expected):
    assert type(actual) is tuple and actual == expected
    counts, head, tail = actual
    assert type(counts) is tuple and len(counts) == 4
    assert all(type(x) is int and 0 <= x < 2**256 for x in counts)
    assert type(head) is bytes and (tail is None or type(tail) is bytes)
    assert len(repr(actual)) <= 8192


def splits(data, cuts):
    expected = reference(data)
    same(scan(data), expected)
    cuts = sorted(set(cuts) | {0, len(data)})
    for i in cuts:
        same(merge(scan(data[:i]), scan(data[i:])), expected)
    for i, j in zip(cuts, cuts[1:]):
        a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
        same(merge(merge(a, b), c), expected)
        same(merge(a, merge(b, c)), expected)


def online(stream):
    first, second = special(), special()
    saved = []
    for x, y in zip(stream, reversed(stream)):
        for engine, data in ((first, x), (second, y)):
            expected = reference(data)
            same(scan(data), expected)
            actual = engine.apply(data)
            same(actual, expected)
            saved.append((actual, expected))
    del engine, first, second
    for actual, expected in saved:
        same(actual, expected)


def edges():
    items = (b'', b'\n', b'\n\n', b'N', b'NE', b'NEW\t', b'NEW\t\n',
             b'NEW\t\nWRK\t', b'NEW\t\nWRK\txyz\n', b'HLD\t\nWRK\txyz\n',
             b'xNEW\tignore\nFIX\r\n', b'NEW\t\x00\xff\r\n\nHLD\t\nFIX\tmore',
             b'\nWRK\tA\nNEW\tB\nFIX\tC\nHLD\tD\n', bytes(range(256)), b'')
    for data in items:
        splits(data, range(len(data) + 1))
    online(items)
    limit = b'FIX\t' + b'x' * 131067 + b'\n'
    online((limit[:-1], limit, b'', limit, limit))
    splits(limit, (1, 3, 4, 4095, 65537, 131071))


def main():
    edges()
    previous = None
    for seed in (1, 2):
        rng = Random(seed)
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        name, stream = next(iter(data.items()))
        assert 1 <= len(name) <= 60 and name.isascii()
        assert all(c.isalnum() or c in ' -' for c in name)
        assert type(stream) is tuple and 4 <= len(stream) <= 64
        assert all(type(x) is bytes and len(x) <= 131072 for x in stream)
        total = sum(map(len, stream))
        assert 80000 <= total <= 1600000 and b'' in stream
        if previous is not None:
            assert name in previous and previous[name] != stream
        previous = data
        online(stream)
        peak = max(stream, key=len)
        splits(peak, range(3, len(peak), 997))
        for _ in range(32):
            raw = bytes(int(256 * rng.random()) for _ in range(89))
            mixed = raw[:30] + b'\nNEW\t' + raw[30:60] + b'\nFIX\t' + raw[60:]
            splits(mixed, range(len(mixed) + 1))
        repeats = sum(a == b for a, b in zip(stream, stream[1:]))
        print(seed, len(stream), 'polls,', total, 'bytes,', repeats, 'unchanged')
    print('All maintenance checks passed.')


if __name__ == '__main__':
    main()
