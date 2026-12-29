"""Synthetic checks for type separation, resolution order and failure paths."""

from candidate import run


def same(a, b):
    assert type(a) is type(b)
    if type(a) is tuple:
        assert len(a) == len(b)
        for left, right in zip(a, b):
            same(left, right)
    else:
        assert a == b


def check_map(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    same(run(prepare, finish, items), expected)


def label(x):
    return "Tray " + str(x + 1)


def ordinary():
    records = (16, 7, 0, 8, 17, 15)
    expected = ("Tray 3", "Tray 1", "Tray 1", "Tray 2", "Tray 3", "Tray 2")
    same(run(lambda x: x // 8, label, records), expected)
    same(run(lambda x: x // 8, label, records * 80), expected * 80)
    same(run(reject, reject, ()), ())
    same(run(abs, lambda x: False, (-1,)), (False,))
    check_map(lambda x: x - (1 << 190), lambda x: x * 5, tuple(range(9100)))
    check_map(abs, label, (-5, 2, 5, -2) * 2300)

    # Distinct input IDs, five intermediate values, fresh tables on both calls.
    prepared, finished = [], []

    def prepare(x):
        prepared.append(x)
        return x % 5

    def finish(x):
        finished.append(x)
        return label(x)

    ids = tuple(range(2600))
    for _ in range(2):
        same(run(prepare, finish, ids), tuple(label(i % 5) for i in ids))
        assert prepared == list(ids) and finished == [0, 1, 2, 3, 4]
        prepared.clear()
        finished.clear()


def reject(*args):
    raise AssertionError("unexpected operation")


class StrictType(type):
    __hash__ = __eq__ = __ne__ = reject


class Opaque(metaclass=StrictType):
    __hash__ = None
    __eq__ = __ne__ = __repr__ = __str__ = __bool__ = __iter__ = reject


class Number(int, metaclass=StrictType):
    __hash__ = __eq__ = __ne__ = __bool__ = __int__ = reject


class Text(str, metaclass=StrictType):
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = reject


class Data(bytes, metaclass=StrictType):
    __hash__ = __eq__ = __ne__ = __bool__ = __bytes__ = reject


def tag(x):
    if type(x) is int:
        return (1, x)
    if type(x) is str:
        return (2, x)
    if type(x) is bytes:
        return (3, x)
    if type(x) is bool:
        return x
    return None


def mixed():
    unsafe = (True, False, 1.0, None, Opaque(), Number(1), Text("x"), Data(b"x"))
    # The two negative integers collide. Text and bytes can share a hash too.
    keys = (-1, -2, 0, 1, b"x", "x", b"", "", 1 << 230)
    values = (b"x",) * 32 + (keys + unsafe) * 90
    check_map(lambda x: x, tag, values)
    check_map(lambda i: values[i], tag, tuple(range(len(values))))
    check_map(lambda x: x, tag, keys * 500)
    check_map(lambda x: x, lambda x: (None, False, 0)[x % 3], (1, 2, 0) * 400)

    calls = []

    def observe(x):
        calls.append(type(x))
        return x

    both = unsafe * 80
    result = run(observe, observe, both)
    assert type(result) is tuple and len(result) == len(both)
    assert len(calls) == 2 * len(both)
    for i, x in enumerate(both):
        assert calls[2 * i] is calls[2 * i + 1] is type(result[i]) is type(x)
    opaque_results = run(abs, lambda x: Opaque(), (1, -1, 2, -2) * 64)
    assert all(type(x) is Opaque for x in opaque_results)

    # Repeated anchors keep both tables active across multiple capacity resets.
    def vary(i):
        if i % 16 == 1:
            return 0
        if i % 3 == 1:
            return str(i)
        if i % 3 == 2:
            return str(i).encode("ascii")
        return i

    check_map(vary, tag, tuple(i if i % 16 else 0 for i in range(12300)))


def errors():
    for error_type in (KeyError, StopIteration, ValueError):
        for stage in (0, 1):
            for count, at in ((1, 0), (32, 3), (1200, 24), (1100, 1023),
                              (1100, 1024), (1100, 1048), (1100, 1099)):
                events = []
                error = error_type("failure")

                def step(which, x):
                    events.append((which, x))
                    if which == stage and x == at:
                        raise error
                    return x

                try:
                    run(lambda x: step(0, x), lambda x: step(1, x), tuple(range(count)))
                except Exception as exc:
                    if error_type is StopIteration:
                        assert type(exc) is RuntimeError
                    else:
                        assert exc is error
                else:
                    raise AssertionError("callback error was lost")
                assert events == [(s, x) for x in range(at + 1) for s in (0, 1)
                                  if x != at or s <= stage]

        # Both tables have hits before the failing lookup.
        seen = []

        def finish(v):
            seen.append(v)
            if v == 2:
                raise error_type("failure")
            return v

        try:
            run(lambda x: x // 2, finish, (0, 0, 1) * 20 + (5, 9))
        except Exception as exc:
            assert type(exc) is (RuntimeError if error_type is StopIteration else error_type)
            assert seen == [0, 2]
        else:
            raise AssertionError("failure hidden by reuse")


if __name__ == "__main__":
    ordinary()
    mixed()
    errors()
