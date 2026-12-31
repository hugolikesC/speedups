"""Validate the input grammar and compare independent numerical controls."""

from keyword import iskeyword
from math import comb
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def decimal(text):
    assert re.fullmatch(r"0|[1-9][0-9]*", text)
    return int(text)


def body_stats(body, variables, params):
    # The stacks hold shape information alone. No expression is executed.
    symbols = re.findall(r"[A-Za-z]+|[0-9]+|[()+*-]", body)
    assert "".join(symbols) == body
    shapes, operators = [], []
    used = set()
    priority = {"(": 0, "+": 1, "-": 1, "*": 2}

    def reduce_pair():
        op = operators.pop()
        assert op in ("+", "-", "*")
        n2, h2, d2 = shapes.pop()
        n1, h1, d1 = shapes.pop()
        degree = d1 + d2 if op == "*" else max(d1, d2)
        shapes.append((n1 + n2 + 1, max(h1, h2) + 1, degree))

    want_atom = True
    words = iter(symbols)
    for word in words:
        if want_atom:
            if word == "(":
                operators.append(word)
                continue
            if word in variables:
                degree = 1
            else:
                degree = 0
                if word in params:
                    assert abs(params[word]) <= 10**6
                    used.add(word)
                else:
                    if word == "-":
                        word = next(words)
                    assert decimal(word) <= 10**6
            shapes.append((1, 1, degree))
            want_atom = False
        elif word == ")":
            while operators[-1] != "(":
                reduce_pair()
            operators.pop()
        else:
            assert word in ("+", "-", "*")
            while operators and priority[operators[-1]] >= priority[word]:
                reduce_pair()
            operators.append(word)
            want_atom = True
    assert not want_atom
    while operators:
        reduce_pair()
    assert len(shapes) == 1 and used == set(params)
    return shapes[0]


def validate(source, params, coverage):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    assert type(params) is dict
    for key, value in params.items():
        assert type(key) is str and key.isascii() and key.isalpha()
        assert not iskeyword(key) and key not in ("sum", "range")
        assert type(value) is int
    body, *clauses = source[4:-1].split(" for ")
    assert 1 <= len(clauses) <= 5
    variables = set()
    constants = []
    for clause in clauses:
        match = re.fullmatch(r"([a-zA-Z]) in range\(([a-zA-Z0-9+*]+)\)", clause)
        assert match
        name, stop = match.groups()
        assert name not in variables and name not in params
        terms = {}
        offset = None
        for term in stop.split("+"):
            if term.isdecimal():
                assert offset is None
                offset = decimal(term)
            else:
                coeff, star, var = term.partition("*")
                if not star:
                    coeff, var = "1", term
                assert var in variables and 1 <= decimal(coeff) <= 8
                terms[var] = terms.get(var, 0) + int(coeff)
                assert terms[var] <= 8
        assert offset is not None and 0 <= offset <= 10**15
        if len(terms) >= 2:
            coverage.add("mixed")
        if variables and not terms and offset == 0:
            coverage.add("empty")
        variables.add(name)
        constants.append(offset)
    size, depth, degree = body_stats(body, variables, params)
    assert size <= 63 and depth <= 24 and degree + len(variables) <= 10
    if body.startswith("-") or any(v < 0 for v in params.values()):
        coverage.add("signed")
    return len(clauses), constants[0]


def extend(samples, n):
    # The sample list includes one more difference than the degree bound.
    total = 0
    for order in range(len(samples) - 1):
        total += comb(n, order) * samples[0]
        samples = [v - u for u, v in zip(samples, samples[1:])]
    assert samples == [0]
    return total


def rings(count):
    return sum((i*i + j + 1)**2 - (i*i + j)**2
               for i in range(count) for j in range(2*i + 1))


def releases(count):
    total = 0
    for a in range(count):
        for b in range(a):
            for c in range(b):
                for d in range(c):
                    for e in range(d):
                        total += (e+1)*e*(e-1)*(e-2)*(e-3) - e*(e-1)*(e-2)*(e-3)*(e-4)
    return total


def controls():
    n = 10**15
    m = n - 1
    return {
        "square-rings": extend([rings(i) for i in range(8)], n),
        "drift-grid": (n-m)**3 + m**3 - n**3,
        "release-matrix": extend([releases(i) for i in range(12)], n-2),
        "aisle-rebate": sum(-11 * (2*(v-d)+1) for a in range(4) for b in range(2*a)
                            for c in range(b+1) for d in range(a+c)
                            for v in range(2*b+d+8*a+c)),
        "closed-store": 0,
        "scan-credit": sum(-3+(d+1)**2-2*c*(d+1)-d**2+2*c*d for a in range(5)
                           for b in range(a+2) for c in range(a+b) for d in range(2*c)),
        "stencil": sum(x**9 - (x-1)**9 for x in range(23)),
        "motion": sum((d+1)**3 - 2*d**3 + (d-1)**3 for a in range(4)
                      for b in range(a+1) for d in range(3*a+2*b)),
    }


def check():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    answers = controls()
    coverage, distinct = set(), set()
    limits = []
    for item in batch:
        assert type(item) is tuple and len(item) == 4
        label, source, params, expected = item
        assert type(label) is str and re.fullmatch(r"[a-z]+(?:-[a-z]+)*", label)
        assert len(label) <= 16 and source not in distinct
        distinct.add(source)
        limits.append(validate(source, params, coverage))
        assert type(expected) is int and expected == answers.pop(label), label
    assert not answers and coverage == {"mixed", "empty", "signed"}
    assert sum(depth == 5 for depth, _ in limits) >= 2
    assert sum(outer == 10**15 for _, outer in limits) >= 2


if __name__ == "__main__":
    check()
