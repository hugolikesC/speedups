"""Check text constraints and reconstruct totals without executing source."""

from itertools import combinations, product
from keyword import iskeyword
from math import comb
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from stress import cases


def decimal(word, limit):
    assert word.isdecimal() and (word == "0" or word[0] != "0")
    value = int(word)
    assert 0 <= value <= limit
    return value


def identifier(word):
    assert word.isalpha() and not iskeyword(word) and word not in ("sum", "range")


def expression_shape(body, indices, params):
    # Keep only size, height and degree. Tokens never become executable code.
    assert " " not in body
    for mark in "()+-*":
        body = body.replace(mark, " " + mark + " ")
    tokens = body.split()[::-1]
    used = set()

    def factor():
        token = tokens.pop()
        if token == "(":
            shape = addition()
            assert tokens.pop() == ")"
            return shape
        if token == "-":
            decimal(tokens.pop(), 10**6)
        elif token.isdecimal():
            decimal(token, 10**6)
        elif token in indices:
            return 1, 1, 1
        else:
            assert token in params
            used.add(token)
        return 1, 1, 0

    def multiplication():
        size, height, degree = factor()
        while tokens and tokens[-1] == "*":
            tokens.pop()
            s, h, d = factor()
            size, height, degree = size + s + 1, max(height, h) + 1, degree + d
        return size, height, degree

    def addition():
        size, height, degree = multiplication()
        while tokens and tokens[-1] in ("+", "-"):
            tokens.pop()
            s, h, d = multiplication()
            size, height, degree = size + s + 1, max(height, h) + 1, max(degree, d)
        return size, height, degree

    shape = addition()
    assert not tokens and used == set(params)
    return shape


def validate(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    assert type(params) is dict
    for name, value in params.items():
        assert type(name) is str and name.isascii()
        identifier(name)
        assert type(value) is int and abs(value) <= 10**6
    body, *loops = source[4:-1].split(" for ")
    assert 1 <= len(loops) <= 5
    indices = set()
    maxima = {}
    empty = multiple = False
    offsets = []
    for clause in loops:
        var, sep, stop = clause.partition(" in range(")
        assert sep and stop.endswith(")") and len(var) == 1
        identifier(var)
        assert var not in params and var not in indices
        constant = None
        weights = dict.fromkeys(indices, 0)
        for term in stop[:-1].split("+"):
            if term.isdecimal():
                assert constant is None
                constant = decimal(term, 10**15)
            else:
                multiplier, star, previous = term.rpartition("*")
                weight = decimal(multiplier, 8) if star else 1
                assert weight > 0 and previous in weights
                weights[previous] += weight
                assert weights[previous] <= 8
        offsets.append(constant or 0)
        peak = offsets[-1] + sum(weight * maxima[key] for key, weight in weights.items())
        empty |= peak == 0
        multiple |= sum(weight > 0 for weight in weights.values()) >= 2
        maxima[var] = max(0, peak - 1)
        indices.add(var)
    size, height, degree = expression_shape(body, indices, params)
    order = degree + len(loops)
    assert size <= 63 and height <= 24 and order <= 10
    return offsets, order, empty, multiple


def extrapolate(samples, n):
    # The last extra sample must give a vanishing next difference.
    value = 0
    for k in range(len(samples) - 1):
        value += comb(n, k) * samples[0]
        samples = [y - x for x, y in zip(samples, samples[1:])]
    assert samples == [0]
    return value


def control(label, params, offsets, order):
    if label == "alignment":
        def sample(n):
            return sum((x - params["center"])**4 for x in range(n))
    elif label == "queue-lag":
        def sample(n):
            return -7 * sum((j - i)**4 for i in range(n) for j in range(2 * i + 1))
    elif label == "checkpoints":
        def sample(n):
            return sum((a + 1) * (e - a)**4 for a, b, c, d, e in combinations(range(n), 5))
    elif label == "dispatch":
        def sample(n):
            return sum((x - y) * (x + y - 2 * z)**4 + params["fee"]
                       for x, y in product(range(n), repeat=2)
                       for z in range(8 * (x + y) + 1))
    elif label == "panel-fit":
        box = product(range(3), range(3), range(7), range(2), range(23))
        return sum((r + 1) * (m - i - j + k - r + params["offset"])**4
                   for i, j, k, r, m in box
                   if j <= i and k <= 2 * i + j and m <= 2 * k + 8 * r + j)
    elif label == "bias-gap":
        c = params["c"]
        return sum(8 * c * d * (d * d + c * c)
                   for i in range(7) for d in range(-4, i + 1))
    elif label == "batch-size":
        t = params["target"]
        return sum(comb(4, j) * (-t)**(4 - j) * i**j * sum(x**j for x in range(8 * i + 1))
                   for j in range(5) for i in range(11))
    else:
        assert label == "empty-tray" and offsets[0] == 1
        assert all(8 * i == 0 for i in range(offsets[0]))
        return 0
    return extrapolate([sample(k) for k in range(order + 2)], offsets[0])


def check():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8
    labels, texts = set(), set()
    deep = huge = 0
    empty = multiple = signed = False
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, source, params, expected = case
        assert type(label) is str and label.isascii() and label.islower()
        assert all(w.isalpha() for w in label.split("-"))
        assert label not in labels and source not in texts
        labels.add(label)
        texts.add(source)
        offsets, order, no_rows, joint_bound = validate(source, params)
        empty |= no_rows
        multiple |= joint_bound
        signed |= any(v < 0 for v in params.values()) or source.startswith("sum(-")
        deep += len(offsets) == 5
        huge += offsets[0] == 10**15
        assert type(expected) is int
        assert expected == control(label, params, offsets, order), label
    assert deep >= 2 and huge >= 2
    assert empty and multiple and signed
    print("Checked all eight totals and source constraints")


if __name__ == "__main__":
    check()
