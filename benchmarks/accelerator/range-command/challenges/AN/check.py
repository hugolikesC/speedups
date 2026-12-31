"""Validate the restricted notation and cross-check all eight totals."""

import os
import sys
from fractions import Fraction
from keyword import iskeyword
from math import comb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def number(word):
    assert word.isdigit() and (word == "0" or word[0] != "0")
    return int(word)


def bounds(headers, params, used):
    names, rows = [], []
    for header in headers:
        name, stop = header.split(" in range(")
        assert len(name) == 1 and name.isalpha() and stop.endswith(")")
        assert name not in names and name not in params
        offset = None
        factors = [0] * len(names)
        for term in stop[:-1].split("+"):
            term = term.strip()
            if term in params or term.isdigit():
                assert offset is None
                if term in params:
                    used.add(term)
                    offset = params[term]
                else:
                    offset = number(term)
                assert 0 <= offset <= 10**15
                continue
            multiplier, star, variable = term.rpartition("*")
            k = number(multiplier.strip()) if star else 1
            index = names.index(variable.strip())
            factors[index] += k
            assert 1 <= k <= factors[index] <= 8
        rows.append((offset or 0, *factors))
        names.append(name)
    return names, rows


def add(dst, src, scale):
    for powers, value in src.items():
        dst[powers] = dst.get(powers, 0) + scale * value


def product(left, right):
    result = {}
    for p, a in left.items():
        for q, b in right.items():
            key = tuple(x + y for x, y in zip(p, q))
            result[key] = result.get(key, 0) + a*b
    return result


def unit(size, index):
    return (0,)*index + (1,) + (0,)*(size-index-1)


def expression(text, names, params, used):
    # Read arithmetic tokens as polynomial coefficients, never Python code.
    for symbol in "()+-*":
        text = text.replace(symbol, " " + symbol + " ")
    tokens = iter(text.split() + [""])
    token = next(tokens)
    priority = {"+": 1, "-": 1, "*": 2}

    def read(level):
        nonlocal token
        if token == "(":
            token = next(tokens)
            poly, degree, depth, size = read(1)
            assert token == ")"
        elif token in names:
            poly = {unit(len(names), names.index(token)): 1}
            degree, depth, size = 1, 1, 1
        else:
            depth = size = 1
            if token in params:
                used.add(token)
                value = params[token]
            elif token == "-":
                value = -number(next(tokens))
                depth = size = 2
            else:
                value = number(token)
            assert abs(value) <= 10**6
            poly, degree = {(0,)*len(names): value}, 0
        token = next(tokens)
        while priority.get(token, 0) >= level:
            op = token
            token = next(tokens)
            rhs, d, h, length = read(priority[op] + 1)
            depth = max(depth, h) + 1
            size += length + 1
            if op == "*":
                poly = product(poly, rhs)
                degree += d
            else:
                add(poly, rhs, 1 if op == "+" else -1)
                degree = max(degree, d)
        return poly, degree, depth, size

    poly, degree, depth, size = read(1)
    assert not token and degree + len(names) <= 10
    assert depth <= 24 and size <= 63
    return poly


def total(poly, rows):
    # Telescope (x+1)^(p+1) - x^(p+1) to solve for each power sum.
    for offset, *coefficients in reversed(rows):
        dim = len(coefficients)
        zero = (0,)*dim
        stop = {unit(dim, i): c for i, c in enumerate(coefficients) if c}
        if offset:
            stop[zero] = offset
        power = {zero: 1}
        sums = []
        for p in range(1 + max((key[-1] for key in poly), default=0)):
            power = product(power, stop)
            residual = power.copy()
            for j, previous in enumerate(sums):
                add(residual, previous, -comb(p+1, j))
            sums.append({k: Fraction(v, p+1) for k, v in residual.items() if v})
        result = {}
        for key, coefficient in poly.items():
            add(result, product({key[:-1]: coefficient}, sums[key[-1]]), 1)
        poly = {key: value for key, value in result.items() if value}
    return poly.get((), 0)


def main():
    items = cases()
    assert type(items) is tuple and len(items) == 8
    labels, sources = set(), set()
    deep = large = 0
    empty = combined = signed = False
    for item in items:
        assert type(item) is tuple and len(item) == 4
        label, source, params, expected = item
        assert type(label) is str and label.isascii() and label.islower()
        assert all(part.isalpha() for part in label.split("-"))
        assert type(source) is str and source.isascii() and source.isprintable()
        assert source.startswith("sum(") and source.endswith(")") and len(source) <= 1024
        assert label not in labels and source not in sources
        labels.add(label)
        sources.add(source)
        assert type(params) is dict and type(expected) is int
        for word, value in params.items():
            assert type(word) is str and word.isascii() and word.isalnum()
            assert word[0].isalpha() and not iskeyword(word)
            assert word not in ("sum", "range") and type(value) is int
        formula, *headers = source[4:-1].split(" for ")
        assert 1 <= len(headers) <= 5
        used = set()
        names, rows = bounds(headers, params, used)
        poly = expression(formula, names, params, used)
        assert used == params.keys()
        assert total(poly, rows) == expected, label
        deep += len(rows) == 5
        large += rows[0][0] == 10**15
        empty |= rows[0][0] > 0 and any(row[0] == 0 for row in rows[1:])
        combined |= any(sum(c > 0 for c in row[1:]) >= 2 for row in rows)
        signed |= expected < 0
    assert deep >= 2 and large >= 2 and empty and combined and signed
    print("All eight inputs and exact totals verified.")


if __name__ == "__main__":
    main()
