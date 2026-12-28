"""Standalone differential and exact-reuse checks."""

from random import Random

from engine import make


class _Box(tuple):
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError('compared summaries')

    def __bool__(self):
        raise AssertionError('tested a summary for truth')


class _Scan:
    __hash__ = None

    def __call__(self, data):
        return _Box((data,)) if data else None


def _read(value):
    return b'' if value is None else value[0]


class _Merge:
    __hash__ = None

    def __call__(self, a, b):
        return _Scan()(_read(a) + _read(b))


def _parity(data):
    return True if len(data) % 2 else None


def _xor(a, b):
    return True if a is not b else None


def _verify(documents):
    scan = _Scan()
    first = make(scan, _Merge())
    second = make(_parity, _xor)
    saved = []
    for data in documents:
        other = data[1:]
        answer = first.apply(bytes(bytearray(data)))
        parity = second.apply(other)
        assert _read(answer) == _read(scan(data))
        assert parity is _parity(other)
        saved.append((data, answer, parity))
    del first, second
    for data, answer, parity in saved:
        assert _read(answer) == data
        assert parity is _parity(data[1:])


def _examples():
    yield from (b'', b'', b'\x00', b'\xff', bytes(range(256)), b'')
    for size in (512, 6144):
        for n in (size - 1, size, size + 1, 2 * size + 1):
            data = (b'ab' * n)[:n]
            yield data
            yield data
            yield data[1:] + b'a'
            yield data[:1] + b'\x00' + data[1:]
            yield data[:-1] + b'!'
            yield data[::-1]
    run = bytes(range(256)) * 48
    yield run * 4
    yield run
    yield run * 3
    yield b'X' + run[37:] + run + b'Y' + run[:37]
    yield b'\x00' * (len(run) * 3)
    yield b''
    for n in range(128):
        yield run + bytes(range(n))


def _revisions(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def raw(n):
        return bytes(pick(256) for _ in range(n))

    for _ in range(8):
        data = raw(24000 + pick(20000))
        yield data
        a = pick(8000)
        b = len(data) - pick(8000)
        data = data[:a] + raw(1) + data[a + 1:b] + raw(11) + data[b:]
        yield data
        data = data[:a] + raw(8192 + pick(8192)) + data[a:]
        yield data
        data = data[:a] + data[b:] + data[a:b]
        yield data
        data = data[:a] + data[a + 12000:]
        yield data
        data = raw(17) + data[3:-3] + raw(7)
        yield data
        yield data
        yield data[::-1]


def _reuse():
    # No scan should touch the unique interior run in the second snapshot.
    for size, before, after in ((512, 1, 4), (512, 1, 9),
                                (512, 12, 1), (6144, 1, 7)):
        seen = []

        def scan(data):
            seen.append(data)
            return data

        engine = make(scan, bytes.__add__)
        marker = b'\xff' * size
        old = b'A' * (size * before) + marker + b'B' * size
        new = b'C' * (size * after) + marker + b'D' * size
        assert engine.apply(old) == old
        seen.clear()
        assert engine.apply(new) == new
        assert all(b'\xff' not in part for part in seen)


def main():
    _verify(_examples())
    _reuse()
    for seed in (1, 2):
        _verify(_revisions(seed))
    print('ok')


if __name__ == '__main__':
    main()
