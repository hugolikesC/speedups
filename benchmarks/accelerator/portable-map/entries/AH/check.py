"""Check values, unsupported input handling, callback order and failures."""

import sys

import candidate


def _trap(*args):
    raise AssertionError("unsupported input was compared or hashed")


class HostileType(type):
    __eq__ = __ne__ = __hash__ = _trap


class Hostile(metaclass=HostileType):
    __eq__ = __ne__ = __lt__ = __hash__ = _trap


class Number(int):
    __eq__ = __ne__ = __lt__ = __hash__ = _trap


class Text(str):
    __eq__ = __ne__ = __lt__ = __hash__ = _trap


def _fallback(items):
    visited = []

    def visit(x):
        visited.append(x)
        return False

    reply = candidate.run(visit, items)
    assert type(reply) is tuple and len(reply) == len(items)
    assert all(x is False for x in reply)
    assert len(visited) == len(items)
    assert all(a is b for a, b in zip(items, visited))


def _compare(items, transform):
    seen = []

    def visit(x):
        seen.append(x)
        return transform(x)

    expected = tuple(map(transform, items))
    actual = candidate.run(visit, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for result, value in zip(actual, expected):
        assert type(result) is type(value) and result == value
    assert tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(items))
    # Calls form a subsequence of the positions, including after eviction.
    positions = iter(items)
    assert all(value in positions for value in seen)


def _errors(items, bad):
    for error in (StopIteration("halt"), KeyError("missing"), ValueError("invalid")):
        calls = []

        def evaluate(x):
            calls.append(x)
            if x == bad:
                raise error
            return x

        try:
            candidate.run(evaluate, items)
        except Exception as caught:
            if type(error) is StopIteration:
                assert type(caught) is RuntimeError
            else:
                assert caught is error
            assert calls[-1] == bad
        else:
            raise AssertionError("lost a callback error")


def main():
    assert candidate.run(_trap, ()) == ()
    assert candidate.run(lambda x: x * x, (2, -3, 2, 0)) == (4, 9, 4, 0)
    assert candidate.run(lambda x: None, (7,)) == (None,)
    for n in (1, 63, 64, 65, 511, 512, 513, 1025):
        _compare(tuple(range(n)), lambda x: 2 * x - 11)
        _compare((0,) * n, lambda x: False)
        _compare(tuple("row-" + str(i % 5) for i in range(n)), str.upper)

    # A late unsupported value must disqualify the entire input.
    for last in (False, 1.0, Number(1), {}, [], Hostile(), b"one", "one"):
        _fallback((1,) * 9216 + (last,))
    _fallback((Hostile(),) * 100)
    _fallback((Number(3),) * 100)
    _fallback(("same",) * 80 + (Text("same"),))
    _fallback((True, False) * 70)
    _fallback((0.0, -0.0, float("nan")) * 40)
    _fallback((b"same", "same") * 50)

    cold = tuple(range(5000, 11600))
    repeated = (1, -1, 0, 2, -2, 4, 8, 16) * 640
    for items in (cold + repeated, repeated + cold, cold + repeated + cold + repeated):
        _compare(items, lambda x: (None, False, 0, True, -1)[x % 5])
    _compare(tuple(bytes([i % 17]) for i in range(11000)), lambda x: x + b"!")
    modulus = sys.hash_info.modulus
    _compare((0, modulus, -modulus, 2 * modulus, -1, -2, 2**175) * 250, lambda x: x + 3)
    # Multiple fast-path hits followed by a missing key in mid-block.
    _compare((3,) * 1500 + (4,) + (3, 4) * 680, lambda x: -x)

    _errors((1, 2, 3), 3)
    _errors(tuple(range(1500)), 712)
    _errors((8,) * 90, 8)
    _errors((3,) * 1500 + (7, 8), 7)

    visits = []

    def record(x):
        visits.append(x)
        return x

    for _ in range(2):
        visits.clear()
        assert candidate.run(record, repeated) == repeated
        assert 0 < len(visits) < len(repeated)


if __name__ == "__main__":
    main()
