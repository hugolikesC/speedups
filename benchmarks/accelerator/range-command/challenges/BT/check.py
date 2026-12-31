"""Check arithmetic shapes as text, then verify independently supplied totals."""

from keyword import iskeyword
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def natural(s):
    assert s.isdigit() and (s == "0" or s[0] != "0")
    return int(s)


def metrics(formula, indices, params, used):
    # Recursive descent records size, depth and degree, without evaluating.
    text = formula.replace(" ", "")
    pos = 0

    def atom():
        nonlocal pos
        if text[pos] == "(":
            pos += 1
            stats = addition()
            assert text[pos] == ")"
            pos += 1
            return stats
        if text[pos].isalpha():
            start = pos
            while pos < len(text) and (text[pos].isalnum() or text[pos] == "_"):
                pos += 1
            name = text[start:pos]
            if name in indices:
                return 1, 1, 1
            assert abs(params[name]) <= 1_000_000
            used.add(name)
        else:
            if text[pos] == "-":
                pos += 1
            start = pos
            while pos < len(text) and text[pos].isdigit():
                pos += 1
            assert natural(text[start:pos]) <= 1_000_000
        return 1, 1, 0

    def product():
        nonlocal pos
        count, depth, degree = atom()
        while pos < len(text) and text[pos] == "*":
            pos += 1
            n, h, d = atom()
            count, depth, degree = count+n+1, max(depth, h)+1, degree+d
        return count, depth, degree

    def addition():
        nonlocal pos
        count, depth, degree = product()
        while pos < len(text) and text[pos] in "+-":
            pos += 1
            n, h, d = product()
            count, depth, degree = count+n+1, max(depth, h)+1, max(degree, d)
        return count, depth, degree

    answer = addition()
    assert pos == len(text)
    return answer


def parse_shape(source, params):
    assert type(source) is str and source.isprintable() and source.isascii()
    assert source.startswith("sum(") and source.endswith(")") and len(source) <= 1024
    assert type(params) is dict
    for name, value in params.items():
        assert type(name) is str and name.isascii() and name.isidentifier()
        assert name[0].isalpha() and not iskeyword(name) and type(value) is int
    expression, *loops = source[4:-1].split(" for ")
    assert 1 <= len(loops) <= 5
    used, indices, rows = set(), [], []
    for loop in loops:
        name, stop = loop.split(" in range(")
        assert name.isalpha() and len(name) == 1 and name not in indices and name not in params
        assert stop.endswith(")")
        weights = dict.fromkeys(indices, 0)
        offset = None
        for term in stop[:-1].split("+"):
            if "*" in term:
                factor, var = term.split("*")
                scale = natural(factor)
                assert 1 <= scale <= 8
                weights[var] += scale
            elif term in weights:
                weights[term] += 1
            else:
                assert offset is None
                if term in params:
                    used.add(term)
                    offset = params[term]
                else:
                    offset = natural(term)
                assert 0 <= offset <= 10**15
        assert all(v <= 8 for v in weights.values())
        rows.append((offset or 0, *weights.values()))
        indices.append(name)
    count, depth, degree = metrics(expression, indices, params, used)
    assert count <= 63 and depth <= 24 and degree + len(loops) <= 10
    assert used == set(params)
    return tuple(rows)


def interpolate(costs, limit):
    # Cumulative values at consecutive integers determine the polynomial.
    # At sample k the Lagrange basis splits into two binomial factors.
    values = [0]
    for cost in costs:
        values.append(values[-1] + cost)
    degree = len(costs)
    assert limit > degree
    return sum(
        (-1)**(degree-k) * comb(limit, k) * comb(limit-k-1, degree-k) * v
        for k, v in enumerate(values)
    )


def check_numbers(data):
    growth, pairs, batch, printing, moment = [], [], [], [], []
    for i in range(10):
        growth.append((i+1)**3 - i**3 - 17*(i-1))
        pairs.append(sum(
            (i-j)*(i+j)-i*i+j*999983-(999983*j+j)
            for j in range(i+1)
        ))
        batch.append(sum(
            (i+j+1)**2-(i+j)**2-i-3*i
            for j in range(3*i+1)
        ))
        printing.append(sum(
            (i*i-i+2)*(2*b-1)*(c+1) - 9*(d-e)**2 + 9*e - 9*d
            for b in range(3) for c in range(4) for d in range(2) for e in range(5)
        ))
        moment.append(i**9 - 3*i**7 + 3*i**5 - i**3)
    for label, costs in (("storage-growth", growth), ("rebate-pairs", pairs),
                         ("batch-endpoints", batch), ("print-sets", printing),
                         ("sensor-moment", moment)):
        rows, total = data[label]
        assert total == interpolate(costs, rows[0][0]), label
    assert data["shift-handoffs"][1] == sum(
        a-b-c*d+(a-b)*(e-d)-(e-(b-a))
        for a in range(3) for b in range(2*a+1) for c in range(2)
        for d in range(a+b+1) for e in range(2*c+d+c)
    )
    assert data["late-refunds"][1] == sum(
        x-(-3)*y+z*(x-y+1)-x*y+(x-y)*y
        for x in range(7) for y in range(x+2) for z in range(x+2*y+1)
    )
    rows, total = data["empty-lots"]
    assert rows[1:] == ((1,0),(0,0,8)) and total == 0


def main():
    fixtures = cases()
    assert type(fixtures) is tuple and len(fixtures) == 8
    data, sources = {}, set()
    for case in fixtures:
        assert type(case) is tuple and len(case) == 4
        label, source, params, total = case
        assert type(label) is str and label.isascii() and label.islower()
        assert all(word.isalpha() for word in label.split("-"))
        assert label not in data and source not in sources and type(total) is int
        sources.add(source)
        data[label] = parse_shape(source, params), total
    assert sum(len(rows) == 5 for rows, _ in data.values()) >= 2
    assert sum(rows[0] == (10**15,) for rows, _ in data.values()) >= 2
    assert any(sum(x > 0 for x in r[1:]) >= 2 for rows, _ in data.values() for r in rows)
    check_numbers(data)
    print("All eight shapes and independent arithmetic controls passed.")


if __name__ == "__main__":
    main()
