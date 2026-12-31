"""A separate, nonexecuting checker for these eight fixture shapes."""

import json
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


class Invalid(Exception):
    pass


def distinct(pairs):
    result = dict(pairs)
    assert len(result) == len(pairs)
    return result


def integers(row, width):
    assert type(row) is list and len(row) == width
    assert all(type(x) is int and abs(x) <= 1000000 for x in row)


def joined(source, data):
    compare = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
               "!=": operator.ne, ">": operator.gt, ">=": operator.ge}
    assert type(data) is dict and 1 <= len(data) <= 8
    for table in data.values():
        assert type(table) is list and len(table) <= 16384
        for row in table:
            if len(row) != 4:
                raise Invalid("width")
            integers(row, 4)
    operators = [part.split()[1] for part in source.split(" if ")[1:]]
    if data.keys() == {"loads", "rates"}:
        op, = operators
        assert source == f"sum(u[1]*v[1] for u in loads for v in rates if v[0] {op} u[0])"
        test = compare[op]
        return sum(x[1] * y[1] for x in data["loads"] for y in data["rates"]
                   if test(y[0], x[0]))
    assert data.keys() == {"heads", "mids", "tails"}
    first, second = operators
    assert source == (f"sum(a[1]*b[1]*c[1] for a in heads for b in mids if b[2] {first} a[0] "
                      f"for c in tails if c[3] {second} b[2])")
    return sum(x[1] * y[1] * z[1] for x in data["heads"] for y in data["mids"]
               for z in data["tails"] if compare[first](y[2], x[0])
               and compare[second](z[3], y[2]))


def steps(data):
    state, schedule, ticks = data
    assert type(ticks) is int
    if ticks < 0:
        raise Invalid("ticks")
    assert ticks <= 10**15
    d = len(state)
    assert 1 <= d <= 16 and type(schedule) is list and 1 <= len(schedule) <= 16
    integers(state, d)
    for matrix in schedule:
        assert type(matrix) is list and len(matrix) == d
        for row in matrix:
            integers(row, d + 1)

    # Discover the short cycle in (phase, state) by explicit updates.
    phase, seen, history = 0, {}, []
    key = (phase, tuple(state))
    while key not in seen:
        assert len(history) < 32
        seen[key] = len(history)
        history.append(state)
        state = [sum(w * x for w, x in zip(row, state + [1]))
                 for row in schedule[phase]]
        assert all(abs(x).bit_length() <= 300 for x in state)
        phase = (phase + 1) % len(schedule)
        key = (phase, tuple(state))
    start = seen[key]
    index = ticks if ticks < start else start + (ticks - start) % (len(history) - start)
    return history[index]


def walk(data):
    nxt, cost, queries = data
    n = len(nxt)
    assert 1 <= n <= 200000 and all(0 <= x < n for x in nxt)
    integers(nxt, n)
    integers(cost, n)
    assert type(queries) is list and len(queries) <= 200000
    result = []
    for pair in queries:
        assert type(pair) is list and len(pair) == 2
        here, count = pair
        assert type(here) is type(count) is int and 0 <= count <= 10**15
        if not 0 <= here < n:
            raise Invalid("index")
        jumps = list(zip(nxt, cost))
        total = 0
        while count:
            if count & 1:
                here, increment = jumps[here]
                total += increment
            jumps = [(jumps[to][0], value + jumps[to][1]) for to, value in jumps]
            count >>= 1
        result.append([here, total])
    return result


def command(line):
    try:
        job = json.loads(line, object_pairs_hook=distinct)
    except json.JSONDecodeError as exc:
        assert exc.msg == "Extra data" and line[exc.pos:] == b"[]"
        raise Invalid("suffix") from exc
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is type(source) is str
    if kind == "sum":
        return kind, joined(source, data)
    if kind == "ranges":
        assert data == {"n": 4} and type(data["n"]) is int
        forms = ("sum(i-j+1 for i in range(n) for j in range(i))",
                 "sum(i-j+1 for i in range(n) for j in range(i+1))")
        extra = forms.index(source)
        return kind, sum(i - j + 1 for i in range(data["n"]) for j in range(i + extra))
    assert source == "" and type(data) is list and len(data) == 3
    assert kind in ("step", "walk")
    return kind, steps(data) if kind == "step" else walk(data)


def check():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8 and suite == cases()
    labels = set()
    valid = mixed = late = 0
    for item in suite:
        assert type(item) is tuple and len(item) == 3
        label, raw, expected = item
        assert type(label) is str and label.isascii() and label.islower()
        assert label.isidentifier() and label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and len(raw) < 40 * 1024
        clean = raw.replace(b"\r\n", b"\n")
        assert b"\r" not in clean
        lines = clean.removesuffix(b"\n").split(b"\n")
        assert 1 <= len(lines) <= 128 and all(line.strip() for line in lines)
        failures, answers, kinds = [], [], set()
        for index, line in enumerate(lines):
            try:
                kind, answer = command(line)
            except Invalid as error:
                assert str(error) == label
                failures.append(index)
            else:
                kinds.add(kind)
                answers.append(json.dumps(answer, separators=(",", ":")).encode("ascii"))
        if expected is None:
            assert len(failures) == 1
            late += len(lines) >= 3 and failures[0] == len(lines) - 1
        else:
            assert type(expected) is bytes and not failures
            assert expected == b"\n".join(answers) + b"\n", label
            valid += 1
            mixed += kinds == {"sum", "ranges", "step", "walk"}
    assert valid == 4 and mixed >= 2 and late >= 2
    print("Checks passed")


if __name__ == "__main__":
    check()
