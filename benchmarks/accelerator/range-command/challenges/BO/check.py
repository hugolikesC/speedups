"""Check the restricted syntax and independently recover the eight totals."""

import os
import re
import sys
from keyword import iskeyword
from math import comb

sys.path.insert(0, os.path.dirname(__file__))
from stress import cases


def decimal(s):
    return s == "0" or (s.isdigit() and not s.startswith("0"))


def syntax(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    assert type(params) is dict
    for name, value in params.items():
        assert type(name) is str and re.fullmatch("[A-Za-z][A-Za-z0-9_]*", name)
        assert not iskeyword(name) and name not in ("sum", "range")
        assert type(value) is int
    body, *loops = source[4:-1].split(" for ")
    assert 1 <= len(loops) <= 5
    indices, rows, used = [], [], set()
    for loop in loops:
        index, span = loop.split(" in ")
        assert len(index) == 1 and index.isalpha()
        assert index not in indices and index not in params
        assert span.startswith("range(") and span.endswith(")")
        base, coefficients = None, [0]*len(indices)
        for term in span[6:-1].split("+"):
            if decimal(term) or term in params:
                assert base is None
                if term in params:
                    base = params[term]
                    used.add(term)
                else:
                    base = int(term)
                assert 0 <= base <= 10**15
            else:
                factor = 1
                if "*" in term:
                    number, term = term.split("*")
                    assert decimal(number) and 1 <= int(number) <= 8
                    factor = int(number)
                assert term in indices
                coefficients[indices.index(term)] += factor
        assert all(0 <= c <= 8 for c in coefficients)
        indices.append(index)
        rows.append((base or 0, *coefficients))

    # These bodies use binary operators only. Leaf count bounds depth,
    # and the number of index occurrences bounds polynomial degree.
    need_leaf = True
    opened = leaves = occurrences = 0
    for token in re.findall(r"[A-Za-z][A-Za-z0-9_]*|[0-9]+|[^ ]", body):
        if need_leaf:
            if token == "(":
                opened += 1
                continue
            if token in indices:
                occurrences += 1
            elif token in params:
                used.add(token)
                assert abs(params[token]) <= 10**6
            else:
                assert decimal(token) and int(token) <= 10**6
            leaves += 1
            need_leaf = False
        elif token == ")":
            assert opened > 0
            opened -= 1
        else:
            assert token in ("+", "-", "*")
            need_leaf = True
    assert not need_leaf and not opened and used == params.keys()
    assert 2*leaves - 1 <= 63 and leaves <= 24 and occurrences + len(loops) <= 10
    return rows


def stop(row, *indices):
    assert len(indices) + 1 == len(row)
    return row[0] + sum(a*x for a, x in zip(row[1:], indices))


def linear(n):
    return n*(n-1)//2


def shifted_squares(n, shift):
    return linear(n)*(2*n-1)//3 - 2*shift*linear(n) + n*shift**2


def sum_cubic(n, values):
    # Four initial samples determine each outer cost of degree at most three.
    result = 0
    for order in range(1, 5):
        result += comb(n, order)*values[0]
        values = [b-a for a, b in zip(values, values[1:])]
    return result


def control(label, p, rows):
    n = rows[0][0]
    if label == "seat-delta":
        return p["unit"] * sum((2*i-1)*stop(rows[1], i) for i in range(2))
    if label == "storage":
        costs = []
        for i in range(4):
            m = stop(rows[1], i)
            costs.append(2*linear(m) + (1-2*i)*m)
        return sum_cubic(n, costs)
    if label == "shift-cost":
        costs = [sum((2*j-1)*shifted_squares(stop(rows[2], i, j), i)
                     for j in range(2)) for i in range(4)]
        return sum_cubic(n, costs)
    if label == "cross-fee":
        return sum((2*i-1)*(2*j-1)*linear(stop(rows[4], i, j, k, r))**2
                   for i in range(2) for j in range(2)
                   for k in range(3) for r in range(k+1))
    if label == "lane-balance":
        total = 0
        for i in range(3):
            for j in range(3):
                for k in range(4):
                    m = stop(rows[3], i, j, k)
                    ends = stop(rows[4], i, j, k, 0) + stop(rows[4], i, j, k, m-1)
                    total += (i-j)*(k+1)*(m*ends//2)
        return total
    if label == "no-postage":
        assert rows[-1] == (0, 0, 0)
        return 0
    if label == "day-rate":
        total = 0
        for i in range(5):
            m = stop(rows[1], i)
            total += (i+1)*((p["fee"]-i)*m + linear(m))
        return total
    assert label == "freight"
    total = 0
    for i in range(3):
        for j in range(2):
            for k in range(stop(rows[2], i, j)):
                m = stop(rows[3], i, j, k)
                total += (k+1)*shifted_squares(m, i) - m*p["discount"]*j
    return total


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    names, sources = set(), set()
    five = huge = dependent = 0
    mixed = empty = False
    for case in data:
        assert type(case) is tuple and len(case) == 4
        label, source, params, expected = case
        assert type(label) is str and len(label) <= 16
        assert re.fullmatch("[a-z]+(?:-[a-z]+)*", label)
        assert label not in names and source not in sources and type(expected) is int
        names.add(label)
        sources.add(source)
        rows = syntax(source, params)
        five += len(rows) == 5
        huge += rows[0][0] == 10**15
        dependent += any(row[0] >= 10**15-10 and 1 in row[1:] for row in rows)
        mixed |= any(sum(x != 0 for x in row[1:]) >= 2 for row in rows)
        empty |= any(not any(row) for row in rows[1:])
        assert control(label, params, rows) == expected, label
    assert five >= 2 and huge >= 2 and mixed and empty and dependent >= 5
    print("All eight cases passed the syntax and independent total checks.")


if __name__ == "__main__":
    main()
