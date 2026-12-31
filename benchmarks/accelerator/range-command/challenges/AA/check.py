"""Check syntax and mathematical controls without executing source strings."""

import os
import re
import sys
from itertools import combinations
from keyword import iskeyword
from math import comb

sys.path.insert(0, os.path.dirname(__file__))
from stress import cases


def decimal(word):
    return word.isdigit() and (word == "0" or word[0] != "0")


def dimensions(body, indices, params, used):
    """Parse only for degree, node count and depth."""
    tokens = list(re.finditer(r"[a-zA-Z][a-zA-Z0-9_]*|[0-9]+|[^ ]", body))
    precedence = {"+": 1, "-": 1, "*": 2}
    pos = 0

    def read(minimum):
        nonlocal pos
        token = tokens[pos]
        pos += 1
        word = token.group()
        if word == "(":
            degree, size, depth = read(1)
            assert tokens[pos].group() == ")"
            pos += 1
        else:
            size = depth = 1
            degree = 0
            if word == "-":
                assert token.end() == tokens[pos].start()
                word = tokens[pos].group()
                pos += 1
                assert decimal(word)
            if decimal(word):
                assert int(word) <= 10**6
            elif word in indices:
                degree = 1
            else:
                assert word in params and abs(params[word]) <= 10**6
                used.add(word)
        while pos < len(tokens):
            op = tokens[pos].group()
            if precedence.get(op, 0) < minimum:
                break
            pos += 1
            d, count, height = read(precedence[op] + 1)
            degree = degree + d if op == "*" else max(degree, d)
            size += count + 1
            depth = 1 + max(depth, height)
        return degree, size, depth

    result = read(1)
    assert pos == len(tokens)
    return result


def validate(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    assert type(params) is dict
    for name, value in params.items():
        assert type(name) is str and name.isascii() and name.isidentifier()
        assert name[0].isalpha() and not iskeyword(name) and name not in ("sum", "range")
        assert type(value) is int
    body, *clauses = source[4:-1].split(" for ")
    assert 1 <= len(clauses) <= 5
    indices, used, rows = [], set(), []
    for clause in clauses:
        name, arg = clause.split(" in ")
        assert len(name) == 1 and name.isalpha() and name not in indices and name not in params
        assert arg.startswith("range(") and arg.endswith(")")
        offset = None
        coeffs = [0] * len(indices)
        for term in arg[6:-1].split("+"):
            term = term.strip()
            if term in params or decimal(term):
                assert offset is None
                if term in params:
                    used.add(term)
                    offset = params[term]
                else:
                    offset = int(term)
                assert 0 <= offset <= 10**15
            else:
                multiple = 1
                if "*" in term:
                    value, term = (part.strip() for part in term.split("*"))
                    assert decimal(value) and 1 <= int(value) <= 8
                    multiple = int(value)
                assert term in indices
                coeffs[indices.index(term)] += multiple
        assert all(v <= 8 for v in coeffs)
        rows.append((offset or 0, *coeffs))
        indices.append(name)
    degree, size, depth = dimensions(body, indices, params, used)
    assert degree == 5 and degree + len(rows) <= 10 and size <= 63 and depth <= 24
    assert used == params.keys()
    return rows


def extrapolate(prefixes, n):
    # Differences of the prefix polynomial at zero give its coefficients
    # in the binomial basis. Include one extra sample to check the degree.
    total = 0
    for k in range(len(prefixes) - 1):
        total += comb(n, k) * prefixes[0]
        prefixes = [b - a for a, b in zip(prefixes, prefixes[1:])]
    assert prefixes == [0]
    return total


def control(label, p):
    if label == "peak-tariff":
        values = [sum(p["rate"]*x**5 - p["credit"] for x in range(1, m+1))
                  for m in range(8)]
        return extrapolate(values, p["n"])
    if label == "bundle-orders":
        values = [sum(p["fee"]*x*(x-1)*(x-2)*(x-3)*(x-4)
                      for x, *_ in combinations(range(m), 5)) for m in range(12)]
        return extrapolate(values, p["n"])
    if label == "option-cost":
        # Pair opposite k positions and visit only the four smaller axes.
        pair = 999997 - 2*p["allowance"]
        return sum(p["rate"]*i*j*r*s*pair*499999
                   for i in range(1, 8) for j in range(1, 4)
                   for r in range(1, 6) for s in range(1, 12))
    if label == "idle-press":
        assert all(8*j == 0 for j in range(1))
        return 0
    if label == "marginal":
        values = [sum(p["unit"]*(6*j**5 + 15*j**4 + 20*j**3 + 15*j**2 + 6*j + 1)
                      for i in range(m) for j in range(2*i+1)) for m in range(9)]
        return extrapolate(values, p["n"])
    if label == "transfer":
        values = [sum(p["rate"]*(i-j)**5 - 1000000
                      for i in range(m) for j in range(m)) for m in range(9)]
        return extrapolate(values, p["side"])
    total = 0
    if label == "rush-fee":
        h = p["rush"]
        for i in range(4):
            for j in range(2*i+1):
                n = 8*i + 7*j + 1
                t = n*(n-1)//2
                squares = t*(2*n-1)//3
                cost = t*t + (h-2*j)*squares + (j*j-2*h*j)*t + h*j*j*n
                total += cost*(i+1)*(j+1)
        return total
    assert label == "packing"
    h = p["rebate"]
    for i in range(3):
        for j in range(i+1):
            for k in range(j+2):
                for r in range(i+k):
                    n = 1 + j + 2*r
                    t = n*(n-1)//2
                    cost = t*(2*n-1)//3 + (1-h)*t - h*n
                    total += cost*(i+j+1)*(k+1)*(r+1)
    return total


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    labels, sources = set(), set()
    five = large = 0
    mixed = empty = False
    for case in data:
        assert type(case) is tuple and len(case) == 4
        label, source, params, expected = case
        assert type(label) is str and re.fullmatch("[a-z]+(?:-[a-z]+)*", label)
        assert label not in labels and source not in sources and type(expected) is int
        labels.add(label)
        sources.add(source)
        rows = validate(source, params)
        five += len(rows) == 5
        large += rows[0][0] == 10**15
        mixed |= any(sum(c > 0 for c in row[1:]) >= 2 for row in rows)
        if label == "idle-press":
            empty = rows[1] == (1, 0) and rows[2] == (0, 0, 8)
        assert expected == control(label, params), label
    assert five >= 2 and large >= 2 and mixed and empty
    print("Passed eight quintic challenges with independent total checks.")


if __name__ == "__main__":
    main()
