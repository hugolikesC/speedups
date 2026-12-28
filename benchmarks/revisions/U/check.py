"""Deterministic functional checks for the fixed-block engine."""

from random import Random

from engine import make


class _Box(tuple):
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("summary comparison")

    __ne__ = __eq__

    def __bool__(self):
        raise AssertionError("summary truth test")


def _pack(payload):
    return _Box((payload,)) if payload else None


def _unpack(value):
    return b"" if value is None else value[0]


def _scan(data):
    assert type(data) is bytes
    return _pack(data.replace(b"\x00", b""))


def _merge(left, right):
    return _pack(_unpack(left) + _unpack(right))


class _Callback:
    __hash__ = None

    def __init__(self, function):
        self.function = function
        self.called = False

    def __call__(self, *args):
        self.called = True
        return self.function(*args)


def _reuse():
    scan = _Callback(_scan)
    merge = _Callback(_merge)
    engine = make(scan, merge)
    a, b, c = (bytes([i]) * 1024 for i in range(3))
    engine.apply(a + b + c)
    scan.called = False
    original = engine.apply(c + a + b + c)
    assert _unpack(original) == c + b + c
    assert not scan.called  # Includes a moved block whose summary is None.
    merge.called = False
    assert _unpack(engine.apply(c + a + b + c)) == c + b + c
    assert not scan.called and not merge.called

    engine = make(scan, merge)
    group = b"!" * 16384
    engine.apply(group)
    for start in (1, 17):
        engine.apply(b"".join(bytes([i]) * 16384 for i in range(start, start + 16)))
        scan.called = merge.called = False
        assert _unpack(engine.apply(group)) == group
        assert not scan.called and not merge.called  # Older hit, then promotion.

    for count in (7, 48):
        seen = []

        def observe(data):
            seen.append(data)
            return _scan(data)

        engine = make(observe, _merge)
        base = b"".join(bytes([i]) * 1024 for i in range(1, count + 1))
        engine.apply(base)
        seen.clear()
        shifted = b"prefix" + base
        assert _unpack(engine.apply(shifted)) == shifted
        assert seen == [b"prefix"]
    del engine
    assert _unpack(original) == c + b + c


def _snapshots(seed):
    rng = Random(seed)
    yield b""
    yield b"\0" * 2048
    yield b"\0" * 2048
    yield bytes(range(256))
    for size in (1, 1023, 1024, 1025, 16383, 16384, 16385, 49153):
        data = rng.randbytes(size)
        yield data
        yield bytes(bytearray(data))
        yield data[1:] + data[:1]
        yield data[:13] + b"\0" + data[13:]
        yield data[:13] + data[14:]
    data = rng.randbytes(53000)
    for _ in range(24):
        start = rng.randrange(len(data) + 1)
        end = start + rng.randrange(3073)
        data = data[:start] + rng.randbytes(rng.randrange(3073)) + data[end:]
        yield data
    # Overflow both generations with distinct blocks and revisit old material.
    large = b"".join(i.to_bytes(2, "little") * 512 for i in range(577))
    yield large
    yield large[::-1]
    yield data
    yield b""


def _differential(seed):
    first = make(_Callback(_scan), _Callback(_merge))
    second = make(lambda data: data[::-1], lambda a, b: b + a)
    saved = []
    for index, data in enumerate(_snapshots(seed)):
        answer = first.apply(data)
        reverse = second.apply(data)
        expected = _scan(data)
        assert (answer is None) == (expected is None)
        assert _unpack(answer) == _unpack(expected)
        assert reverse == data[::-1]
        if index % 5 == 0:
            saved.append((data, answer, reverse))
    del first, second
    for data, answer, reverse in saved:
        assert _unpack(answer) == _unpack(_scan(data))
        assert reverse == data[::-1]


if __name__ == "__main__":
    _reuse()
    for test_seed in (1, 2):
        _differential(test_seed)
    print("ok")
