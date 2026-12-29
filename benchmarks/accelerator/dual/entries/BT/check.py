"""Compare complete results, type fidelity, callback schedules and failures."""

from sys import hash_info

from candidate import run


def check(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, expected))
    return actual


def examples():
    def category(row):
        return row.partition(b"|")[2].strip().lower()

    def slug(name):
        return b"-".join(name.split())

    rows = (b"401| Desk Lamps ", b"402|DESK LAMPS", b"403| Book Ends")
    expected = (b"desk-lamps", b"desk-lamps", b"book-ends")
    assert run(category, slug, rows) == expected
    assert check(category, slug, ()) == ()
    assert check(category, slug, rows[:1]) == expected[:1]
    assert check(category, slug, rows * 700) == expected * 700
    unique = tuple(b"%d| Desk Lamps " % i for i in range(5000))
    assert check(category, slug, unique) == (b"desk-lamps",) * len(unique)


def traffic():
    for n in (15, 16, 63, 64, 65, 192, 193, 1024, 1025, 12001):
        check(lambda x: x * 3 + 1, lambda x: x - 4, tuple(range(n)))

    tags = (None, False, 0, b"blue", "blue", (3, 4))
    raw_calls = []
    final_calls = []

    def reduce_key(x):
        raw_calls.append(x)
        return x % 6

    def lookup(x):
        final_calls.append(x)
        return tags[x]

    items = tuple(range(12000))
    for _ in range(2):
        raw_calls.clear()
        final_calls.clear()
        answer = run(reduce_key, lookup, items)
        assert type(answer) is tuple and answer == tags * 2000
        assert all(type(y) is type(tags[i % 6]) for i, y in enumerate(answer))
        assert raw_calls == list(items) and final_calls == list(range(6))

    raw_calls.clear()
    final_calls.clear()
    repeated = tuple(range(12)) * 1000
    assert run(reduce_key, lookup, repeated) == tags * 2000
    assert raw_calls == list(range(12)) and final_calls == list(range(6))
    # Every raw key repeats, but different keys have distinct prepared values.
    raw_calls.clear()
    final_calls.clear()

    def remember(x):
        raw_calls.append(x)
        return x + 1

    def emit(x):
        final_calls.append(x)
        return x - 1

    runs = tuple(i // 4 for i in range(8192))
    assert run(remember, emit, runs) == runs
    assert raw_calls == list(range(2048)) and final_calls == list(range(1, 2049))
    changing = items[:4500] + repeated[:4000] + items[4500:] + (0,) * 2000
    check(lambda x: x if x > 100 else x % 9, lambda x: (x, -x), changing)


def collisions():
    modulus = hash_info.modulus
    keys = (-1, -2, 9, modulus + 9, 2 * modulus + 9, 9 + 1024)
    assert hash(keys[0]) == hash(keys[1])
    assert hash(keys[2]) == hash(keys[3]) == hash(keys[4])
    check(lambda x: x, lambda x: (x, x + 7), keys * 600)
    check(lambda i: keys[i % len(keys)], lambda x: x * 13, tuple(range(5000)))

    def label(x):
        if type(x) is float:
            return x.hex()
        return type(x).__name__

    mixed = (1, True, 1.0, 0.0, -0.0, False, 0, b"wood", "wood", b"", "", None)
    check(lambda x: x, label, mixed * 200)
    check(lambda i: mixed[i % len(mixed)], label, tuple(range(4000)))
    check(label, lambda x: x.upper(), mixed * 200)


def trap(*args):
    raise AssertionError("unsupported value inspected")


class StrictType(type):
    __hash__ = __eq__ = __ne__ = trap


class StrictInt(int, metaclass=StrictType):
    __hash__ = __eq__ = __ne__ = __bool__ = __repr__ = __int__ = trap


class StrictBytes(bytes, metaclass=StrictType):
    __hash__ = __eq__ = __ne__ = __bool__ = __repr__ = __bytes__ = trap


class StrictText(str, metaclass=StrictType):
    __hash__ = __eq__ = __ne__ = __bool__ = __repr__ = __str__ = trap


class Opaque(tuple, metaclass=StrictType):
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __repr__ = __iter__ = __len__ = trap


def hostile():
    unsupported = (StrictInt(3), StrictBytes(b"x"), StrictText("x"), Opaque(), False, 3.0)
    sequence = unsupported * 600
    trace = []

    def prepare(x):
        trace.append(0)
        return x

    def finish(x):
        trace.append(1)
        return x

    result = run(prepare, finish, sequence)
    assert trace == [0, 1] * len(sequence)
    assert type(result) is tuple and len(result) == len(sequence)
    assert all(type(x) is type(y) for x, y in zip(result, sequence))

    # Adjacent eligible values must never compare equal to their subclasses.
    hybrid = (3, unsupported[0], b"x", unsupported[1], "x", unsupported[2]) * 90
    result = run(prepare, finish, hybrid)
    assert all(type(x) is type(y) for x, y in zip(result, hybrid))
    result = run(lambda x: x, lambda x: unsupported[x % 4], tuple(range(4)) * 500)
    assert all(type(v) is type(unsupported[i % 4]) for i, v in enumerate(result))


def errors():
    for n, target in ((1, 0), (10, 6), (128, 5), (130, 89), (999, 202), (3001, 2999)):
        for fail_stage in (0, 1):
            for error in (KeyError("absent"), ValueError("bad"), StopIteration("end")):
                events = []

                def call(stage, value):
                    events.append((stage, value))
                    if stage == fail_stage and value == target:
                        raise error
                    return value

                try:
                    run(lambda x: call(0, x), lambda x: call(1, x), tuple(range(n)))
                except RuntimeError:
                    assert type(error) is StopIteration
                except (KeyError, ValueError) as caught:
                    assert caught is error
                else:
                    raise AssertionError("missing callback error")
                expected = [(stage, x) for x in range(target) for stage in (0, 1)]
                assert events == expected + [(s, target) for s in range(fail_stage + 1)]

    trace = []

    def prepare(x):
        trace.append(("prepare", x))
        return x // 2

    def finish(x):
        trace.append(("finish", x))
        if x == 2:
            raise KeyError("category")
        return x

    try:
        run(prepare, finish, (0, 1, 0, 2, 4, 5) * 30)
    except KeyError as error:
        assert error.args == ("category",)
    else:
        raise AssertionError("finish error was hidden")
    assert trace == [("prepare", 0), ("finish", 0), ("prepare", 1),
                     ("prepare", 2), ("finish", 1), ("prepare", 4), ("finish", 2)]


def one_layer_errors():
    # Reach the failing item with only the input or intermediate table active.
    for prefix in ((0, 1) * 44, tuple(range(88))):
        for failure in (StopIteration(), KeyError(5)):
            seen = []

            def prepare(x):
                seen.append(x)
                return x % 2 if x >= 0 else 5

            def finish(x):
                if x == 5:
                    raise failure
                return x

            try:
                run(prepare, finish, prefix + (-1, -2))
            except KeyError as error:
                assert error is failure
            except RuntimeError as error:
                assert error.__cause__ is failure
            else:
                raise AssertionError("missing error after a change in reuse")
            assert seen[-1] == -1


if __name__ == "__main__":
    examples()
    traffic()
    collisions()
    hostile()
    errors()
    one_layer_errors()
    print("Two-stage checks passed")
