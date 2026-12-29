"""Differential and ordering checks for the two-stage mapper."""

from candidate import run


def _compare(prepare, finish, items, known=None):
    expected = tuple(finish(prepare(x)) for x in items)
    if known is not None:
        assert expected == known
    actual = run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want)
        assert got == want


def _forbidden(*args):
    raise AssertionError("unsafe handling of an opaque value")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = _forbidden


class _Opaque(metaclass=_Meta):
    __slots__ = ()
    __eq__ = __ne__ = __hash__ = __bool__ = _forbidden
    __str__ = __repr__ = __int__ = __bytes__ = _forbidden


class _Unhashable(tuple):
    __hash__ = None
    __eq__ = __ne__ = __bool__ = _forbidden


class _Number(int):
    __eq__ = __ne__ = __hash__ = __bool__ = __int__ = _forbidden


class _Word(str):
    __eq__ = __ne__ = __hash__ = __bool__ = __str__ = _forbidden


class _Blob(bytes):
    __eq__ = __ne__ = __hash__ = __bool__ = __bytes__ = _forbidden


def _identity(x):
    return x


def _describe(value):
    kind = type(value)
    if kind is int or kind is str or kind is bytes:
        return value
    if kind is bool:
        return False
    if kind is float:
        return "float"
    if kind is _Word:
        return "word subclass"
    if kind is _Number:
        return "number subclass"
    if kind is _Blob:
        return "bytes subclass"
    return None


def _types():
    cases = (1, True, 1.0, "post", b"post", 0, False, _Word("post"), _Blob(b"post"),
             _Number(1), _Opaque(), _Unhashable((3,)), -1, -2, 2**260, None)
    _compare(_identity, _describe, cases * 20)
    _compare(lambda x: cases[x % len(cases)], _describe, tuple(range(327)))
    _compare(_identity, _describe, ("post",) * 180 + cases + (b"post",) * 90)
    _compare(_identity, _identity, (-1, -2) * 70, (-1, -2) * 70)
    _compare(lambda x: -1 - x % 2, _identity, tuple(range(140)), (-1, -2) * 70)
    opaque = run(lambda x: x % 3, lambda y: _Opaque(), tuple(range(200)))
    assert type(opaque) is tuple and len(opaque) == 200
    assert all(type(value) is _Opaque for value in opaque)


def _ordering():
    # Unique values ensure no calls may be skipped. Include the direct
    # portion of a block as well as its first and last positions.
    for size, target in ((1, 0), (40, 2), (40, 17), (40, 39)):
        for stage in ("prepare", "finish"):
            for error in (KeyError, StopIteration, ValueError):
                events = []

                def visit(where, key):
                    events.append((where, key))
                    if where == stage and key == target:
                        raise error("marker")
                    return key

                try:
                    run(lambda x: visit("prepare", x), lambda y: visit("finish", y),
                        tuple(range(size)))
                except Exception as exc:
                    if error is StopIteration:
                        assert type(exc) is RuntimeError
                    else:
                        assert type(exc) is error and exc.args == ("marker",)
                else:
                    raise AssertionError("lost a callback error")
                expected = [(where, x) for x in range(target) for where in ("prepare", "finish")]
                expected.append(("prepare", target))
                if stage == "finish":
                    expected.append(("finish", target))
                assert events == expected


def _late():
    # All keys are new. A common intermediate appears only near the end.
    seen = []

    def finish(value):
        seen.append(value)
        return None if value == "shared" else value

    raw = tuple(range(168))
    actual = run(lambda x: x if x < 120 else "shared", finish, raw)
    assert actual == raw[:120] + (None,) * 48
    assert seen[:120] == list(raw[:120])
    assert 0 < seen.count("shared") < 48


def check():
    rows = ("01/north-pier", "02/old-dock", "03/north-pier")
    labels = ("North Pier", "Old Dock", "North Pier")
    _compare(lambda row: row.split("/")[1], lambda tag: tag.replace("-", " ").title(),
             rows * 15, labels * 15)
    _compare(_identity, _identity, (), ())
    _compare(_identity, _identity, (None,), (None,))
    _compare(_identity, _identity, tuple(range(5300)))
    _compare(_identity, _identity, ("a", "b", "c") * 1700)

    # The source stays unique. Only the later intermediate values recur.
    fresh = tuple(range(4400))
    _compare(lambda x: x if x < 1800 else str(x % 4), _describe, fresh)
    _compare(lambda x: b"common" if x < 1800 else x, _describe, fresh)
    # Frequent anchors keep both lookups active as new keys accumulate.
    changing = tuple(0 if i % 4 == 0 else i for i in range(11000))
    _compare(lambda x: x if x % 3 else -1, lambda y: y + 5, changing)
    _compare(lambda x: x if x % 3 else -1, lambda y: y - 5, changing)
    _types()
    _ordering()
    _late()


if __name__ == "__main__":
    check()
