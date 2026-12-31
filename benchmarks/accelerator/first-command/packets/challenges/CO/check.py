"""Check paired batch prefixes, formula defects and independent answers."""

import ast
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


class InvalidFormula(ValueError):
    pass


def integer(value, lo=-10**6, hi=10**6):
    assert type(value) is int and lo <= value <= hi


def expression(kind, source, data):
    # Inspect syntax as data only. These checks cover the fixture language.
    assert type(data) is dict and source.isascii()
    try:
        call = ast.parse(source, mode="eval").body
    except SyntaxError as exc:
        raise InvalidFormula("syntax") from exc
    assert isinstance(call, ast.Call) and call.func.id == "sum"
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    names = [loop.target.id for loop in gen.generators]
    assert len(names) == len(set(names)) and not set(names).intersection(data)
    if kind == "sum":
        assert 1 <= len(data) <= 8
        for key, rows in data.items():
            assert key.isascii() and key.isidentifier() and type(rows) is list and len(rows) <= 16384
            for row in rows:
                assert type(row) is list and len(row) == 4
                for value in row:
                    integer(value)
        if {loop.iter.id for loop in gen.generators} != set(data):
            raise InvalidFormula("table")
        for node in ast.walk(gen):
            if isinstance(node, ast.Subscript):
                assert node.value.id in names and type(node.slice.value) is int
                if not 0 <= node.slice.value < 4:
                    raise InvalidFormula("field")
        if source == "sum(piece[0] * piece[1] - piece[2] for piece in parts)":
            return sum(x[0] * x[1] - x[2] for x in data["parts"])
        assert source == "sum(item[1] * band[1] for item in stock for band in rates if band[0] == item[0])"
        return sum(x[1] * y[1] for x in data["stock"] for y in data["rates"] if x[0] == y[0])

    assert kind == "ranges" and set(data) == {"n"}
    n = data["n"]
    integer(n, 0, 10**15)
    assert n <= 126
    if len(gen.generators) > 5:
        raise InvalidFormula("loops")
    if source == "sum(i*i*i for i in range(n))":
        return sum(i**3 for i in range(n))
    if source == "sum((j+1)*(k+1) for i in range(n) for j in range(i+1) for k in range(j+1))":
        return sum((j+1)*(k+1) for i in range(n) for j in range(i+1) for k in range(j+1))
    assert source == ("sum(e+1 for a in range(n) for b in range(a+1) for c in range(b+1) "
                      "for d in range(c+1) for e in range(d+1))")
    assert n == 4
    return sum(e+1 for a in range(n) for b in range(a+1) for c in range(b+1)
               for d in range(c+1) for e in range(d+1))


def calculate(job):
    assert type(job) is list and len(job) == 3
    kind, source, data = job
    assert type(kind) is str and type(source) is str
    if kind in ("sum", "ranges"):
        return expression(kind, source, data)
    assert source == "" and type(data) is list and len(data) == 3
    if kind == "step":
        state, schedule, ticks = data
        assert type(state) is list and 1 <= len(state) <= 16
        assert type(schedule) is list and 1 <= len(schedule) <= 16
        integer(ticks, 0, 10**15)
        assert ticks <= 3
        for x in state:
            integer(x)
        for phase in schedule:
            assert type(phase) is list and len(phase) == len(state)
            for row in phase:
                assert type(row) is list and len(row) == len(state) + 1
                for value in row:
                    integer(value)
        for i in range(ticks):
            state = [sum(x*y for x, y in zip(row, state + [1]))
                     for row in schedule[i % len(schedule)]]
            assert all(x.bit_length() <= 300 for x in state)
        return state

    assert kind == "walk" and all(type(item) is list for item in data)
    nxt, costs, requests = data
    assert 1 <= len(nxt) == len(costs) <= 200000 and len(requests) <= 200000
    for dest in nxt:
        integer(dest, 0, len(nxt) - 1)
    for amount in costs:
        integer(amount)
    result = []
    for pair in requests:
        assert type(pair) is list and len(pair) == 2
        pos, count = pair
        integer(pos, 0, len(nxt) - 1)
        integer(count, 0, 10**15)
        jump, price = nxt, costs
        total = 0
        while count:
            if count & 1:
                total += price[pos]
                pos = jump[pos]
            count >>= 1
            price = [price[i] + price[j] for i, j in enumerate(jump)]
            jump = [jump[j] for j in jump]
        result.append([pos, total])
    return result


def unique(pairs):
    table = dict(pairs)
    assert len(table) == len(pairs)
    return table


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8 and examples == cases()
    matched = {"field": ("rates", "field"), "unclosed": ("nested", "syntax"),
               "stale": ("reuse", "table"), "depth": ("quota", "loops")}
    batches = {}
    good = mixed = 0
    for entry in examples:
        assert type(entry) is tuple and len(entry) == 3
        label, raw, expected = entry
        assert label.isascii() and label.isalpha() and label.islower() and label not in batches
        assert type(raw) is bytes and raw.isascii() and 0 < len(raw) < 40960
        assert b"\r" not in raw.replace(b"\r\n", b"")
        lines = raw.splitlines()
        assert 1 <= len(lines) <= 128 and all(lines)
        jobs = [json.loads(line, object_pairs_hook=unique) for line in lines]
        batches[label] = jobs
        replies, defects = [], []
        for i, job in enumerate(jobs):
            try:
                replies.append(calculate(job))
            except InvalidFormula as exc:
                defects.append((i, str(exc)))
        if label in matched:
            assert expected is None and len(jobs) >= 3
            assert defects == [(len(jobs)-1, matched[label][1])]
        else:
            assert type(expected) is bytes and not defects
            output = b"".join(json.dumps(answer, separators=(",", ":")).encode("ascii") + b"\n"
                              for answer in replies)
            assert output == expected, label
            good += 1
            mixed += int({job[0] for job in jobs} == {"walk", "step", "ranges", "sum"})
    assert good == 4 and mixed >= 2
    for bad, (valid, _) in matched.items():
        original, altered = batches[valid], batches[bad]
        assert original[:-1] == altered[:-1]
        assert original[-1][::2] == altered[-1][::2] and original[-1][1] != altered[-1][1]
    print("Paired fixtures verified.")


if __name__ == "__main__":
    main()
