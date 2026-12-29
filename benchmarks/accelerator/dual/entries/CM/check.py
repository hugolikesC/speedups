"""Order, exception and type checks for a two-stage map."""

from candidate import run


def shelf(bin_number):
    return f"Bay {bin_number // 4 + 1}, shelf {bin_number % 4 + 1}"


def identity(value):
    return value


def check(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    result = run(prepare, finish, items)
    assert type(result) is tuple and len(result) == len(expected)
    for received, wanted in zip(result, expected):
        assert type(received) is type(wanted)
        assert received == wanted


def ordinary():
    items = (48, 11, 12, 0, 13)
    assert run(lambda item: item // 12, shelf, items) == (
        "Bay 2, shelf 1", "Bay 1, shelf 1", "Bay 1, shelf 2",
        "Bay 1, shelf 1", "Bay 1, shelf 2",
    )
    check(identity, identity, ())
    check(identity, identity, (None,))
    data = tuple(range(9001))
    check(identity, shelf, data)
    check(lambda i: i // 12, shelf, data[::-1])
    check(identity, shelf, (7, 5, 2, 7) * 2300)
    check(len, str, ("east", "west", "east", "") * 2100)
    check(bytes.lower, bytes.upper, (b"East", b"EAST", b"west", b"") * 257)
    check(identity, lambda x: x + 5, (7,) * 33)
    check(identity, lambda x: x - 5, (7,) * 33)
    # Distinct negative and positive integers with collisions in both tables.
    import sys
    modulus = sys.hash_info.modulus
    collisions = (-1, -2, 0, modulus, -modulus, 2 * modulus)
    check(identity, lambda x: x * 7, collisions * 150)
    check(lambda x: collisions[x % len(collisions)], str, data)

    trace = []

    def prepare(i):
        trace.append(("prepare", i))
        return i // 12

    def finish(bin_number):
        trace.append(("finish", bin_number))
        return shelf(bin_number)

    inputs = tuple(range(2400))
    actual = run(prepare, finish, inputs)
    assert actual == tuple(shelf(i // 12) for i in inputs)
    wanted = []
    for i in inputs:
        wanted.append(("prepare", i))
        if i % 12 == 0:
            wanted.append(("finish", i // 12))
    assert trace == wanted

    # A repetitive region starts after an initial run of distinct results.
    check(lambda i: min(i, 100), shelf, tuple(range(300)))


def forbidden(*args):
    raise AssertionError("unexpected operation on opaque object")


class Meta(type):
    __hash__ = __eq__ = __lt__ = __repr__ = forbidden


class Opaque(metaclass=Meta):
    __slots__ = ()
    __hash__ = __eq__ = __lt__ = __repr__ = __str__ = __bool__ = forbidden
    __getattribute__ = __iter__ = __index__ = forbidden


class Unhashable(metaclass=Meta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __repr__ = __bool__ = forbidden


class IntChild(int, metaclass=Meta):
    __hash__ = __eq__ = __int__ = __repr__ = forbidden


class TextChild(str, metaclass=Meta):
    __hash__ = __eq__ = __str__ = __repr__ = forbidden


class BytesChild(bytes, metaclass=Meta):
    __hash__ = __eq__ = __bytes__ = __repr__ = forbidden


class Copy:
    __getattribute__ = forbidden

    def __call__(self, value):
        return value


def difficult_types():
    unusual = (Opaque(), Unhashable(), IntChild(1), TextChild("a"), BytesChild(b"a"))
    values = (1, b"a", "a", 1, b"a", "a", 1.0, True, False, 0, 0.0, None) + unusual
    mixed = values * 30
    for inputs, prepare in ((mixed, Copy()), (tuple(range(len(mixed))), mixed.__getitem__)):
        calls = []

        def finish(value):
            calls.append(type(value))
            return value

        answers = run(prepare, finish, inputs)
        assert type(answers) is tuple and len(answers) == len(mixed)
        assert all(type(a) is type(b) for a, b in zip(answers, mixed))
        opaque_calls = [k for k in calls if k is not int and k is not str and k is not bytes]
        expected = [type(x) for x in mixed if type(x) is not int and type(x) is not str
                    and type(x) is not bytes]
        assert len(opaque_calls) == len(expected)
        assert all(a is b for a, b in zip(opaque_calls, expected))

    for odd in unusual:
        for items in ((odd,) * 50, (0,) * 250 + (odd,)):
            answers = run(Copy(), Copy(), items)
            assert len(answers) == len(items) and type(answers[-1]) is type(odd)
    for value in (None, False, 0, b"", "", Opaque(), Unhashable()):
        for keys in (tuple(range(200)), tuple(range(20)) * 200):
            answers = run(lambda x: x // 4, lambda x: value, keys)
            assert len(answers) == len(keys) and all(type(x) is type(value) for x in answers)
    check(identity, identity, (b"a", "a", 1, True, 1.0, b"a", "a", 1) * 50)


def failure(items, order, where, stage, error_class):
    calls = []
    error = error_class("test exception")

    def prepare(x):
        calls.append(("prepare", x))
        if stage == "prepare" and x == where:
            raise error
        return x

    def finish(x):
        calls.append(("finish", x))
        if stage == "finish" and x == where:
            raise error
        return x

    try:
        run(prepare, finish, items)
    except Exception as caught:
        if error_class is StopIteration:
            assert type(caught) is RuntimeError
        else:
            assert caught is error
    else:
        raise AssertionError("missing exception")
    expected = []
    for x in order:
        for name in ("prepare", "finish"):
            expected.append((name, x))
            if x == where and stage == name:
                assert calls == expected
                return
    raise AssertionError("invalid failure test")


def errors():
    seq = tuple(range(100))
    for error in (KeyError, StopIteration, ValueError):
        for stage in ("prepare", "finish"):
            for index in seq:
                failure(seq, seq, index, stage, error)
            failure((7,), (7,), 7, stage, error)
            failure((0, 0) * 64 + seq, seq, 70, stage, error)
            failure((1,) * 4096 + (3,), (1, 3), 3, stage, error)

    # After a successful hit, a failing finish must still stop the pipeline.
    trace = []
    marker = KeyError("callback")

    def prepare(index):
        trace.append(index)
        return index // 2

    def finish(key):
        if key == 36:
            raise marker
        return False

    try:
        run(prepare, finish, seq)
    except KeyError as caught:
        assert caught is marker and trace == list(range(73))
    else:
        raise AssertionError("lost KeyError after a cache hit")


if __name__ == "__main__":
    ordinary()
    difficult_types()
    errors()
    print("PASS ordered reuse, mixed and hostile values, hash collisions and callback failures")
