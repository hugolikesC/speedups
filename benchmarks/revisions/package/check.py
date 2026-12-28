"""Small offline tests. Never open the new applications or read a clock."""
import contextlib
from io import StringIO
from pathlib import Path
import random
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark as q
from tables import stats, render


def exercise(ctor):
    def distinct(data):
        return (data.count(b"z"), data[:2], data[-2:])

    def append(a, b):
        return a[0] + b[0], (a[1] + b[1])[:2], (a[2] + b[2])[-2:]

    rng = random.Random(2)
    docs = [rng.randbytes(24576)]
    for i in range(58):
        old = docs[-1]
        if i % 11 == 0:
            data = rng.randbytes(24000)
        elif i % 7 == 0:
            data = old
        else:
            k = rng.randrange(len(old))
            data = old[:k] + b"z" + old[k+2:]
        docs.append(data)
    sample = (distinct, append, docs)
    q.t.need(q.validator.validate(sample) == [distinct(x) for x in docs], "toy oracle")
    return q.collect("fresh/toy/2", sample, None, distinct, "measure", ctor)


def invalid(f, *args):
    try:
        f(*args)
    except (AssertionError, TypeError, ValueError):
        return
    raise AssertionError("invalid record accepted")


def main():
    for i in range(100):
        schedule = q.orders(str(i))
        for col in zip(*schedule):
            assert q.Counter(col) == {k: 2 for k in q.METHODS}
        assert q.Counter((a, b) for row in schedule for a, b in zip(row, row[1:])) == {
            (a, b): 2 for a in q.METHODS for b in q.METHODS if a != b}
    q.t.module(q.HERE.parent, "AA/audit.py").exercise(q.subject.SnapshotReducer)
    ticks = iter(range(100000))
    with patch.object(q.previous, "perf_counter_ns", lambda: next(ticks)):
        row = exercise(q.makers())
        assert next(ticks) == 108
    q.validate_clocks(row["ns"], "toy")
    bad = row["ns"] | {"V": [[True, 1]] * 8}
    invalid(q.validate_clocks, bad, "toy")
    invalid(q.validate_clocks, row["ns"] | {"V": [[1, 2]] * 8}, "toy")
    invalid(q.validate_clocks, row["ns"] | {"V": []}, "toy")
    assert stats([row], "V", 0)[3:7] == ("1.0000", 0, 1, 0)
    row["ns"]["V"] = [[6, 1]] * 8
    assert stats([row], "V", 0)[3:7] == ("3.0000", 1, 0, 0)
    buffer = StringIO()
    with contextlib.redirect_stdout(buffer):
        render({"toy": {group + "/job": row for group in q.GROUPS}})
    assert "fresh/job" in buffer.getvalue()
    assert "3.0000" in buffer.getvalue()
    print("Synthetic checks passed", q.t.fingerprint(row))


if __name__ == "__main__":
    main()
