"""Independently decode and recompute the eight mixed input streams."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def unique_object(pairs):
    result = dict(pairs)
    assert len(result) == len(pairs)
    return result


def bounded(values):
    return all(type(v) is int and abs(v) <= 1_000_000 for v in values)


def apply(matrix, vector):
    result = [sum(a * b for a, b in zip(row, vector)) for row in matrix]
    assert max(v.bit_length() for v in result) <= 300
    return result


def compose(left, right):
    columns = list(zip(*right))
    return [apply(columns, row) for row in left]


def step(data):
    state, schedule, ticks = data
    d = len(state)
    assert type(state) is list and bounded(state)
    assert type(schedule) is list and 1 <= len(schedule) <= 16
    for matrix in schedule:
        assert type(matrix) is list and len(matrix) == d
        for row in matrix:
            assert type(row) is list and bounded(row)
            if len(row) != d + 1:
                raise ValueError("rowwidth")
    if not 1 <= d <= 16:
        raise ValueError("oversize")
    assert type(ticks) is int and ticks <= 10**15
    if ticks < 0:
        raise ValueError("negative")
    if ticks <= 100:
        for i in range(ticks):
            state = apply(schedule[i % len(schedule)], state + [1])
        return state

    # For long runs use ordinary homogeneous matrices and repeated squaring.
    one = [0] * d + [1]
    power = schedule[0] + [one]
    for matrix in schedule[1:]:
        power = compose(matrix + [one], power)
    cycles, rest = divmod(ticks, len(schedule))
    vector = state + [1]
    while cycles:
        if cycles & 1:
            vector = apply(power, vector)
        cycles //= 2
        if cycles:
            power = compose(power, power)
    for matrix in schedule[:rest]:
        vector = apply(matrix + [one], vector)
    return vector[:-1]


def walk(data):
    nxt, cost, queries = data
    n = len(nxt)
    assert type(nxt) is type(cost) is type(queries) is list
    assert 1 <= n <= 200_000 and len(cost) == n and bounded(cost)
    assert all(type(v) is int and 0 <= v < n for v in nxt)
    assert len(queries) <= 200_000
    answers = []
    for query in queries:
        assert type(query) is list and len(query) == 2
        x, ticks = query
        assert type(x) is type(ticks) is int and 0 <= ticks <= 10**15
        if not 0 <= x < n:
            raise ValueError("badstart")
        jump, charge = nxt, cost
        value = 0
        while ticks:
            if ticks & 1:
                value += charge[x]
                x = jump[x]
            ticks //= 2
            charge = [v + charge[y] for v, y in zip(charge, jump)]
            jump = [jump[y] for y in jump]
        answers.append([x, value])
    return answers


def answer(job):
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is type(source) is str
    assert kind.isascii() and source.isascii()
    if kind in ("step", "walk"):
        assert source == "" and type(data) is list and len(data) == 3
        return step(data) if kind == "step" else walk(data)

    # Match the two known forms in each family without executing source text.
    assert type(data) is dict
    if kind == "ranges":
        assert set(data) == {"n"}
        n = data["n"]
        assert type(n) is int and 0 <= n <= 10**15
        if source == "sum(2*k+1 for k in range(n))":
            return n * (1 + (2 * n - 1)) // 2
        assert source == "sum(i-j+1 for i in range(n) for j in range(i+1))"
        assert n <= 10
        return sum(i - j + 1 for i in range(n) for j in range(i + 1))

    assert kind == "sum" and 1 <= len(data) <= 8
    for table in data.values():
        assert type(table) is list and len(table) <= 16384
        assert all(type(row) is list and len(row) == 4 and bounded(row) for row in table)
    if source == "sum(unit[0]*unit[1]*unit[2]*unit[3] for unit in costs)":
        assert set(data) == {"costs"}
        return sum(a * b * c * d for a, b, c, d in data["costs"])
    assert source == "sum(job[1]*part[2]+job[3] for job in orders for part in supplies if part[0]==job[0])"
    assert set(data) == {"orders", "supplies"}
    return sum(order[1] * supply[2] + order[3] for order in data["orders"]
               for supply in data["supplies"] if order[0] == supply[0])


def main():
    fixtures = cases()
    assert type(fixtures) is tuple and len(fixtures) == 8 and fixtures == cases()
    labels = set()
    valid = mixed = late = 0
    widths = set()
    endings = set()
    for fixture in fixtures:
        assert type(fixture) is tuple and len(fixture) == 3
        label, raw, expected = fixture
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) < 40 * 1024
        sep = b"\r\n" if b"\r" in raw else b"\n"
        endings.add((sep, raw.endswith(sep)))
        lines = raw.removesuffix(sep).split(sep)
        assert 1 <= len(lines) <= 128
        failures, results, kinds = [], [], set()
        for i, line in enumerate(lines):
            assert line and b"\n" not in line and b"\r" not in line
            job = json.loads(line, object_pairs_hook=unique_object)
            try:
                result = answer(job)
            except ValueError as problem:
                assert problem.args == (label,)
                failures.append(i)
                continue
            results.append(result)
            kinds.add(job[0])
            if job[0] == "step" and expected is not None:
                widths.add(len(job[2][0]))
        if expected is None:
            assert len(failures) == 1
            late += failures[0] == len(lines) - 1 and len(lines) >= 3
        else:
            assert type(expected) is bytes and len(expected) < 40 * 1024 and not failures
            calculated = "".join(json.dumps(v, separators=(",", ":")) + "\n" for v in results)
            assert expected == calculated.encode("ascii"), label
            valid += 1
            mixed += kinds == {"sum", "ranges", "walk", "step"}
    assert valid == 4 and mixed >= 2 and late >= 2
    assert widths == set(range(1, 17)) and len(endings) == 4
    print("Eight independent batch checks passed")


if __name__ == "__main__":
    main()
