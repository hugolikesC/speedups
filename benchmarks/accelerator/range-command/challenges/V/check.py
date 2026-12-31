"""Check the fixed grammar and independently reconstruct integer totals."""

from keyword import iskeyword
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def decimal(word):
    assert word.isdecimal() and (word == "0" or word[0] != "0")
    return int(word)


def expression_shape(text, indices, params, used):
    # Measure syntax only. No expression values are computed here.
    for mark in "+-*()":
        text = text.replace(mark, " " + mark + " ")
    tokens = text.split()
    precedence = {"+": 1, "-": 1, "*": 2}

    def shape(pos, minimum):
        word = tokens[pos]
        pos += 1
        degree, depth, nodes = 0, 1, 1
        if word == "(":
            degree, depth, nodes, pos = shape(pos, 1)
            assert tokens[pos] == ")"
            pos += 1
        elif word in indices:
            degree = 1
        elif word in params:
            assert abs(params[word]) <= 10**6
            used.add(word)
        else:
            if word == "-":
                word = tokens[pos]
                pos += 1
                depth = nodes = 2
            assert decimal(word) <= 10**6
        while pos < len(tokens) and precedence.get(tokens[pos], 0) >= minimum:
            op = tokens[pos]
            deg, height, size, pos = shape(pos + 1, precedence[op] + 1)
            degree = degree + deg if op == "*" else max(degree, deg)
            depth = max(depth, height) + 1
            nodes += size + 1
        return degree, depth, nodes, pos

    degree, depth, nodes, end = shape(0, 1)
    assert end == len(tokens) and depth <= 24 and nodes <= 63
    assert degree + len(indices) <= 10


def validate(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    assert type(params) is dict
    for name, value in params.items():
        assert name.isidentifier() and name[0].isalpha() and not iskeyword(name)
        assert type(value) is int and name not in ("sum", "range")
    expr, *clauses = source[4:-1].split(" for ")
    assert 1 <= len(clauses) <= 5
    indices, used = set(), set()
    coupled = False
    for clause in clauses:
        index, stop = clause.split(" in range(")
        assert len(index) == 1 and index.isalpha() and stop.endswith(")")
        assert index not in indices and index not in params
        coeffs = {}
        offsets = []
        for term in stop[:-1].split("+"):
            if term in params:
                used.add(term)
                offsets.append(params[term])
            elif term.isdecimal():
                offsets.append(decimal(term))
            else:
                value = 1
                if "*" in term:
                    scale, term = term.split("*")
                    value = decimal(scale)
                assert term in indices and 1 <= value <= 8
                coeffs[term] = coeffs.get(term, 0) + value
        assert len(offsets) <= 1 and 0 <= sum(offsets) <= 10**15
        assert all(v <= 8 for v in coeffs.values())
        coupled |= len(coeffs) >= 2
        if not indices:
            outer = sum(offsets)
        indices.add(index)
    expression_shape(expr, indices, params, used)
    assert set(params) == used
    return len(clauses), outer, coupled


def extrapolate(samples, n):
    total = 0
    for k in range(len(samples) - 1):
        total += samples[0] * comb(n, k)
        samples = tuple(b - a for a, b in zip(samples, samples[1:]))
    assert samples == (0,)
    return total


def check():
    rows = cases()
    assert type(rows) is tuple and len(rows) == 8
    answers = {}
    counts, sources = set(), set()
    five = giant = coupled = 0
    for row in rows:
        assert type(row) is tuple and len(row) == 4
        label, source, params, expected = row
        assert label.isascii() and label.islower() and all(word.isalpha() for word in label.split("-"))
        assert label not in answers and type(expected) is int
        count, outer, joint = validate(source, params)
        counts.add(count)
        sources.add(source)
        if label == "empty-bins":
            assert source.endswith("for w in range(0))")
        five += count == 5
        giant += outer == 10**15
        coupled += joint
        answers[label] = expected
    assert five >= 2 and giant >= 2 and coupled >= 6
    assert counts == {1, 2, 3, 4, 5} and len(sources) == 8

    # Affine range summation raises degree by at most one per index.
    # Use a spare sample in each case to check the next difference.
    n = 10**15
    batches = tuple(sum(3 + k for i in range(m) for j in range(i+1)
                        for k in range(i+j)) for m in range(6))
    assert answers["batch-work"] == extrapolate(batches, n)
    # Only the z multiplicity is collapsed. The signed terms remain.
    transfers = tuple(sum((x-y-7)*(x+y+1)
                          for i in range(m) for j in range(m)
                          for x in range(8*(i+j+1)) for y in range(8*(i+j+1)))
                      for m in range(8))
    assert answers["transfer-credit"] == extrapolate(transfers, n)
    penalties = tuple(sum((j-i)*(j-i+1)-117 for i in (0, 1)
                          for j in range(m+8*i)) for m in range(6))
    assert answers["queue-penalty"] == extrapolate(penalties, n)
    assert answers["kit-counts"] == sum(
        (a+1)*(b+1)*(c+1)*(d+1)*(e+1)
        for a in range(4) for b in range(a+2) for c in range(a+b+1)
        for d in range(b+c+2) for e in range(a+d)
    )
    assert answers["depot-delta"] == sum(
        (a-b-2)*(c-d) for a in range(3) for b in range(4)
        for c in range(a+2*b+1) for d in range(2*c+3*a+2)
    )
    assert answers["shift-cost"] == sum(
        (v-u)*1000000 + t*999999 for v in range(5) for u in range(4)
        for t in range(3*v+8*u+1)
    )
    assert answers["empty-bins"] == 0
    assert answers["palette-count"] == 186884496
    print("Checked eight totals, six cases with coupled bounds and all five loop counts")


if __name__ == "__main__":
    check()
