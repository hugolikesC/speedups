"""Inspect the fixed text as data and verify totals independently."""

from keyword import iskeyword
from math import comb, prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


LIMIT = 10**15


def decimal(text):
    assert text.isdecimal() and (text == "0" or text[0] != "0")
    return int(text)


def expression_shape(text, names, params):
    # Only compute size, depth and degree. Never evaluate the source.
    for mark in "()+-*":
        text = text.replace(mark, " " + mark + " ")
    words = text.split()
    used = set()
    pos = 0
    priority = {"+": 1, "-": 1, "*": 2}

    def shape(level):
        nonlocal pos
        word = words[pos]
        pos += 1
        size = depth = 1
        degree = 0
        if word == "(":
            size, depth, degree = shape(1)
            assert words[pos] == ")"
            pos += 1
        elif word in names:
            degree = 1
        elif word in params:
            assert abs(params[word]) <= 10**6
            used.add(word)
        else:
            if word == "-":
                word = words[pos]
                pos += 1
                size = depth = 2
            assert decimal(word) <= 10**6
        while pos < len(words) and priority.get(words[pos], 0) >= level:
            op = words[pos]
            pos += 1
            count, height, power = shape(priority[op] + 1)
            size += count + 1
            depth = max(depth, height) + 1
            degree = degree + power if op == "*" else max(degree, power)
        return size, depth, degree

    size, depth, degree = shape(1)
    assert pos == len(words) and used == set(params)
    assert size <= 63 and depth <= 24 and degree + len(names) <= 10


def inspect(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    assert type(params) is dict
    for key, value in params.items():
        assert type(key) is str and key.isascii() and key.isalpha() and not iskeyword(key)
        assert type(value) is int
    text, *clauses = source[4:-1].split(" for ")
    assert 1 <= len(clauses) <= 5
    names, rows = [], []
    for clause in clauses:
        name, stop = clause.split(" in range(")
        assert len(name) == 1 and name.isalpha() and name not in names and name not in params
        assert stop.endswith(")")
        row = [0] * (len(names) + 1)
        offset_seen = False
        for part in stop[:-1].split("+"):
            if part.isdecimal():
                assert not offset_seen
                row[0] = decimal(part)
                offset_seen = True
            else:
                weight = 1
                if "*" in part:
                    factor, part = part.split("*")
                    weight = decimal(factor)
                assert 1 <= weight <= 8 and part in names
                row[1 + names.index(part)] += weight
        assert row[0] <= LIMIT and all(c <= 8 for c in row[1:])
        rows.append(tuple(row))
        names.append(name)
    expression_shape(text, names, params)
    return tuple(rows)


def racks(credit):
    # Each cumulative quantity has degree at most four in the rack count.
    # Recover its Newton coefficients from the first five totals.
    area, error = [0], [0]
    for i in range(4):
        slots = range(-4*i, 4*i+1)
        area.append(area[-1] + len(slots)**2)
        error.append(error[-1] + sum(k*k - credit for k in slots))

    def extend(values):
        total = 0
        for degree in range(len(values)):
            total += values[0] * comb(LIMIT, degree)
            values = [b-a for a, b in zip(values, values[1:])]
        return total

    return extend(area), extend(error)


def stages():
    # Collapse the slot loop by its triangular sums.
    adjustment = volume = 0
    for a in range(4):
        for b in range(a+1):
            for c in range(b+2*a):
                for d in range(c+b+1):
                    q = 1+d+3*c+2*b
                    adjustment += (a-b)*(q*(q-1)//2 - c*q) - 3*d*q
                    volume += (a+1)*(b+1)*(c+1)*(d+1)*q*(q+1)//2
    return adjustment, volume


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels, sources, rows, answers = set(), set(), [], []
    for example in examples:
        assert type(example) is tuple and len(example) == 4
        label, source, params, answer = example
        assert type(label) is str and label.isascii() and len(label) <= 24
        assert all(w.isalpha() and w.islower() for w in label.split("-"))
        assert label not in labels and source not in sources and type(answer) is int
        labels.add(label)
        sources.add(source)
        rows.append(inspect(source, params))
        answers.append(answer)
    assert rows[0] == rows[1] and rows[2] == rows[3]
    assert rows[4][0] == (1,)
    assert tuple(row[:1] + row[2:] for row in rows[4][1:]) == rows[5]
    assert rows[6][1:] == rows[7][1:]
    assert sum(len(r) == 5 for r in rows) >= 2
    assert sum(r[0] == (LIMIT,) for r in rows) >= 2
    assert tuple(answers[:2]) == racks(examples[1][2]["credit"])
    assert tuple(answers[2:4]) == stages()
    assert answers[4] == prod(range(LIMIT-3, LIMIT+1)) // 24
    assert answers[5] == prod(range(LIMIT-9, LIMIT+1)) // 5040
    assert answers[6] == 0
    assert answers[7] == -(3*LIMIT**2 + 55*LIMIT + 254) // 2
    print("All eight totals and four bound relationships checked.")


if __name__ == "__main__":
    main()
