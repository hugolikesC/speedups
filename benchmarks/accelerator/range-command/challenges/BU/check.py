"""Check syntax as plain text and verify the totals by separate identities."""

from fractions import Fraction
from itertools import combinations_with_replacement
from keyword import iskeyword
from math import comb, prod
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from stress import cases


def integer(word, limit):
    assert word.isdigit() and (word == "0" or not word.startswith("0"))
    value = int(word)
    assert value <= limit
    return value


def valid_name(word):
    return word.isalpha() and not iskeyword(word) and word not in ("sum", "range")


def check_body(text, indices, params):
    # A stack tracks only the node count, height and degree of each term.
    assert " " not in text
    for mark in "()+*-":
        text = text.replace(mark, " " + mark + " ")
    words = iter(text.split())
    operators, terms, seen = [], [], set()

    def reduce_last():
        op = operators.pop()
        assert op in ("+", "-", "*")
        r, hr, dr = terms.pop()
        l, hl, dl = terms.pop()
        terms.append((l + r + 1, max(hl, hr) + 1, dl + dr if op == "*" else max(dl, dr)))

    need_operand = True
    for word in words:
        if need_operand:
            if word == "(":
                operators.append(word)
                continue
            if word == "-":
                integer(next(words), 10**6)
            elif word.isdigit():
                integer(word, 10**6)
            elif word not in indices:
                assert word in params
                seen.add(word)
            terms.append((1, 1, int(word in indices)))
            need_operand = False
        elif word == ")":
            while operators[-1] != "(":
                reduce_last()
            operators.pop()
        else:
            assert word in ("+", "-", "*")
            while operators and operators[-1] != "(" and (word != "*" or operators[-1] == "*"):
                reduce_last()
            operators.append(word)
            need_operand = True
    assert not need_operand and seen == set(params)
    while operators:
        reduce_last()
    assert len(terms) == 1
    size, depth, degree = terms[0]
    assert size <= 63 and depth <= 24 and degree + len(indices) <= 10


def validate(text, params):
    assert type(text) is str and text.isascii() and text.isprintable() and len(text) <= 1024
    assert text.startswith("sum(") and text.endswith(")") and type(params) is dict
    for name, value in params.items():
        assert type(name) is str and name.isascii() and valid_name(name)
        assert type(value) is int and abs(value) <= 10**6
    body, *clauses = text[4:-1].split(" for ")
    assert 1 <= len(clauses) <= 5
    names, rows = [], []
    for clause in clauses:
        name, sep, stop = clause.partition(" in range(")
        assert sep and stop.endswith(")") and len(name) == 1 and valid_name(name)
        assert name not in names and name not in params
        coefficients = dict.fromkeys(names, 0)
        offset = None
        for term in stop[:-1].split("+"):
            if term.isdigit():
                assert offset is None
                offset = integer(term, 10**15)
            else:
                factor, star, index = term.rpartition("*")
                assert index in coefficients
                coefficients[index] += integer(factor, 8) if star else 1
                assert (not star or factor != "0") and coefficients[index] <= 8
        rows.append((offset or 0, *coefficients.values()))
        names.append(name)
    check_body(body, names, params)
    return rows


def dense_control(n):
    # From the binomial difference (x+1)^(p+1) - x^(p+1), recover
    # the ordinary coefficients of each power sum through p = 5.
    sums = []
    for p in range(6):
        row = [Fraction(0)] * (p + 2)
        row[-1] = Fraction(1)
        for j, previous in enumerate(sums):
            for i, value in enumerate(previous):
                row[i] -= comb(p + 1, j) * value
        sums.append([v / (p + 1) for v in row])

    # Substitute width + 8*x into each power, then sum x from zero
    # to width exclusive. Everything stays in the ordinary power basis.
    poly = sums[1]
    for _ in range(4):
        out = [Fraction(0)] * (len(poly) + 1)
        for degree, coefficient in enumerate(poly):
            for j in range(degree + 1):
                weight = coefficient * comb(degree, j) * 8**j
                for i, value in enumerate(sums[j]):
                    out[degree - j + i] += weight * value
        poly = out
    value = sum(c * n**k for k, c in enumerate(poly))
    assert value.denominator == 1
    return value.numerator


def extrapolate(values, n):
    result = 0
    for i in range(len(values) - 1):
        result += comb(n, i) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0]
    return result


def control(label, params, rows):
    n = rows[0][0]
    if label == "seat-cost":
        return extrapolate([sum(2*j + params["base"] for i in range(k) for j in range(7 + 8*i))
                            for k in range(5)], n)
    if label == "queue-plans":
        values = [sum(prod(m + j for j in range(1, 6))
                      for m, *_ in combinations_with_replacement(range(k), 5))
                  for k in range(12)]
        return extrapolate(values, n)
    if label == "carrier-rebate":
        assert rows[-1] == (n, 8, 2, 8)
        b1 = 17 * 18 // 2
        b2 = 16 * 17 * 18 // 3
        # Average the two independent coordinates a and c.
        return -9 * n * 30 * ((n + 4*(n-1) + 4*29) * b1 + 2*b2)
    if label == "kit-work":
        total = 0
        for i in range(n):
            for j in range(2*i + 3):
                for k in range(1 + j):
                    for r in range(2 + i + k):
                        width = 1 + 2*j + 3*r
                        # The first and last values of s-r add to 2*j+r.
                        shift = width * (2*j + r) // 2
                        total += shift * (k + params["adjustment"]) * (i-j) + 11 * width
        return total
    if label == "empty-station":
        assert not any(rows[-1])
        return 0
    if label == "rounds":
        return sum(s * (s+1) * (2*s+1) // 6 - params["unit"] * s
                   for r in range(n) for s in range(4+r))
    if label == "balance":
        return extrapolate([sum((2*j-6*i-3)**3 + params["credit"]
                                for i in range(k) for j in range(4+6*i))
                            for k in range(7)], n)
    assert label == "bundle-pairs"
    assert all(row == (n,) + (8,) * i for i, row in enumerate(rows))
    return dense_control(n)


def check():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8
    labels, sources = set(), set()
    five = huge = 0
    empty = joint = signed = False
    for item in batch:
        assert type(item) is tuple and len(item) == 4
        label, text, params, expected = item
        assert type(label) is str and label.isascii() and label.islower()
        assert all(part.isalpha() for part in label.split("-"))
        assert label not in labels and text not in sources
        labels.add(label)
        sources.add(text)
        rows = validate(text, params)
        five += len(rows) == 5
        huge += rows[0][0] == 10**15
        empty |= any(not any(row) for row in rows[1:])
        joint |= any(row[0] > 0 and sum(v > 0 for v in row[1:]) >= 2 for row in rows)
        signed |= any(value < 0 for value in params.values()) or text.startswith("sum(-")
        assert type(expected) is int and expected == control(label, params, rows), label
    assert five >= 2 and huge >= 2 and empty and joint and signed
    print("Verified the constraints and all eight totals")


if __name__ == "__main__":
    check()
