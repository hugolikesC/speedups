"""Inspect token shapes without executing the supplied expressions."""

from keyword import iskeyword
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def digits(word):
    assert word.isdigit() and (word == "0" or word[0] != "0")
    return int(word)


def read_bound(stop, indices, params, used):
    coefficients = [0] * len(indices)
    offset = None
    for term in stop.split("+"):
        if "*" in term:
            multiplier, index = term.split("*")
            factor = digits(multiplier)
            assert 1 <= factor <= 8
            coefficients[indices.index(index)] += factor
        elif term in indices:
            coefficients[indices.index(term)] += 1
        else:
            assert offset is None
            if term in params:
                offset = params[term]
                used.add(term)
            else:
                offset = digits(term)
    assert max(coefficients, default=0) <= 8
    assert 0 <= (offset or 0) <= 10**15
    return (offset or 0, *coefficients)


def measure(expression, indices, params, used):
    # The stack holds node count, depth and degree only.
    for symbol in "()+-*":
        expression = expression.replace(symbol, " " + symbol + " ")
    parts = iter(expression.split())
    ops, sizes = [], []

    def combine():
        op = ops.pop()
        b, j, q = sizes.pop()
        a, i, p = sizes.pop()
        sizes.append((a+b+1, max(i,j)+1, p+q if op == "*" else max(p,q)))

    need_leaf = True
    for token in parts:
        if need_leaf:
            if token == "(":
                ops.append(token)
                continue
            degree = 0
            if token == "-":
                assert digits(next(parts)) <= 10**6
            elif token in indices:
                degree = 1
            elif token in params:
                used.add(token)
                assert abs(params[token]) <= 10**6
            else:
                assert digits(token) <= 10**6
            sizes.append((1,1,degree))
            need_leaf = False
        elif token == ")":
            while ops and ops[-1] != "(":
                combine()
            assert ops.pop() == "("
        else:
            assert token in ("+", "-", "*")
            while ops and ops[-1] != "(" and (token != "*" or ops[-1] == "*"):
                combine()
            ops.append(token)
            need_leaf = True
    assert not need_leaf and "(" not in ops
    while ops:
        combine()
    (size,) = sizes
    return size


def check_shape(label, source, params, answer):
    assert type(label) is str and label.isascii() and label.islower()
    assert all(part.isalpha() for part in label.split("-"))
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    assert type(params) is dict and type(answer) is int
    for name, val in params.items():
        assert type(name) is str and name.isascii() and name[0].isalpha()
        assert name.isidentifier() and not iskeyword(name) and type(val) is int
    expression, *clauses = source[4:-1].split(" for ")
    assert 1 <= len(clauses) <= 5
    indices, bounds, used = [], [], set()
    for clause in clauses:
        index, body = clause.split(" in range(")
        assert body.endswith(")") and index.isalpha() and len(index) == 1
        assert index not in indices and index not in params
        bounds.append(read_bound(body[:-1], indices, params, used))
        indices.append(index)
    nodes, depth, degree = measure(expression, indices, params, used)
    assert nodes <= 63 and depth <= 24 and degree + len(indices) <= 10
    assert used == set(params)

    # An upper bound from nonnegative coefficients suffices to confirm
    # that the last range contains at most seven entries.
    maxima = []
    for row in bounds:
        stop = row[0] + sum(k*m for k, m in zip(row[1:], maxima))
        maxima.append(max(0, stop-1))
    assert stop <= 7
    return tuple(bounds)


def summed_differences(values, degree, count):
    # In the binomial basis summing C(u,k) gives C(count,k+1).
    result = 0
    for k in range(degree+1):
        result += values[0] * comb(count, k+1)
        values = [b-a for a, b in zip(values, values[1:])]
    assert values and not any(values)
    return result


def check_totals(records):
    depots, imbalance, centres, coupons, samples = [], [], [], [], []
    for u in range(10):
        depots.append(sum((s+1)*(u-s+1)*(r+1) for s in range(u+1) for r in range(2)))
        imbalance.append(sum((2*s-u)**2*(1-2*r) for s in range(u+1) for r in range(3)))
        centres.append(sum(
            (a+1)*(b-a+1)*(u-b+1)*(r+1)*(t+1)
            for b in range(u+1) for a in range(b+1)
            for r in range(2) for t in range(2*r+1)
        ))
        coupons.append(sum(
            (7*s-11*(u-s))*(t+1)-2 for s in range(u+1)
            for a in range(2) for b in range(3) for t in range(3*a+2*b)
        ))
        samples.append(sum(
            s*(s-1)*(s-2)*(u-s)*(u-s-1)*(u-s-2)*(r-3)
            for s in range(u+1) for r in range(3)
        ))
    for name, values, degree in (
        ("two-depots", depots, 3), ("imbalance", imbalance, 3),
        ("three-centres", centres, 5), ("coupon-runs", coupons, 2),
        ("sample-rebate", samples, 7),
    ):
        rows, answer = records[name]
        assert summed_differences(values, degree, rows[0][0]) == answer, name

    rows, answer = records["no-markers"]
    assert rows[-2:] == ((1,0,0), (0,0,0,4)) and answer == 0
    # Ten mode pairs, with tag and tier contributions summing to 20 each.
    assert records["priority-tags"][1] == 50 * comb(18,3) + 90 * comb(18,2)
    assert records["book-binding"][1] == 3 * comb(33,4) - 24 * comb(31,2)


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    records, sources = {}, set()
    for item in data:
        assert type(item) is tuple and len(item) == 4
        rows = check_shape(*item)
        label, source, _, answer = item
        assert label not in records and source not in sources
        records[label] = (rows, answer)
        sources.add(source)
    assert sum(len(rows) == 5 for rows, _ in records.values()) >= 2
    assert sum(rows[0][0] == 10**15 for rows, _ in records.values()) >= 2
    assert any(sum(v > 0 for v in row[1:]) >= 2
               for rows, _ in records.values() for row in rows)
    check_totals(records)
    print("All eight split-count controls matched shape and arithmetic checks.")


if __name__ == "__main__":
    main()
