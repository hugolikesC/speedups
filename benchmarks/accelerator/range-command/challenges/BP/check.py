"""Check price syntax without execution and use independent counting controls."""

import sys
from keyword import iskeyword
from math import comb, prod
from os.path import dirname

sys.path.insert(0, dirname(__file__))
from stress import cases


def digits(s):
    assert s.isascii() and s.isdecimal() and (s == "0" or not s.startswith("0"))
    return int(s)


def price_shape(text, indices, params):
    # Only structural metadata is combined, never prices or executable code.
    sizes = []
    ops = []
    priorities = {"+": 1, "-": 1, "*": 2}
    used = set()

    def reduce_one():
        op = ops.pop()
        assert op in priorities
        nr, hr, dr = sizes.pop()
        nl, hl, dl = sizes.pop()
        degree = dl + dr if op == "*" else max(dl, dr)
        sizes.append((nl + nr + 1, 1 + max(hl, hr), degree))

    need_value = True
    for part in text.replace("(", " ( ").replace(")", " ) ").split():
        if part == "(":
            assert need_value
            ops.append(part)
        elif part == ")":
            assert not need_value
            while ops and ops[-1] != "(":
                reduce_one()
            assert ops.pop() == "("
        elif part in priorities:
            assert not need_value
            while ops and ops[-1] != "(" and priorities[ops[-1]] >= priorities[part]:
                reduce_one()
            ops.append(part)
            need_value = True
        else:
            assert need_value
            if part in indices:
                sizes.append((1, 1, 1))
            elif part in params:
                used.add(part)
                sizes.append((1, 1, 0))
            else:
                negative = part.startswith("-")
                assert digits(part[1:] if negative else part) <= 10**6
                sizes.append((1 + negative, 1 + negative, 0))
            need_value = False
    assert not need_value and used == set(params)
    while ops:
        reduce_one()
    assert len(sizes) == 1
    count, depth, degree = sizes[0]
    assert count <= 63 and depth <= 24 and degree + len(indices) <= 10
    assert degree == 1


def structure(s, params):
    assert type(s) is str and s.isascii() and s.isprintable() and len(s) <= 1024
    assert s.startswith("sum(") and s.endswith(")")
    assert type(params) is dict
    for key, value in params.items():
        assert type(key) is str and key.isascii() and key.isalpha() and not iskeyword(key)
        assert type(value) is int and abs(value) <= 10**6
    price, *loops = s[4:-1].split(" for ")
    assert 1 <= len(loops) <= 5
    indices = set()
    bounds = []
    for loop in loops:
        letter, stop = loop.split(" in range(")
        assert len(letter) == 1 and letter.isalpha() and not iskeyword(letter)
        assert letter not in indices and letter not in params and stop.endswith(")")
        offset = None
        coefficients = {}
        for term in stop[:-1].split(" + "):
            if term.isdigit():
                assert offset is None
                offset = digits(term)
                assert offset <= 10**15
                continue
            if " * " in term:
                factor, name = term.split(" * ")
                factor = digits(factor)
            else:
                factor, name = 1, term
            assert name in indices and 1 <= factor <= 8
            coefficients[name] = coefficients.get(name, 0) + factor
            assert coefficients[name] <= 8
        bounds.append((offset or 0, coefficients))
        indices.add(letter)
    price_shape(price, indices, params)
    return bounds


def sum_slices(n, dimension, cost):
    # Summing an affine price over the inner loops gives a polynomial
    # in the outer index of degree at most the number of loops.
    values = [cost(i) for i in range(dimension + 2)]
    total = 0
    for j in range(dimension + 1):
        total += comb(n, j + 1) * values[0]
        values = [right - left for left, right in zip(values, values[1:])]
    assert values == [0]
    return total


def independent(label, bounds, p):
    n = bounds[0][0]
    if label == "delay-credit":
        return n * (-300 - p["extra"] * (n - 1)) // 2
    if label == "seat-map":
        def seats(i):
            return sum(p["base"] + p["rise"] * i + p["aisle"] * j for j in range(12 + 3 * i))
        return sum_slices(n, 2, seats)
    if label == "freight":
        def freight(a):
            total = 0
            for b in range(a + 1):
                for c in range(b + 1):
                    for d in range(c + 1):
                        for e in range(d + 1):
                            total += (p["start"] + p["depot"] * (a - b) + p["rail"] * (b - c)
                                      + p["port"] * (c - d) + p["road"] * (d - e) + p["storage"] * e)
            return total
        return sum_slices(n, 5, freight)
    if label == "poster-grid":
        assert all(not slopes for _, slopes in bounds)
        count = prod(size for size, _ in bounds)
        total = count * p["fixed"]
        for name, (size, _) in zip(("width", "height", "ink", "finish", "stock"), bounds):
            total += p[name] * comb(size, 2) * (count // size)
        return total
    if label == "closed-bay":
        assert bounds[2] == (0, {})
        return 0
    if label == "zone-mail":
        def mail(z):
            return sum(p["base"] + p["zone"] * z - p["lane"] * w + p["slot"] * s
                       for w in range(6) for s in range(8 * z + 3 * w))
        return sum_slices(n, 3, mail)
    if label == "workshop":
        assert n == 2
        return sum(p["base"] + p["frame"] * a + p["panel"] * b + p["insert"] * c
                   + p["shade"] * d + p["finish"] * e
                   for a in range(n) for b in range(1 + a) for c in range(1 + a + 2 * b)
                   for d in range(1 + b + c) for e in range(1 + a + 2 * b + 3 * c + 8 * d))
    assert label == "returns" and n == 15
    total = 0
    for r in range(n):
        for earlier in range(r):
            grades = 1 + r + earlier
            total += grades * (p["holding"] * (r - earlier) - p["original"])
            total += p["handling"] * comb(grades, 2)
    return total


def check():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8 and batch == cases()
    labels, sources = set(), set()
    huge = five = 0
    multi = empty = signed = False
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, source, params, expected = case
        assert type(label) is str and label.isascii() and len(label) <= 20
        assert all(w.isalpha() and w.islower() for w in label.split("-"))
        assert label not in labels and source not in sources
        labels.add(label)
        sources.add(source)
        assert type(expected) is int
        bounds = structure(source, params)
        huge += bounds[0][0] == 10**15
        five += len(bounds) == 5
        empty |= (0, {}) in bounds[1:]
        multi |= any(len(slopes) >= 2 for _, slopes in bounds)
        signed |= expected < 0
        assert independent(label, bounds, params) == expected, label
    assert huge >= 2 and five >= 2 and multi and empty and signed
    print("All eight affine price cases passed structural and arithmetic checks.")


if __name__ == "__main__":
    check()
