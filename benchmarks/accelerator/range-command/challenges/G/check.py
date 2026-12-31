"""Validate syntax as text and check the totals using separate mathematics."""

from keyword import iskeyword
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def decimal(token):
    assert token.isdigit() and (token == "0" or not token.startswith("0"))
    return int(token)


def expression_shape(text, names, params, used):
    # Only compute degree, depth and size. No expression is executed.
    for mark in "()+-*":
        text = text.replace(mark, " " + mark + " ")
    tokens = text.split()
    pos = 0
    precedence = {"+": 1, "-": 1, "*": 2}

    def parse(minimum):
        nonlocal pos
        token = tokens[pos]
        pos += 1
        if token == "(":
            degree, height, nodes = parse(1)
            assert tokens[pos] == ")"
            pos += 1
        else:
            degree, height, nodes = 0, 1, 1
            if token == "-":
                assert decimal(tokens[pos]) <= 1_000_000
                pos += 1
            elif token in names:
                degree = 1
            elif token in params:
                used.add(token)
                assert abs(params[token]) <= 1_000_000
            else:
                assert decimal(token) <= 1_000_000
        while pos < len(tokens) and precedence.get(tokens[pos], 0) >= minimum:
            op = tokens[pos]
            pos += 1
            d, h, size = parse(precedence[op] + 1)
            degree = degree + d if op == "*" else max(degree, d)
            height = 1 + max(height, h)
            nodes += 1 + size
        return degree, height, nodes

    result = parse(1)
    assert pos == len(tokens)
    return result


def inspect_case(label, source, params, expected):
    assert type(label) is str and label.isascii() and label.islower()
    assert all(word.isalpha() for word in label.split("-"))
    assert type(expected) is int and type(params) is dict
    for key, value in params.items():
        assert type(key) is str and key.isascii() and key[0].isalpha()
        assert key.isidentifier() and not iskeyword(key) and type(value) is int
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    expr, *clauses = source[4:-1].split(" for ")
    assert 1 <= len(clauses) <= 5
    names, bounds, used = [], [], set()
    for clause in clauses:
        name, stop = clause.split(" in range(")
        assert len(name) == 1 and name.isalpha() and name not in names and name not in params
        assert stop.endswith(")") and "(" not in stop and ")" not in stop[:-1]
        offset = None
        weights = [0] * len(names)
        for term in stop[:-1].replace(" ", "").split("+"):
            if "*" in term:
                multiplier, var = term.split("*")
                weight = decimal(multiplier)
                assert 1 <= weight <= 8
                weights[names.index(var)] += weight
            elif term in names:
                weights[names.index(term)] += 1
            else:
                assert offset is None
                if term in params:
                    offset = params[term]
                    used.add(term)
                else:
                    offset = decimal(term)
                assert 0 <= offset <= 10**15
        assert all(w <= 8 for w in weights)
        bounds.append((offset or 0, *weights))
        names.append(name)
    degree, height, nodes = expression_shape(expr, names, params, used)
    assert degree + len(names) <= 10 and height <= 24 and nodes <= 63
    assert used == set(params)
    return tuple(bounds)


def extrapolate(values, n):
    # Successive differences at zero are the binomial-basis coefficients.
    # One extra sample checks that the next difference vanishes.
    total = 0
    for order in range(len(values) - 1):
        total += comb(n, order) * values[0]
        values = tuple(y - x for x, y in zip(values, values[1:]))
    assert values == (0,)
    return total


def verify_totals(totals):
    n = 10**15
    # Use only short widths in these independent polynomial samples.
    travel = tuple(sum(7*(i+1) + 13*j for i in range(w) for j in range(2)) for w in range(4))
    assert extrapolate(travel, n) == totals["rack-travel"]
    strips = tuple(
        sum((i-1)*(j+1)**2 - 11 for i in range(3) for j in range(w)) for w in range(5)
    )
    assert extrapolate(strips, n-1) == totals["strip-balance"]
    moments = tuple(sum(i**8 for i in range(w)) for w in range(11))
    assert extrapolate(moments, n) == totals["sensor-moment"]
    rebates = tuple(
        sum(-7*a*b*c*e for a in (1,2) for b in range(1,w+1)
            for c in (1,2,3) for e in range(1,6))
        for w in range(4)
    )
    assert extrapolate(rebates, n-37) == totals["bundle-rebate"]
    lanes = tuple(
        sum(5*(e-b) + 13*(c+1) for a in range(2) for b in range(w)
            for c in range(3) for d in range(2) for e in range(2*a+b+3*c+d+1))
        for w in range(5)
    )
    assert extrapolate(lanes, n) == totals["lane-offset"]
    assert totals["closed-dock"] == 0
    assert totals["short-racks"] == 114 * 61 * 4 - (61 * 62 // 2) * 10
    assert totals["trim-waste"] == 37 * 38 - 8 * 37


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    assert all(type(item) is tuple and len(item) == 4 for item in data)
    assert len({case[0] for case in data}) == len({case[1] for case in data}) == 8
    bounds = {case[0]: inspect_case(*case) for case in data}
    assert sum(len(rows) == 5 for rows in bounds.values()) >= 2
    assert sum(rows[0] == (10**15,) for rows in bounds.values()) >= 2
    assert any(sum(w != 0 for w in row[1:]) >= 2 for rows in bounds.values() for row in rows)
    assert bounds["closed-dock"][1:3] == ((1, 0), (0, 0, 8))
    verify_totals({label: answer for label, _, _, answer in data})
    print("All eight shapes and independently derived totals matched.")


if __name__ == "__main__":
    main()
