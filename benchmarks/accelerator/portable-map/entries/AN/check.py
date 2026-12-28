"""Deterministic one-shot map checks."""

import sys

import candidate


def display(x):
    if x == 0:
        return None
    if x == 1:
        return False
    return x * 3 - 2


def check(items, function):
    expected = tuple(function(x) for x in items)
    calls = []

    def record(x):
        calls.append(x)
        return function(x)

    result = candidate.run(record, items)
    assert type(result) is tuple and len(result) == len(items)
    for value, answer in zip(result, expected):
        assert type(value) is type(answer) and value == answer
    # Actual calls form an ordered subsequence and include each first key.
    remaining = iter(items)
    for key in calls:
        assert any(item is key for item in remaining)
    assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
    return calls


def forbidden(*args):
    raise AssertionError("comparison or hashing on the direct path")


class HostileType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Token(metaclass=HostileType):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


class SpecialInt(int):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = forbidden


def direct_only(items):
    calls = []

    def describe(x):
        calls.append(x)
        return type(x).__name__

    result = candidate.run(describe, items)
    assert type(result) is tuple
    assert result == tuple(type(x).__name__ for x in items)
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))


def errors():
    for items in ((9,), (2, 9), (1, 9, 2), (9,) * 3000, (9,) * 80,
                  tuple(range(64)), (1, 2) * 512 + (1, 9) * 512,
                  tuple(range(1000, 2024)) + (9, 12, 13), (True, 9) * 20):
        for failure in (StopIteration, ValueError, KeyError):
            calls = []

            def fail(x):
                calls.append(x)
                if x == 9:
                    raise failure("stop here")
                return x

            try:
                candidate.run(fail, items)
            except Exception as exc:
                expected = RuntimeError if failure is StopIteration else failure
                assert type(exc) is expected and calls[-1] == 9
            else:
                raise AssertionError("callback error was lost")


def main():
    assert candidate.run(display, (0, 1, 4, -2)) == (None, False, 10, -8)
    for n in (0, 1, 2, 3, 15, 16, 17, 1023, 1024, 1025):
        check(tuple(range(n)), display)
        check((1,) * n, display)
    assert check((0,) * 9000, display) == [0]
    cold = tuple(range(4600))
    repeated = (0, 1, 2, -2, 4) * 1000
    for job in (cold + repeated, repeated + cold):
        assert len(check(job, display)) < len(job)
    check(("blue", "green", "blue", "orange") * 2500, str.upper)
    check((b"pc", b"pd", b"pc") * 3000, bytes.upper)
    p = sys.hash_info.modulus
    check((p, 2 * p, 0, -p, 1 << 200, -2, -1) * 40, display)

    # Fill, cross and revisit the bounded table.
    many = tuple(x for base in range(0, 4092, 1023)
                 for x in (base,) + tuple(range(base, base + 1023)))
    idle = tuple(x for x in range(5000, 5005) for _ in range(1024))
    check(many + idle + many, display)

    for x in (True, 1.0, -0.0, {}, Token(), SpecialInt(1), None):
        direct_only((x,) * 40)
        direct_only((1,) * 2100 + (x,))
    direct_only((b"tile",) * 1024 + ("tile",) * 1024)
    direct_only((Token(), {}, False, 0, -0.0, SpecialInt(1)))
    errors()

    items = (7, 8) * 64
    assert candidate.run(lambda x: x + 1, items) == (8, 9) * 64
    assert candidate.run(lambda x: x - 1, items) == (6, 7) * 64
    assert check(items, display) == [7, 8]
    assert check(items, display) == [7, 8]
    print("Portable map checks passed.")


if __name__ == "__main__":
    main()
