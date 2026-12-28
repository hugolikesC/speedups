"""Check full answers, callback order and the boundary for safe grouping."""

import candidate


def _render(x):
    if x % 4 == 0:
        return None
    if x % 4 == 1:
        return False
    if x % 4 == 2:
        return x * 3
    return (x,)


def _same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want


def _eligible(items, function):
    seen = []

    def traced(value):
        seen.append(value)
        return function(value)

    expected = tuple(function(x) for x in items)
    _same(candidate.run(traced, items), expected)
    # Calls form a subsequence of real positions. No distinct input may be
    # skipped, and their first evaluations follow the original order.
    remaining = iter(items)
    assert all(value in remaining for value in seen)
    assert tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(items))


def _forbidden(*args):
    raise AssertionError("an unsupported input or its type was inspected")


class _Meta(type):
    __hash__ = __eq__ = __ne__ = _forbidden


class _Opaque(metaclass=_Meta):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = __bool__ = _forbidden


class _Count(int):
    __hash__ = __eq__ = __ne__ = _forbidden


class _Text(str):
    __hash__ = __eq__ = __ne__ = _forbidden


class _Bytes(bytes):
    __hash__ = __eq__ = __ne__ = _forbidden


def _unsupported(items):
    seen = []

    def visit(value):
        seen.append(value)
        return False

    _same(candidate.run(visit, items), (False,) * len(items))
    assert len(seen) == len(items)
    assert all(a is b for a, b in zip(seen, items))


def _errors():
    # Exercise the direct path, one value, fresh blocks and a missing key
    # after an already cached prefix. KeyError from the callback must escape.
    cases = ((0, -1, 2), (-1,) * 40, tuple(range(127)) + (-1,),
             (0, -1, 1) * 40, (0, 1) * 300 + (-1,) + (1,) * 170,
             (False, 0, -1) * 16)
    for items in cases:
        for error in (StopIteration, KeyError, ValueError):
            def fail(x):
                if x == -1:
                    raise error("marker")
                return x

            try:
                candidate.run(fail, items)
            except Exception as exc:
                if error is StopIteration:
                    assert type(exc) is RuntimeError
                else:
                    assert type(exc) is error and exc.args == ("marker",)
            else:
                raise AssertionError("a callback failure disappeared")


def check():
    _same(candidate.run(_render, ()), ())
    _same(candidate.run(_render, (0, 1, 2, -1, 2, 0)), (None, False, 6, (-1,), 6, None))
    _eligible((1,), _render)
    _eligible((0,) * 9000, _render)
    _eligible((-1, -2, 2**290, -(2**290)) * 160, _render)
    cold = tuple(range(100, 4709))
    hot = tuple(i % 19 - 11 for i in range(5150))
    _eligible(cold + hot, _render)
    _eligible(hot + cold, _render)
    _eligible(tuple(0 if i % 256 == 0 else i // 2 for i in range(10501)), _render)

    labels = tuple(f"Quai {i}" for i in range(1024))
    wide = ("Étage " + "A" * 450, "Hall " + "B" * 511) * 640
    _eligible(labels + wide + labels[::-1], str.upper)
    _eligible(tuple(x.encode("utf-8") for x in wide + labels), bytes.lower)
    _eligible(tuple(range(512)) * 6, _render)
    repeated = tuple(f"Hall {i % 512}" for i in range(1024 + 93))
    _eligible(repeated, str.upper)
    _eligible(repeated[:-1] + ("Platform",), str.upper)
    for value in (True, 1.0, {}, [], _Opaque(), _Count(1), _Text("a"), _Bytes(b"a")):
        _unsupported((1,) * 1024 + (value,))
    _unsupported((_Opaque(),) * 80)
    _unsupported((True, False) * 30)
    _unsupported((0.0, -0.0) * 30)
    _unsupported((b"a",) * 512 + ("a",))
    _unsupported(("a",) * 512 + (_Text("a"),))
    _unsupported((b"a",) * 512 + (_Bytes(b"a"),))
    _errors()

    same = (1, 2, 3) * 160
    _same(candidate.run(lambda x: x + 1, same), (2, 3, 4) * 160)
    _same(candidate.run(lambda x: x - 1, same), (0, 1, 2) * 160)


if __name__ == "__main__":
    check()
