"""Value, ordering, fallback and error checks for the batch mapper."""

import candidate


def _forbidden(*args):
    raise AssertionError("a fallback input was inspected")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = _forbidden


class _Opaque(metaclass=_Meta):
    __eq__ = __ne__ = __hash__ = __lt__ = __bool__ = _forbidden


class _Number(int):
    __eq__ = __ne__ = __hash__ = __lt__ = _forbidden


class _Label(str):
    __eq__ = __ne__ = __hash__ = __lt__ = _forbidden


class _Code(bytes):
    __eq__ = __ne__ = __hash__ = __lt__ = _forbidden


def mark(number):
    return (None, False, 0, True, number * number)[number % 5]


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for left, right in zip(actual, expected):
        assert type(left) is type(right) and left == right


def compare(function, items):
    expected = tuple(map(function, items))
    calls = []

    def observed(value):
        calls.append(value)
        return function(value)

    exact(candidate.run(observed, items), expected)
    assert len(calls) <= len(items)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    # Every invocation, including a recomputation, has a matching position.
    remaining = iter(items)
    assert all(key in remaining for key in calls)


def fallback(items):
    position = 0

    def observe(value):
        nonlocal position
        assert items[position] is value
        position += 1
        return False

    exact(candidate.run(observe, items), (False,) * len(items))
    assert position == len(items)


def errors(items, failing, exception):
    calls = []

    def function(x):
        calls.append(x)
        if x == failing:
            raise exception("stop here")
        return None

    expected = RuntimeError if exception is StopIteration else exception
    try:
        candidate.run(function, items)
    except expected:
        assert calls[-1] == failing and calls.count(failing) == 1
    else:
        raise AssertionError("missing computation error")


def main():
    exact(candidate.run(mark, ()), ())
    exact(candidate.run(mark, (4, 1, 2, 0, 3, 4)), (16, False, 0, None, True, 16))
    exact(candidate.run(mark, (1,) * 10000), (False,) * 10000)

    cold = tuple(range(5000))
    repeated = (3, 5, 1, -1, -2, 2 ** 166, -2 ** 171) * 900
    compare(mark, cold + repeated)
    compare(mark, repeated + cold)
    compare(mark, cold + cold + cold)
    compare(str.swapcase, ("a", "Main", "East", "é") * 3200)
    compare(bytes.upper, (b"bus", b"lane", b"stop", b"") * 1200)
    compare(mark, tuple(range(2048)) * 3 + (0,))

    # Partly overlapping blocks exceed the retained table budget.
    first = tuple(range(1536)) + tuple(range(512))
    second = tuple(range(1024, 2560)) + tuple(range(1024, 1536))
    compare(mark, first + second + second[::-1] + (9999,))

    fallback((True, False) * 50)
    fallback((1.0, -0.0, 0.0) * 60)
    fallback((1, True, 1.0, False, 0) * 40)
    fallback((b"x", "x") * 50)
    fallback((_Opaque(), _Opaque()) * 60)
    fallback(({}, [], {"tag": 1}) * 70)
    for value, other in ((1, _Number(1)), ("a", _Label("a")),
                         (b"t", _Code(b"t")), (7, _Opaque()), (0, False)):
        fallback((value,) * 8193 + (other,))

    for exception in (ValueError, KeyError, StopIteration):
        errors((1, 2, 3), 2, exception)
        errors((7,) * 80, 7, exception)
        errors(tuple(range(3000)), 2500, exception)
        errors((0, 1) * 1024 + (1, 2, 3) * 30, 2, exception)
        errors((1,) * 80 + (2.0,), 2.0, exception)

    seen = []

    def report(x):
        seen.append(x)
        return x + 1

    for _ in range(2):
        exact(candidate.run(report, (5, 3) * 200), (6, 4) * 200)
    assert seen == [5, 3, 5, 3]


if __name__ == "__main__":
    main()
