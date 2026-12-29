"""Differential checks for first-use reuse at the two stage boundaries."""

import sys

from candidate import run


def compare(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    actual = run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for got, want in zip(actual, expected):
        assert type(got) is type(want) and got == want


def hand():
    # Twelve tiles fit in one carton. Include a partially filled carton.
    def boxes(count):
        return (count + 11) // 12

    def label(count):
        return b"C%02d" % count

    data = (0, 1, 12, 13, 23, 24, 37)
    expected = (b"C00", b"C01", b"C01", b"C02", b"C02", b"C02", b"C04")
    assert run(boxes, label, ()) == ()
    assert run(boxes, label, (13,)) == (b"C02",)
    assert run(boxes, label, data) == expected
    assert run(boxes, label, data * 100) == expected * 100


def forbidden(*args):
    raise AssertionError("unexpected object operation")


class Meta(type):
    __hash__ = __eq__ = __ne__ = forbidden


class Strange(int, metaclass=Meta):
    __hash__ = __eq__ = __ne__ = __lt__ = __gt__ = forbidden
    __bool__ = __repr__ = __str__ = __int__ = forbidden


class Unhashable(tuple, metaclass=Meta):
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __str__ = __repr__ = forbidden


def classify(value):
    t = type(value)
    if t is bool:
        return False
    if t is float:
        return None
    if t is int:
        return 0
    if t is bytes:
        return b"same"
    if t is str:
        return "same"
    if t is Strange:
        return (2,)
    return (3,)


def unusual():
    group = (Strange(1), Unhashable((1,)), 1, True, 1.0, "same", b"same", 1)
    for i in range(len(group)):
        stream = (group[i:] + group[:i]) * 70
        compare(lambda x: x, classify, stream)
        compare(lambda j: stream[j], classify, tuple(range(len(stream))))
    # Non-primitive final results need no comparison, hash or truth test.
    token = Unhashable((7,))
    result = run(lambda i: i % 3, lambda _: token, tuple(range(200)))
    assert len(result) == 200 and all(type(x) is Unhashable for x in result)
    compare(lambda i: i % 3, lambda x: (None, False, 0)[x], tuple(range(800)))


def transitions():
    # Cold text, recurring bytes with matching spelling, cold text again.
    text = tuple(str(i) for i in range(320))
    items = text + (b"0", b"1", b"2") * 640 + text
    compare(lambda x: x, classify, items)
    compare(lambda i: items[i], classify, tuple(range(len(items))))
    compare(lambda x: x // 3, str, tuple(range(6000)) + (17, 18) * 3500)


def ordering():
    calls = []

    def first(i):
        calls.append(("p", i))
        return i // 8

    def second(key):
        calls.append(("f", key))
        return key * 2

    items = tuple(range(800))
    assert run(first, second, items) == tuple((i // 8) * 2 for i in items)
    # With distinct raw items the first stage must always run in order.
    assert [i for stage, i in calls if stage == "p"] == list(items)
    assert sum(stage == "f" for stage, _ in calls) < len(items)
    seen = set()
    for index, (stage, value) in enumerate(calls):
        if stage == "p" and value // 8 not in seen:
            assert calls[index + 1] == ("f", value // 8)
            seen.add(value // 8)
        if stage == "f":
            assert index > 0 and calls[index - 1][0] == "p"
            assert calls[index - 1][1] // 8 == value


def errors():
    for size, stop in ((5, 4), (270, 0), (270, 73), (270, 80), (270, 269)):
        for stage in ("p", "f"):
            for error in (KeyError, StopIteration, ValueError):
                events = []

                def visit(which, index):
                    events.append((which, index))
                    if which == stage and index == stop:
                        raise error("callback")
                    return index

                try:
                    run(lambda i: visit("p", i), lambda i: visit("f", i), tuple(range(size)))
                except Exception as exc:
                    assert type(exc) is (RuntimeError if error is StopIteration else error)
                else:
                    raise AssertionError("callback error did not propagate")
                prefix = [(s, i) for i in range(stop) for s in ("p", "f")]
                prefix.append(("p", stop))
                if stage == "f":
                    prefix.append(("f", stop))
                assert events == prefix

    # The finishing callback can fail on a miss after a run of cache hits.
    for error in (KeyError, StopIteration):
        calls = []

        def finish(key):
            calls.append(key)
            if key == 1:
                raise error("late")
            return None

        try:
            run(lambda i: i // 200, finish, tuple(range(500)))
        except Exception as exc:
            assert type(exc) is (RuntimeError if error is StopIteration else error)
            assert calls == [0, 1]
        else:
            raise AssertionError("late failure was hidden")


def main():
    hand()
    unusual()
    transitions()
    ordering()
    errors()
    distinct = tuple(range(17000))
    compare(lambda i: i * i, str, distinct)
    compare(lambda i: i // 2, lambda y: (y, -y), distinct)
    compare(lambda x: x + 9, lambda y: y % 5, tuple(i // 2 for i in distinct))
    compare(lambda i: i % 13, lambda y: y * 9, distinct)
    compare(lambda i: i % 13, lambda y: -y, distinct)
    compare(lambda x: x, len, ("a", "bbb", "cc") * 1500)
    compare(lambda x: x, bytes.upper, (b"red", b"blue") * 2500)
    modulus = sys.hash_info.modulus
    collisions = tuple(5 + modulus * (i % 7) for i in range(400))
    compare(lambda x: x - 5, lambda x: x // modulus, collisions)
    compare(lambda i: collisions[i], lambda x: (x - 5) // modulus, tuple(range(400)))


if __name__ == "__main__":
    main()
