"""Check fixed range syntax and verify the totals by independent counting."""

from itertools import combinations, combinations_with_replacement
from keyword import iskeyword
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from stress import cases


def decimal(token):
    assert token.isdigit() and (len(token) == 1 or token[0] != "0")
    return int(token)


def expression_shape(text, indices, params):
    # Count syntax and degree only. Never execute an input expression.
    for char in "()+-*":
        text = text.replace(char, " " + char + " ")
    tokens = text.split()
    used = set()
    pos = 0

    def parse(minimum):
        nonlocal pos
        token = tokens[pos]
        pos += 1
        nodes, depth, degree = 1, 1, 0
        if token == "(":
            nodes, depth, degree = parse(1)
            assert tokens[pos] == ")"
            pos += 1
        elif token == "-":
            assert decimal(tokens[pos]) <= 10**6
            pos += 1
            nodes = depth = 2
        elif token.isdigit():
            assert decimal(token) <= 10**6
        elif token in indices:
            degree = 1
        else:
            assert token in params
            used.add(token)
        while pos < len(tokens) and tokens[pos] != ")":
            op = tokens[pos]
            assert op in ("+", "-", "*")
            priority = 2 if op == "*" else 1
            if priority < minimum:
                break
            pos += 1
            size, height, power = parse(priority + 1)
            nodes += 1 + size
            depth = 1 + max(depth, height)
            degree = degree + power if op == "*" else max(degree, power)
        return nodes, depth, degree

    size, depth, degree = parse(1)
    assert pos == len(tokens) and used == set(params)
    assert size <= 63 and depth <= 24 and degree + len(indices) <= 10


def inspect_case(case):
    assert type(case) is tuple and len(case) == 4
    label, source, params, expected = case
    assert type(label) is str and label.isascii() and label.islower()
    assert all(word.isalpha() for word in label.split("-")) and len(label) <= 40
    assert type(expected) is int and type(params) is dict
    for name, value in params.items():
        assert name.isascii() and name.isalpha() and not iskeyword(name)
        assert type(value) is int and abs(value) <= 10**6
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    body, *clauses = source[4:-1].split(" for ")
    assert 1 <= len(clauses) <= 5
    indices, rows = [], []
    for clause in clauses:
        name, stop = clause.split(" in range(")
        assert len(name) == 1 and name.isalpha() and stop.endswith(")")
        assert name not in indices and name not in params
        offset = None
        row = [0] * len(indices)
        for term in stop[:-1].replace(" ", "").split("+"):
            if term.isdigit():
                assert offset is None
                offset = decimal(term)
                assert offset <= 10**15
            else:
                pieces = term.split("*")
                assert len(pieces) in (1, 2) and pieces[-1] in indices
                weight = 1 if len(pieces) == 1 else decimal(pieces[0])
                assert 1 <= weight <= 8
                row[indices.index(pieces[-1])] += weight
        assert all(k <= 8 for k in row)
        rows.append((offset or 0, *row))
        indices.append(name)
    expression_shape(body, indices, params)
    return tuple(rows)


def newton(values, n):
    # A degree-d summand with k affine loops has total degree at most d+k.
    total = 0
    for order in range(len(values)):
        total += comb(n, order) * values[0]
        values = [b-a for a, b in zip(values, values[1:])]
    return total


def verify(data, bounds):
    samples = {name: [] for name in ("meter-credit", "transfer-rebate",
                                     "checkpoint-balance", "warehouse-gaps")}
    for s in range(11):
        p = data["meter-credit"][2]
        samples["meter-credit"].append(sum(
            p["rate"]*((x+1)**3 - x**3 - p["batch"]**5) - 1 for x in range(s)))
        p = data["transfer-rebate"][2]
        samples["transfer-rebate"].append(sum(
            p["rate"]*(i-j)*(i*j)**3*(i+j+1) + p["rebate"]
            for j in range(s) for i in range(s)))
        p = data["checkpoint-balance"][2]
        samples["checkpoint-balance"].append(sum(
            p["scale"]*((a-b)-(d-e))*(a-e)**4 + p["fee"]
            for e, d, c, b, a in combinations_with_replacement(range(s), 5)))
        p = data["warehouse-gaps"][2]
        samples["warehouse-gaps"].append(sum(
            p["pack"]**4*((i-j)-(j-k)) + p["rate"]*(i-j)
            for k, j, i in combinations(range(s), 3)))
    for name, values in samples.items():
        assert newton(values, bounds[name][0][0]) == data[name][3], name

    _, _, p, answer = data["buffer-slots"]
    total = 0
    for a in range(3):
        for b in range(a+2):
            for c in range(2*a+b):
                for d in range(c+1):
                    width = 3*d+c
                    for e in range(width):
                        total += p["block"]**4 * (e-(width-1-e)) + p["adjust"]*(a-b) + c-e
    assert total == answer

    _, _, p, answer = data["rounding-unit"]
    unit = p["unit"]**7
    assert unit > 2**128
    assert answer == sum(unit*(j-4*i) + 22*i-35 for i in range(3) for j in range(8*i+1)) == 1
    assert not any(bounds["empty-channel"][2]) and data["empty-channel"][3] == 0

    _, _, p, answer = data["promotion"]
    assert answer == sum((p["award"]*(d-c) - p["cost"]*(b+1))*(a+1) + 13
                         for a in range(3) for b in range(a+1)
                         for c in range(b+2) for d in range(8*a+b+c+1))


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    data = {case[0]: case for case in examples}
    assert len(data) == len({case[1] for case in examples}) == 8
    bounds = {case[0]: inspect_case(case) for case in examples}
    assert sum(len(rows) == 5 for rows in bounds.values()) >= 2
    assert sum(rows[0] == (10**15,) for rows in bounds.values()) >= 2
    assert any(sum(k > 0 for k in row[1:]) >= 2 for rows in bounds.values() for row in rows)
    verify(data, bounds)
    print("Verified the grammar and all eight exact totals")


if __name__ == "__main__":
    main()
