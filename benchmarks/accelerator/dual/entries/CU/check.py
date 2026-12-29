"""Ordered pipeline checks, including both reuse levels and direct evaluation."""

from sys import hash_info

from candidate import run


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b


def examples():
    def collection(path):
        return path.partition(b"/")[0]

    def heading(slug):
        return slug.replace(b"-", b" ").title()

    items = (b"print-room/inks", b"print-room/paper", b"wood-shop/stools")
    same(run(collection, heading, items), (b"Print Room", b"Print Room", b"Wood Shop"))
    same(run(collection, heading, ()), ())
    same(run(collection, heading, items[:1]), (b"Print Room",))
    for n in (2, 31, 32, 33, 63, 127, 128, 129, 255, 256, 257, 385, 1017, 4097):
        values = tuple((i * i + 7) % 37 for i in range(n))
        same(run(abs, str, values), tuple(map(str, values)))


def reuse():
    calls = []

    def prepare(x):
        calls.append(("prepare", x))
        return x % 7

    def finish(x):
        calls.append(("finish", x))
        return (None, False, 0, True, 1, "", b"")[x]

    unique = tuple(range(12000))
    expected = tuple(finish(i % 7) for i in unique)
    calls.clear()
    same(run(prepare, finish, unique), expected)
    assert [x for stage, x in calls if stage == "prepare"] == list(unique)
    assert [x for stage, x in calls if stage == "finish"] == list(range(7))
    calls.clear()
    repeated = tuple(i % 7 for i in unique)
    same(run(prepare, finish, repeated), expected)
    assert calls == [(stage, i) for i in range(7) for stage in ("prepare", "finish")]

    # A different finish on the same keys must see a fresh job.
    same(run(prepare, str, repeated), tuple(map(str, repeated)))
    for stream in (unique, unique + repeated, repeated + unique, unique[::-1] + repeated):
        same(run(abs, str, stream), tuple(map(str, stream)))

    # Interleave a popular key with new keys to exercise bounded table resets.
    changing = tuple(i if i % 2 else -1 for i in range(20000))
    same(run(int, str, changing), tuple(map(str, changing)))
    p = hash_info.modulus
    collisions = (-1, -2, 0, p, 2 * p, -p, 3 * p, p + 1, 1) * 600
    same(run(int, str, collisions), tuple(map(str, collisions)))
    same(run(lambda x: collisions[x], str, tuple(range(len(collisions)))),
         tuple(map(str, collisions)))


def forbidden(*args):
    raise AssertionError("unexpected operation on a value or callback")


class Meta(type):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


class Opaque(metaclass=Meta):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden
    __str__ = __repr__ = __iter__ = __getattribute__ = forbidden


class Number(int, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __int__ = forbidden


class Text(str, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __str__ = forbidden


class Binary(bytes, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __bytes__ = forbidden


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = forbidden


class Identity:
    __getattribute__ = forbidden

    def __call__(self, x):
        return x


def mixed():
    plain = (1, True, 1.0, "1", b"1", 0, False, 0.0, "", b"", None) * 340
    same(run(Identity(), Identity(), plain), plain)
    same(run(lambda i: plain[i], Identity(), tuple(range(len(plain)))), plain)
    bad = (Opaque(), Number(1), Text("1"), Binary(b"1"), Unhashable(), (Unhashable(),))
    events = []

    def echo1(x):
        events.append(1)
        return x

    def echo2(x):
        events.append(2)
        return x

    unsupported = (bad + (True, 1.0, None)) * 300
    result = run(echo1, echo2, unsupported)
    assert events == [1, 2] * len(unsupported)
    assert all(a is b for a, b in zip(result, unsupported))
    # Introduce an unsafe or different type after the raw cache is already hot.
    mixed_items = (1,) * 200 + (bad + (b"1", "1", 1, True)) * 240
    result = run(Identity(), Identity(), mixed_items)
    assert len(result) == len(mixed_items)
    assert all(type(a) is type(b) for a, b in zip(result, mixed_items))
    opaque_rows = run(Identity(), lambda x: Opaque(), (1, 2) * 1024)
    assert all(type(x) is Opaque for x in opaque_rows)


def errors():
    # Each case supplies the exact sequence of new inputs before the failure.
    cases = (
        ((0, 1, 2), (0, 1)),
        (tuple(range(512)), tuple(range(16))),
        (tuple(range(512)), tuple(range(99))),
        ((0, 1) * 100 + (2, 3) + (4,) * 400, (0, 1, 2)),
    )
    for items, visited in cases:
        for stage in ("prepare", "finish"):
            for exception in (KeyError, StopIteration, ValueError, StopAsyncIteration):
                failure = exception("broken")
                trace = []

                def prepare(x):
                    trace.append(("prepare", x))
                    if stage == "prepare" and x == visited[-1]:
                        raise failure
                    return x + 10

                def finish(y):
                    trace.append(("finish", y))
                    if stage == "finish" and y == visited[-1] + 10:
                        raise failure
                    return y

                try:
                    run(prepare, finish, items)
                except Exception as exc:
                    if exception is StopIteration:
                        assert type(exc) is RuntimeError
                    else:
                        assert exc is failure
                else:
                    raise AssertionError("missing failure")
                expected = [step for i in visited for step in (("prepare", i), ("finish", i + 10))]
                if stage == "prepare":
                    expected.pop()
                assert trace == expected


def intermediate_errors():
    # Unique inputs select the intermediate-only map. An unseen prepared
    # value fails in the middle of a segment with no later prepare allowed.
    for error in (StopIteration, KeyError, ValueError):
        raw = []
        ready = []

        def prepare(x):
            raw.append(x)
            return x % 2 if x < 79 else x

        def finish(x):
            ready.append(x)
            if x == 79:
                raise error("unexpected key")
            return False

        try:
            run(prepare, finish, tuple(range(512)))
        except Exception as exc:
            assert type(exc) is (RuntimeError if error is StopIteration else error)
        else:
            raise AssertionError("failure lost in the intermediate map")
        assert raw == list(range(80))
        assert ready == [0, 1, 79]


def restart():
    # After a run of hits, switch to entirely fresh keys at several offsets.
    for boundary in (160, 161, 211, 383, 384, 417, 895, 931):
        new = tuple(range(1, 1601))
        items = (0,) * boundary + new
        trace = []

        def prepare(value):
            trace.append(value)
            return value + 1

        same(run(prepare, abs, items), tuple(x + 1 for x in items))
        assert trace == list(range(1601))


if __name__ == "__main__":
    examples()
    reuse()
    mixed()
    errors()
    intermediate_errors()
    restart()
    print("Ordered pipeline checks passed")
