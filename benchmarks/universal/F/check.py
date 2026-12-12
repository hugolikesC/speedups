"""Black-box checks for ordered batches of pure operations."""

from copy import deepcopy
from dataclasses import dataclass, field

if __package__:
    from .candidate import run
else:
    from candidate import run


@dataclass(frozen=True, slots=True)
class _Collision:
    label: int
    position: int = field(compare=False)

    def __hash__(self):
        return 7


def _project(row):
    return row["data"][0]


def _check(run, items, key=None, *, fail_at=None, error=None, repeat=False):
    source = tuple(items)
    snapshot = deepcopy(items) if key is not None else None
    project = (lambda x: x) if key is None else key
    slots = {}
    labels = [slots.setdefault(project(x), len(slots)) for x in source]
    if fail_at is not None:
        assert labels.index(labels[fail_at]) == fail_at

    # Several distinct keys deliberately produce equal or false-valued answers.
    def value(label):
        if label < 5:
            return (None, False, 0, "", b"")[label]
        return ("value", label)

    observed = []

    def operation(item):
        observed.append(item)
        label = slots[project(item)]
        if fail_at is not None and label == labels[fail_at]:
            raise error
        return value(label)

    for _ in range(2 if repeat else 1):
        observed.clear()
        try:
            output = run(operation, items, key)
        except Exception as exc:
            if error is None or not (exc is error or
                    isinstance(error, StopIteration) and isinstance(exc, RuntimeError)):
                raise
            assert observed and observed[-1] is source[fail_at]
        else:
            assert error is None, "callback exception was swallowed"
            answers, count = output
            assert type(answers) is list and len(answers) == len(source)
            assert type(count) is int and count == len(observed)
            for got, label in zip(answers, labels):
                expected = value(label)
                assert type(got) is type(expected) and got == expected

        assert len(items) == len(source) and all(a is b for a, b in zip(items, source))
        if snapshot is not None:
            assert items == snapshot, "projected input changed"

        # Embed the actual calls as an identity subsequence of the original
        # positions. The earliest eligible occurrence is always safe because
        # a repeated reference has the same stable key. Every first is required.
        used = set()
        cursor = 0
        end = len(source) if fail_at is None else fail_at + 1
        for i in range(end):
            if cursor < len(observed) and observed[cursor] is source[i]:
                cursor += 1
            else:
                assert labels[i] in used, ("missed first occurrence", i)
            used.add(labels[i])
        assert cursor == len(observed), "extra, out-of-order or synthesized call"


def _rows(labels):
    return [{"data": [label, i], "note": str(i)} for i, label in enumerate(labels)]


def exercise(run):
    """Exercise a batch function with direct and projected keys."""
    if not __debug__:
        raise RuntimeError("enable assertions for the order checks")

    _check(run, [], repeat=True)
    _check(run, [], _project)
    _check(run, [None, None, True, 1, 1.0, False, 0, -0.0, (1,), (True,), b"", ""])
    a, b = float("nan"), float("nan")
    _check(run, [a, a, b, a, b, None, 1, True, 0, b, a] * 7, repeat=True)
    _check(run, _rows([a, b, a, a, b, b, a] * 8), _project, repeat=True)

    # Equal rows can have unequal projected keys. The projection distinguishes
    # booleans from integers even though Python compares True equal to 1.
    equal_rows = [[x] for x in [True, 1, False, 0] * 32]
    _check(run, equal_rows, lambda row: (type(row[0]) is bool, row[0]), repeat=True)

    for n in (1, 2, 3, 7, 15, 31, 65, 129):
        _check(run, [_Collision(i, i) for i in range(n)])
        _check(run, [_Collision(i % 11, i) for i in range(n)], repeat=True)
        _check(run, _rows([_Collision(i % 7, i) for i in range(n)]), _project)

    for boundary in (4, 8, 16, 24, 32, 48, 64, 96, 128, 192, 256, 512, 1024):
        for n in (boundary-1, boundary, boundary+1):
            _check(run, _rows([0]*n), _project)
            _check(run, _rows([i if i < n//2 else i % 5 for i in range(n)]), _project)
            _check(run, _rows([i % 3 if i < n//2 else i for i in range(n)]), _project)
            _check(run, [f"value-{i % 19:03d}" for i in range(n)])

    pattern = list(range(100)) + [1]*400 + list(range(65, 220)) + [3, 4, 5]*100
    _check(run, _rows(pattern), _project, repeat=True)
    _check(run, _rows(pattern[::-1]), _project)
    for at in (0, 1, 7, 16, 31, 32, 64, 129, 513):
        labels = [i % 11 for i in range(at)] + [-1] + list(range(20, 36))
        for kind in (KeyError, IndexError, TypeError, ValueError, RuntimeError, StopIteration):
            _check(run, _rows(labels), _project, fail_at=at, error=kind("stop"))
            direct = [f"value-{i:04d}" for i in labels]
            _check(run, direct, fail_at=at, error=kind("stop"))
        unique = [f"position-{i}" for i in range(at+4)]
        _check(run, unique, fail_at=at, error=StopIteration("stop"))


class _Opaque:
    """Valid keys need no ordering, representation or useful __ne__."""

    def __init__(self, label):
        self.label = label

    def __eq__(self, other):
        return isinstance(other, _Opaque) and self.label == other.label

    def __ne__(self, other):
        return True

    def __hash__(self):
        return hash(self.label)

    def __repr__(self):
        raise AssertionError("attempted to format a key")


def _frontier(labels, fail_at=None):
    """Make projections and expensive calls visible at phase boundaries."""
    rows = _rows(labels)
    projected, calls = [], []
    failure = ArithmeticError("stop")

    def key(row):
        label, pos = row["data"]
        projected.append(pos)
        return label

    def operation(row):
        label, pos = row["data"]
        assert rows[pos] is row
        calls.append(pos)
        if pos == fail_at:
            raise failure
        return label, sum(range(180))

    try:
        output, count = run(operation, rows, key)
    except ArithmeticError as exc:
        assert exc is failure and calls[-1] == fail_at
    else:
        assert fail_at is None and count == len(calls)
        assert output == [(label, sum(range(180))) for label in labels]

    end = len(labels) if fail_at is None else fail_at + 1
    assert calls == sorted(set(calls)) and all(i < end for i in calls)
    assert projected == sorted(set(projected)) and all(i < end for i in projected)
    assert {labels.index(label) for label in set(labels[:end])}.issubset(calls)


def main():
    exercise(run)
    for labels in (
        [i % 37 for i in range(2067)],
        [i // 32 for i in range(913)] + list(range(80, 171)),
        list(range(81)) + [i % 11 for i in range(1803)] + list(range(140, 191)),
        [i % 13 for i in range(785)] + [i % 17 for i in range(811)],
        [0] * 31 + [1] * 47 + [0] * 64 + list(range(2, 150)),
    ):
        _check(run, [_Opaque(x) for x in labels])
        _frontier(labels)
        for at in (16, 65, 128, len(labels) - 1):
            _frontier(labels[:at] + [-1] + labels[at+1:], at)
    print("Ordered results, real call counts and exception boundaries passed.")


if __name__ == "__main__":
    main()
