"""Deterministic checks for value semantics, ordering and exception handling."""

from sys import hash_info

import candidate


def _amount(x):
    if x == 0:
        return None
    if x == 1:
        return False
    return (x * x, x % 7)


def _check(items, fn):
    seen = []

    def observed(x):
        seen.append(x)
        return fn(x)

    expected = tuple(map(fn, items))
    actual = candidate.run(observed, items)
    assert type(actual) is tuple and actual == expected
    assert all(type(a) is type(b) for a, b in zip(actual, expected))
    assert tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(items))
    # The callback log must be a subsequence, even across evictions.
    remaining = iter(items)
    assert all(x in remaining for x in seen)
    return seen


def _forbidden(*args):
    raise AssertionError("unexpected input or class comparison or hash")


class _Guard(type):
    __eq__ = __ne__ = __hash__ = _forbidden


class _Opaque(metaclass=_Guard):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = _forbidden


class _Int(int, metaclass=_Guard):
    __eq__ = __ne__ = __lt__ = __gt__ = __hash__ = _forbidden


def _no_reuse(items):
    seen = []

    def inspect(x):
        seen.append(x)
        return type(x) is int

    answer = candidate.run(inspect, items)
    assert type(answer) is tuple and len(answer) == len(items) == len(seen)
    assert all(a is b for a, b in zip(items, seen))
    assert all(flag is (type(x) is int) for flag, x in zip(answer, items))


def _error(items, exception):
    log = []

    def evaluate(x):
        log.append(x)
        if x == -1:
            raise exception
        return None

    try:
        candidate.run(evaluate, items)
    except Exception as exc:
        if isinstance(exception, StopIteration):
            assert type(exc) is RuntimeError
        else:
            assert exc is exception
    else:
        raise AssertionError("lost callback error")
    assert log[-1] == -1 and log.count(-1) == 1


def main():
    assert candidate.run(_amount, ()) == ()
    assert candidate.run(_amount, (3, 1, 0, 3)) == ((9, 3), False, None, (9, 3))
    for n in (1, 23, 24, 25, 1023, 1024, 1025):
        _check((1,) * n, _amount)
        _check(tuple(i % 9 for i in range(n)), _amount)

    cold = tuple(range(1024))
    stream = cold + cold + cold[::-1] + (2,)
    assert _check(stream, _amount) == list(cold)
    assert _check(stream, lambda x: x + 1) == list(cold)

    churn = tuple(0 if i % 1024 == 0 else i for i in range(13 * 1024))
    _check(churn + (0,), _amount)
    _check(tuple((i % 29) * hash_info.modulus for i in range(2049)), _amount)

    changing = tuple(range(-3000, 0)) + (3, 2, 0, 1, 1) * 1000 + tuple(range(3200))
    _check(changing, _amount)
    _check(changing[::-1], _amount)
    text = tuple(f"rack:{x}" for x in changing)
    _check(text, lambda s: int(s.partition(":")[2]) // 6)
    _check(tuple(s.encode() for s in text[::-1]), lambda b: b.split(b":")[1])

    for item in (True, 1.0, {}, _Int(1), _Opaque(), b"x", "x"):
        _no_reuse((1,) * 9000 + (item,))
    _no_reuse((True, False) * 100)
    _no_reuse((_Opaque(),) * 60)
    _no_reuse((_Int(2), _Int(3)) * 20)
    _no_reuse((0.0, -0.0, 1.0) * 20)
    _no_reuse(("x",) * 120 + (b"x",))

    for data in ((-1,), (0, 1, -1, 3) * 50, cold + (0, -1, 1) * 200,
                 tuple(range(100)) + (-1,)):
        _error(data, StopIteration("end"))
        _error(data, KeyError("missing"))
        _error(data, ValueError("bad"))
    print("Value, order, isolation and exception checks passed.")


if __name__ == "__main__":
    main()
