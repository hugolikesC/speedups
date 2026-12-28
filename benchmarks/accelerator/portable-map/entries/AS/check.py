"""Deterministic result, ordering, dispatch and error checks."""

from sys import hash_info

import candidate


def _same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b


def _homogeneous(items, transform):
    calls = []

    def record(value):
        calls.append(value)
        return transform(value)

    expected = tuple(transform(value) for value in items)
    for _ in range(2):
        calls.clear()
        _same(candidate.run(record, items), expected)
        assert tuple(dict.fromkeys(calls)) == tuple(dict.fromkeys(items))
        # Every invocation can be matched to a later, actual input position.
        remaining = iter(items)
        for value in calls:
            assert any(original == value for original in remaining)
        assert len(calls) < len(items)


def _forbidden(*args):
    raise AssertionError("unexpected key operation")


class _Meta(type):
    __eq__ = __ne__ = __hash__ = _forbidden


class _Object(metaclass=_Meta):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = _forbidden


class _Number(int):
    __eq__ = __ne__ = __hash__ = __lt__ = __gt__ = _forbidden


def _direct(items):
    calls = []

    def record(value):
        calls.append(value)
        return type(value).__name__

    _same(candidate.run(record, items), tuple(type(x).__name__ for x in items))
    assert len(calls) == len(items)
    assert all(x is y for x, y in zip(calls, items))


def _errors():
    for items in ((1, 2, 9, 4), (1, 2) * 256 + (1, 9, 4, 4) * 300,
                  (1, 2, 9, 4) * 100 + (True,), tuple(range(1000))):
        for error in (ValueError, KeyError, StopIteration):
            calls = []

            def fail(value):
                calls.append(value)
                if value == 9:
                    raise error("invalid value")
                return value

            try:
                candidate.run(fail, items)
            except Exception as exc:
                assert type(exc) is (RuntimeError if error is StopIteration else error)
                assert calls[-1] == 9 and calls.count(9) == 1
            else:
                raise AssertionError("missing exception")


def main():
    _same(candidate.run(abs, ()), ())
    _same(candidate.run(abs, (-3, 0, -3, 2)), (3, 0, 3, 2))
    outputs = (None, False, 0, -1)
    _same(candidate.run(outputs.__getitem__, (0, 1, 2, 3) * 1000), outputs * 1000)

    new = tuple(range(-2500, 2500))
    runs = (7000, -18, 7000, 0, -2, 11) * 1500
    _homogeneous(new + runs + new, lambda x: x * x - 3)
    _homogeneous(runs + new + runs, lambda x: outputs[x % 4])
    _homogeneous(tuple(map(str, new + runs)), str.upper)
    _homogeneous(tuple(b"slot-" + str(v).encode("ascii") for v in runs + new),
                 bytes.upper)
    _homogeneous(tuple(i * hash_info.modulus for i in range(-4, 5)) * 250, abs)

    churn = []
    for group in range(16):
        churn.extend((-group,) * 128)
        churn.extend(range(384 * group, 384 * (group + 1)))
    _homogeneous(tuple(churn) + tuple(churn[:512]), lambda value: -value)

    prefix = ("shelf" * 500,) * 9000
    weird = _Object()
    _direct(prefix + (weird,))
    _direct((weird,) * 1000)
    _direct((0,) * 1000 + (_Number(0),))
    _direct((_Number(1),) * 1000)
    _direct((1,) * 8192 + (True,))
    _direct((True, False) * 600)
    _direct((0.0, -0.0) * 600)
    _direct((1, 1.0, True, b"1", "1", {}, weird, []) * 150)
    _direct(({},) * 200)
    _errors()
    print("Mapping, order, mixed input and error checks passed.")


if __name__ == "__main__":
    main()
