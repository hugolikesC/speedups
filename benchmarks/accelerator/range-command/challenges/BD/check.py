"""Validate the restricted notation and check totals by separate identities."""

from keyword import iskeyword, issoftkeyword
from math import comb
from os.path import abspath, dirname
import sys


sys.path.insert(0, dirname(abspath(__file__)))
from stress import cases


def decimal(token):
    assert token.isdecimal() and (token == "0" or not token.startswith("0"))
    return int(token)


def expression_shape(text, names, params):
    # Read only grammar metadata. No Python parser or executable expression.
    for mark in "()+-*":
        text = text.replace(mark, " " + mark + " ")
    tokens = text.split()
    used = set()
    index = 0

    def parse(minimum):
        nonlocal index
        token = tokens[index]
        index += 1
        if token == "(":
            degree, size, depth = parse(1)
            assert tokens[index] == ")"
            index += 1
        else:
            size = depth = 1
            degree = 0
            if token in names:
                degree = 1
            elif token in params:
                used.add(token)
                assert abs(params[token]) <= 1000000
            else:
                if token == "-":
                    token = tokens[index]
                    index += 1
                assert decimal(token) <= 1000000
        while index < len(tokens) and tokens[index] != ")":
            op = tokens[index]
            assert op in ("+", "-", "*")
            precedence = 2 if op == "*" else 1
            if precedence < minimum:
                break
            index += 1
            d, count, height = parse(precedence + 1)
            degree = degree + d if op == "*" else max(degree, d)
            size += count + 1
            depth = max(depth, height) + 1
        return degree, size, depth

    degree, size, depth = parse(1)
    assert index == len(tokens) and used == set(params)
    assert degree + len(names) <= 10 and size <= 63 and depth <= 24


def bounds(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    assert type(params) is dict
    for key, value in params.items():
        assert type(key) is str and key.isascii() and key[0].isalpha() and key.isidentifier()
        assert type(value) is int
    head, *loops = source[4:-1].split(" for ")
    assert 1 <= len(loops) <= 5
    names = []
    rows = []
    for clause in loops:
        name, link, call = clause.strip().split(None, 2)
        assert len(name) == 1 and name.isalpha() and name not in names and name not in params
        assert link == "in" and call.startswith("range(") and call.endswith(")")
        offset = None
        coefficients = [0] * len(names)
        for term in call[6:-1].split("+"):
            term = term.strip()
            if term.isdecimal():
                assert offset is None
                offset = decimal(term)
            else:
                factor = 1
                if "*" in term:
                    literal, term = term.split("*")
                    factor = decimal(literal.strip())
                    term = term.strip()
                assert 1 <= factor <= 8 and term in names
                coefficients[names.index(term)] += factor
        assert offset is not None and 0 <= offset <= 10**15
        assert all(k <= 8 for k in coefficients)
        rows.append((offset, *coefficients))
        names.append(name)
    for word in (*names, *params):
        assert not iskeyword(word) and not issoftkeyword(word)
        assert word not in ("sum", "range")
    expression_shape(head, names, params)
    return tuple(rows)


def short_sections(rows, prefix=()):
    row = rows[len(prefix)]
    length = row[0] + sum(k * x for k, x in zip(row[1:], prefix))
    assert 0 <= length <= 32
    if len(prefix) + 1 == len(rows):
        yield prefix, length
    else:
        for i in range(length):
            yield from short_sections(rows, prefix + (i,))


def control(label, rows, params):
    n = rows[0][0]
    if label == "odd-fee":
        return 2 * params["unit"] * comb(n, 2) + (params["unit"] - params["fee"]) * n
    if label == "batch-widths":
        assert rows[1:] == ((1, 1),)
        widths_squared = comb(n + 2, 3) + 2 * comb(n + 2, 4)
        return params["cost"] * widths_squared + params["adjustment"] * comb(n + 1, 2)
    if label == "power-gap":
        # The increment has degree eight. Ten small prefix values determine
        # its degree-nine sum, without using the telescoped answer.
        column = [0]
        for i in range(9):
            a, b = (i + 1)**3, i**3
            column.append(column[-1] + (a - b) * (a * a + a * b + b * b))
        total = 0
        for k in range(10):
            total += comb(n, k) * column[0]
            column = [y - x for x, y in zip(column, column[1:])]
        return total
    if label == "empty-queue":
        assert rows[1] == (0, 0)
        return 0

    # For small cases eliminate the entire last axis using power sums.
    total = 0
    for prefix, m in short_sections(rows):
        if label == "tiered-lots":
            a, b, c, d = prefix
            constant = (a - b) * (c + 1) - d + params["margin"]
            subtotal = constant * comb(m + 1, 2) + 2 * comb(m + 1, 3)
            total += (a + 1) * (b + 2) * subtotal
        elif label == "lane-adjustment":
            u, v, w, x = prefix
            factor = (params["unit"] + u) - (v - (w - 1))
            total += factor * (m * (x + 4) - comb(m, 2))
        elif label == "paired-stock":
            a, b, c = prefix
            total += m * ((a + b) * c - a * b + 9) + comb(m, 2) * (c - a - b)
        else:
            assert label == "nested-credits"
            i, j = prefix
            total += m * (i - j - params["fee"] + 1) + comb(m, 2)
    return total


def check():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    assert all(type(case) is tuple and len(case) == 4 for case in data)
    assert len({case[0] for case in data}) == len({case[1] for case in data}) == 8
    shapes = []
    for label, source, params, expected in data:
        assert type(label) is str and label.isascii() and label.islower() and len(label) <= 40
        assert all(word.isalpha() for word in label.split("-"))
        assert type(expected) is int
        rows = bounds(source, params)
        shapes.append(rows)
        actual = control(label, rows, params)
        assert actual == expected, (label, expected, actual)
    assert sum(len(rows) == 5 for rows in shapes) >= 2
    assert sum(rows[0] == (10**15,) for rows in shapes) >= 2
    assert any(not any(row) for rows in shapes for row in rows[1:])
    assert any(sum(k != 0 for k in row[1:]) >= 2 for rows in shapes for row in rows)
    assert any(v < 0 for _, _, params, _ in data for v in params.values())
    print("All eight restricted sources and independent totals passed")


if __name__ == "__main__":
    check()
