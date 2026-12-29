"""Check both value semantics and the order in which work is performed."""

from candidate import run


def identity(x):
    return x


def blocked(*args):
    raise AssertionError("unsupported operation on an opaque value")


class Meta(type):
    __hash__ = __eq__ = __ne__ = blocked


class Opaque(metaclass=Meta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __lt__ = __bool__ = __str__ = __repr__ = blocked


class Count(int):
    __eq__ = __ne__ = __hash__ = __int__ = __bool__ = blocked


class Word(str):
    __eq__ = __ne__ = __hash__ = __str__ = __bool__ = blocked


class Code(bytes):
    __eq__ = __ne__ = __hash__ = __bytes__ = __bool__ = blocked


def verify(items, prepare, finish):
    expected = tuple(finish(prepare(x)) for x in items)
    entered = []
    resolved = []

    def first(x):
        key = prepare(x)
        entered.append((x, key))
        return key

    def second(key):
        resolved.append((len(entered) - 1, key))
        return finish(key)

    got = run(first, second, items)
    assert type(got) is tuple
    assert len(got) == len(entered) == len(items)
    calls = set()
    previous = -1
    for i, key in resolved:
        assert previous < i and key is entered[i][1]
        calls.add(i)
        previous = i
    for i, (raw, key) in enumerate(entered):
        assert raw is items[i]
        t = type(key)
        if t is not int and t is not str and t is not bytes:
            assert i in calls
        assert type(got[i]) is type(expected[i])
        if type(got[i]) is Opaque:
            assert got[i] is expected[i]
        else:
            assert got[i] == expected[i]
    return len(calls)


def examples():
    # A tray holds six parts. Each input has a distinct work order number.
    def trays(order):
        return (order[1] + 5) // 6

    def label(count):
        return "1 tray" if count == 1 else f"{count} trays"

    orders = ((41, 1), (42, 6), (43, 7), (44, 18), (45, 8))
    assert run(trays, label, orders) == ("1 tray", "1 tray", "2 trays", "3 trays", "2 trays")
    verify((), trays, label)
    verify(orders[:1], trays, label)
    many = tuple((i, i % 18 + 1) for i in range(12001))
    assert verify(many, trays, label) < len(many)
    numbers = tuple(range(12501))
    assert verify(numbers, identity, lambda x: x * 2) == len(numbers)
    for key in (lambda x: x % 3, lambda x: x // 2, lambda x: str(x % 5),
                lambda x: b"rack-%d" % (x % 7),
                lambda x: x if x < 5500 else x % 3,
                lambda x: x % 3 if x < 5500 else x):
        assert verify(numbers, key, lambda v: (v,)) < len(numbers)
    repeated = (17, 42) * 500
    assert run(identity, lambda x: x + 2, repeated) == (19, 44) * 500
    assert run(identity, lambda x: x - 1, repeated) == (16, 41) * 500


def classify(x):
    options = (int, str, bytes, bool, float, Count, Word, Code, Opaque, tuple)
    for index, kind in enumerate(options):
        if type(x) is kind:
            return index
    return None


def types():
    assert hash(-1) == hash(-2)
    keys = (-1, -2, 0, 1 << 350, -(1 << 400)) * 513
    assert verify(keys, identity, lambda x: x + 10) < len(keys)
    marker = Opaque()
    odd = (1, True, 1.0, Count(1), 1, b"route", "route", Code(b"route"),
           Word("route"), marker, marker, None, (marker,), False, 0)
    for offset in range(len(odd)):
        values = (odd[offset:] + odd[:offset]) * 18
        verify(values, identity, classify)
    results = (None, False, 0, 0.0, b"0", "0", marker)
    assert verify(tuple(range(3000)), lambda x: x % 7, results.__getitem__) < 3000
    repeated = (marker,) * 256
    assert verify(repeated, identity, lambda x: marker) == len(repeated)


def errors():
    # Distinct prepared values make every callback observable. Interrupt the
    # direct path, a monitored segment, a skipped segment and their boundaries.
    for n, bad in ((1, 0), (9, 7), (240, 0), (240, 7), (240, 8), (240, 39),
                   (240, 40), (240, 47), (240, 48), (240, 239)):
        for stage in (0, 1):
            for failure in (StopIteration(), KeyError("item"), ValueError(), RuntimeError()):
                events = []

                def call(which, x):
                    events.append((which, x))
                    if x == bad and which == stage:
                        raise failure
                    return x

                try:
                    run(lambda x: call(0, x), lambda y: call(1, y), tuple(range(n)))
                except Exception as exc:
                    if type(failure) is StopIteration:
                        assert type(exc) is RuntimeError
                    else:
                        assert exc is failure
                else:
                    raise AssertionError("callback error was lost")
                assert events == [(i % 2, i // 2) for i in range(2 * bad + stage + 1)]


def late_error():
    for failure in (StopIteration(), KeyError("new key")):
        events = []

        def prepare(x):
            events.append(x)
            return x % 3 if x < 175 else -1

        def finish(k):
            if k == -1:
                raise failure
            return k * 2

        try:
            run(prepare, finish, tuple(range(300)))
        except Exception as exc:
            if type(failure) is StopIteration:
                assert type(exc) is RuntimeError
            else:
                assert exc is failure
            assert events == list(range(176))
        else:
            raise AssertionError("late failure was lost")


if __name__ == "__main__":
    examples()
    types()
    errors()
    late_error()
    print("OK  two-stage values, changing reuse, exact types and error order")
