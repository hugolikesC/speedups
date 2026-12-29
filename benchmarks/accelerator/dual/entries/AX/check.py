"""Independent equivalence, order and type checks for the two-stage map."""

import candidate


def _same(a, b):
    assert type(a) is type(b)
    if type(b) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            _same(x, y)
    else:
        assert a == b


def _check(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    result = candidate.run(prepare, finish, items)
    _same(result, expected)


def _identity(x):
    return x


def _deny(*args):
    raise AssertionError("unexpected operation on an opaque value")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = _deny


class _Opaque(metaclass=_Meta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __str__ = __bool__ = __repr__ = _deny


class _Text(str):
    __eq__ = __ne__ = __hash__ = __str__ = __bool__ = _deny


class _Number(int):
    __eq__ = __ne__ = __hash__ = __int__ = __bool__ = _deny


class _Blob(bytes):
    __eq__ = __ne__ = __hash__ = __bytes__ = __bool__ = _deny


class _OnlyCallable:
    __getattribute__ = __eq__ = __hash__ = _deny

    def __call__(self, x):
        return x


def _describe(x):
    kind = type(x)
    if kind is float:
        return ("float", x.hex())
    if kind is str or kind is bytes or kind is int or kind is bool:
        return x
    if kind is _Text:
        return "text subclass"
    if kind is _Number:
        return "number subclass"
    if kind is _Blob:
        return "bytes subclass"
    return None


def _types():
    odd = (_Opaque(), _Number(1), _Text("a"), _Blob(b"a"), None,
           False, True, 1.0, 0.0, -0.0, (_Opaque(),))
    calls = []

    def first(x):
        calls.append("prepare")
        return x

    def second(x):
        calls.append("finish")
        return _describe(x)

    rows = odd * 90
    _same(candidate.run(first, second, rows), tuple(map(_describe, rows)))
    assert calls == ["prepare", "finish"] * len(rows)

    plain = ("a", b"a", 1, 0, "b", b"b", -1, -2)
    mixture = plain + odd + plain[::-1]
    _check(_identity, _describe, mixture * 90)
    _check(lambda i: mixture[i % len(mixture)], _describe, tuple(range(1700)))
    # Exercise changes of eligible type at group boundaries.
    blocks = ("a",) * 256 + (b"a",) * 256 + (1,) * 256 + mixture * 15
    _check(_identity, _describe, blocks)
    _check(blocks.__getitem__, _describe, tuple(range(len(blocks))))
    _same(candidate.run(_OnlyCallable(), _OnlyCallable(), plain * 90), plain * 90)
    # The final values can themselves be unhashable and opaque.
    result = candidate.run(_identity, lambda x: _Opaque(), plain * 60)
    assert type(result) is tuple and len(result) == len(plain) * 60
    assert all(type(x) is _Opaque for x in result)


def _traffic():
    def render(x):
        if x == -1:
            return None
        if x == -2:
            return False
        return x * 3

    assert hash(-1) == hash(-2)
    _check(_identity, render, (-1, -2, 0) * 430)
    _check(lambda x: -(x % 3), render, tuple(range(1700)))
    _check(_identity, render, tuple(range(9800)))
    _check(_identity, render, tuple(x // 2 for x in range(10800)))
    _check(lambda x: x // 2, render, tuple(range(10800)))

    # Neither the source nor the prepared data has any early repetition.
    rows = tuple(range(4600))
    calls = []

    def project(x):
        calls.append(("p", x))
        return x if x < 3800 else -(x % 37)

    def finish(x):
        calls.append(("f", x))
        return render(x)

    expected = tuple(render(x if x < 3800 else -(x % 37)) for x in rows)
    for _ in range(2):
        calls.clear()
        _same(candidate.run(project, finish, rows), expected)
        assert tuple(x for stage, x in calls if stage == "p") == rows
        assert len(calls) < 2 * len(rows)
        for index, (stage, value) in enumerate(calls):
            if stage == "f":
                previous, raw = calls[index - 1]
                assert previous == "p" and value == (raw if raw < 3800 else -(raw % 37))
    _check(_identity, render, rows + (-2, -1, 0) * 150 + rows[::-1])
    _check(lambda x: x % 9, render, tuple(range(7)) * 160 + rows)
    # Fresh headers can hide repeated groups if every probe aligns with a header.
    for width in (107, 120, 128, 177):
        bands = tuple(i if i % width < 20 else -1 - i % 5 for i in rows)
        _check(bands.__getitem__, render, rows)
    for n in (30, 31, 32, 33, 64, 65, 127, 128, 129):
        _check(lambda x: x // 3, render, rows[:n])


def _failures():
    # Direct, sampled, quiet tail, source-only, intermediate-only and both.
    for prefix, project, tail in (
        ((1, 2), _identity, ()),
        ((0,), _identity, (-2,) * 300),
        (tuple(range(68)), _identity, (-2,) * 300),
        ((1, 2) * 34, _identity, (-2,) * 300),
        (tuple(range(68)), lambda x: x % 2, (-2,) * 300),
        (tuple(range(4)) * 17, lambda x: x % 2, (-2,) * 300),
    ):
        for stage in ("p", "f"):
            for error in (KeyError("marker"), StopIteration("marker"), ValueError("marker")):
                calls = []

                def first(x):
                    calls.append(("p", x))
                    if x == -1 and stage == "p":
                        raise error
                    return -1 if x == -1 else project(x)

                def second(y):
                    calls.append(("f", y))
                    if y == -1 and stage == "f":
                        raise error
                    return y

                try:
                    candidate.run(first, second, prefix + (-1,) + tail)
                except RuntimeError:
                    assert type(error) is StopIteration
                except (KeyError, ValueError) as caught:
                    assert caught is error
                else:
                    raise AssertionError("lost a callback exception")
                assert calls[-1] == (stage, -1)
                assert calls.count(("p", -1)) == 1
                assert ("p", -2) not in calls


def main():
    def zone(code):
        return code.partition("/")[0].lower()

    def heading(value):
        return value.capitalize() + " aisle"

    labels = ("NORTH/2", "East/9", "North/4")
    _same(candidate.run(zone, heading, labels), ("North aisle", "East aisle", "North aisle"))
    _same(candidate.run(zone, heading, ()), ())
    _same(candidate.run(zone, heading, ("EAST/7",)), ("East aisle",))
    _types()
    _traffic()
    _failures()


if __name__ == "__main__":
    main()
