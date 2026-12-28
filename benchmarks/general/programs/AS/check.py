"""Independent replay and bounded checks. Run python3 -B check.py."""

from random import Random
from unittest.mock import patch

import trial


def _value(kind, row, mode):
    if kind == "copy":
        if mode:
            return sum(c != 32 for c in row)
        return sum(c != 32 and (i == 0 or row[i - 1] == 32)
                   for i, c in enumerate(row))
    if kind == "levels":
        return sorted(row)[-1 if mode else 0]
    bits = bin(row)[2:]
    return len(bits) if mode and row else bits.count("1")


def _oracle(payload):
    kind, records, requests = payload
    result = []
    for mode, edits, lo, hi in requests:
        for start, change in edits:
            records = records[:start] + change + records[start + len(change):]
        result.append(bytes(_value(kind, records[i], mode) for i in range(lo, hi)))
    return tuple(result)


def _allowed(x, depth=0):
    if type(x) is tuple:
        return depth < 12 and all(_allowed(a, depth + 1) for a in x)
    if type(x) is int:
        return x.bit_length() <= 256
    if type(x) is str:
        return x.isascii()
    return type(x) in (bytes, bool) or x is None


def _required(payload):
    # Count first visits per mode and position since the last write.
    _, rows, requests = payload
    visits = [set() for _ in rows]
    count = 0
    for mode, edits, lo, hi in requests:
        for start, patch in edits:
            for i in range(start, start + len(patch)):
                visits[i].clear()
        for i in range(lo, hi):
            if mode not in visits[i]:
                count += 1
                visits[i].add(mode)
    return count


def _checked(payload, report=False):
    assert _allowed(payload) and len(repr(payload)) < 1024 ** 2
    expected = _oracle(payload)
    calls = []
    for method in (trial.direct, trial.strong, trial.optimized):
        result = method(payload)
        assert type(result) is tuple and all(type(v) is bytes for v in result)
        assert result == expected and len(repr(result)) < 1024 ** 2
        if report:
            count = 0

            def counted(fn):
                def evaluate(record):
                    nonlocal count
                    count += 1
                    return fn(record)
                return evaluate

            views = tuple(counted(f) for f in trial._views(payload[0]))
            with patch.object(trial, "_views", lambda kind: views):
                assert method(payload) == expected
            calls.append(count)
    if report:
        assert calls[2] == _required(payload)
    return tuple(calls)


def _edges():
    for kind in ("copy", "levels", "bitmap"):
        _checked((kind, (), ()))
        _checked((kind, (), ((0, ((0, ()),), 0, 0),)))
    for kind, zero, full in (("copy", b"  ", b"a" * 255),
                              ("levels", b"\0", b"\xff"),
                              ("bitmap", 0, (1 << 255) - 1)):
        n = 97
        sequence = [
            (0, (), 0, n), (1, (), 0, n),
            (1, ((31, (full, full, full)),), 0, 0),
            (0, ((32, (zero,)),), 32, 33),
            (1, ((0, (full,)), (96, (full,))), 0, n),
            (0, ((31, (zero, full)), (32, (zero, zero))), 30, 35),
            (1, ((0, (full,) * n),), 49, 81),
            (0, (), 0, n), (1, (), 0, n),
            (0, tuple((i, (zero,)) for i in range(0, n, 2)), 0, n),
            (1, (), 0, n),
        ]
        _checked((kind, (zero,) * n, tuple(sequence)), report=True)


def _stress(seed):
    rng = Random(seed)
    for n in (1, 31, 32, 33, 129):
        requests = []
        for step in range(80):
            edits = []
            for _ in range(step % 5):
                size = int((n + 1) * rng.random())
                start = int((n - size + 1) * rng.random())
                edits.append((start, tuple(int(256 * rng.random()) for _ in range(size))))
            lo = int((n + 1) * rng.random())
            hi = lo + int((n - lo + 1) * rng.random())
            requests.append((int(2 * rng.random()), tuple(edits), lo, hi))
        _checked(("bitmap", (0,) * n, tuple(requests)))


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    _edges()
    saved = []
    first = trial.cases(1)
    for seed in (1, 2):
        _stress(seed)
        cases = trial.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        assert cases == trial.cases(seed)
        for name, payload in cases.items():
            if seed == 2:
                assert payload != first[name]
            counts = _checked(payload, report=True)
            print(seed, name, "direct/strong/optimized row calls", counts)
            saved.append((trial.optimized(payload), _oracle(payload)))
    for old, expected in saved:
        assert old == expected
    print("ok")


if __name__ == "__main__":
    main()
