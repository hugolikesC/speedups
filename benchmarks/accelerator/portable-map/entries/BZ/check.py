"""Deterministic checks for exact values, ordering, type gating and errors."""

import candidate


def compare(items, function, expect_reuse=False):
    expected = tuple(map(function, items))
    calls = []

    def observed(key):
        calls.append(key)
        return function(key)

    result = candidate.run(observed, items)
    assert type(result) is tuple and result == expected
    assert all(type(x) is type(y) for x, y in zip(result, expected))
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    remaining = iter(items)
    for key in calls:
        assert any(x == key for x in remaining)
    if expect_reuse:
        assert len(calls) < len(items)


def forbidden(*args):
    raise AssertionError("an unsupported input was inspected")


class AdversarialType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Marker(metaclass=AdversarialType):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


class Integer(int):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


class Text(str):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


class Data(bytes):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = forbidden


def unsupported():
    odd = Marker()
    for items in (
        (odd,) * 180, (True, False) * 100, (1.0, 1.5) * 80,
        (Integer(4),) * 100, (Text("ax"),) * 100, (Data(b"a"),) * 100,
        (1,) * 9000 + (True,), (b"a",) * 512 + ("a",),
        ("x",) * 2048 + (Text("x"),), (3,) * 1024 + (Integer(3),),
        (b"a",) * 2000 + (Data(b"a"),), (1.25, 2, {}, [], odd, "box", True) * 64,
        (1,) * 4097 + (odd,), ({},) * 99,
    ):
        calls = []

        def record(x):
            calls.append(x)
            return None

        result = candidate.run(record, items)
        assert type(result) is tuple and result == (None,) * len(items)
        assert len(calls) == len(items)
        assert all(a is b for a, b in zip(calls, items))


def exceptions():
    for batch in (
        (0, 1, 2), (1,) * 256, tuple(range(1000)),
        (2, 3) * 150 + (1, 3, 4, 5) * 200,
        tuple(range(2, 1000)) + (1, 9) * 500,
        (0, 1, True, 2) * 40,
    ):
        for problem in (ValueError("bad item"), KeyError("missing"), StopIteration()):
            calls = []

            def fail(x):
                calls.append(x)
                if x == 1:
                    raise problem
                return False

            try:
                candidate.run(fail, batch)
            except Exception as actual:
                if isinstance(problem, StopIteration):
                    assert type(actual) is RuntimeError
                else:
                    assert actual is problem
            else:
                raise AssertionError("lost an exception")
            assert calls[-1] == 1 and calls.count(1) == 1


def main():
    assert candidate.run(len, ("bin", "rack", "bin")) == (3, 4, 3)
    assert candidate.run(forbidden, ()) == ()
    compare((7,), lambda x: x + 1)
    compare(("blue",) * 64, str.upper, True)
    compare((b"red", b"tan", b"BLUE") * 100, bytes.lower, True)

    def category(x):
        if x % 3 == 0:
            return None
        return False if x % 3 == 1 else 0

    new = tuple(range(4200))
    repeat = tuple(-1 - i % 17 for i in range(5000))
    compare(new + repeat, category, True)
    compare(repeat + new, category, True)
    compare(new + repeat + new + repeat, lambda x: x * 11, True)
    compare(tuple(range(1024)) * 10, lambda x: x - 1, True)
    compare(tuple(i // 4 for i in range(16000)), category, True)
    compare(tuple(i * (2 ** 61 - 1) for i in range(-6, 7)) * 40, abs, True)
    compare(tuple(str(x) for x in new + repeat), str.upper, True)
    compare(tuple(str(x).encode() for x in repeat + new), len, True)
    compare(repeat, lambda x: x * 2, True)
    compare(repeat, lambda x: x - 200, True)
    unsupported()
    exceptions()
    print("All checks passed")


if __name__ == "__main__":
    main()
