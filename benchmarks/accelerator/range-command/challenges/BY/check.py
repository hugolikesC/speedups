"""Check text structure without executing it, then cross-check all totals."""

import keyword
from os.path import dirname
import sys

sys.path.insert(0, dirname(__file__))
from stress import cases


def name(word):
    assert word.isascii() and word.isidentifier() and word[0].isalpha()
    assert not keyword.iskeyword(word) and not keyword.issoftkeyword(word)
    assert word not in ("sum", "range")


def number(word, limit):
    assert word.isascii() and word.isdecimal()
    assert word == "0" or word[0] != "0"
    value = int(word)
    assert value <= limit
    return value


def check_stop(text, earlier):
    constant = None
    factors = {}
    for term in text.split(" + "):
        if term.isdecimal():
            assert constant is None
            constant = number(term, 10**15)
            continue
        parts = term.split(" * ")
        assert 1 <= len(parts) <= 2 and parts[-1] in earlier
        factor = number(parts[0], 8) if len(parts) == 2 else 1
        key = parts[-1]
        factors[key] = factors.get(key, 0) + factor
        assert 1 <= factor <= factors[key] <= 8
    return constant or 0, len(factors)


def check_expression(text, indices, params):
    # This scan only propagates sizes and degrees. Count the operator
    # and name-load nodes too, giving a conservative size check.
    for symbol in "()+-*":
        text = text.replace(symbol, " " + symbol + " ")
    words = text.split()
    assert all(key in words for key in params)
    priority = {"+": 1, "-": 1, "*": 2}

    def shape(pos, minimum):
        word = words[pos]
        pos += 1
        if word == "(":
            pos, nodes, depth, degree = shape(pos, 1)
            assert words[pos] == ")"
            pos += 1
        elif word == "-":
            number(words[pos], 1000000)
            pos += 1
            nodes, depth, degree = 3, 2, 0
        elif word.isdecimal():
            number(word, 1000000)
            nodes, depth, degree = 1, 1, 0
        else:
            assert word in indices or word in params
            nodes, depth, degree = 2, 2, int(word in indices)
        while pos < len(words) and priority.get(words[pos], 0) >= minimum:
            op = words[pos]
            pos, count, height, power = shape(pos + 1, priority[op] + 1)
            nodes += count + 2
            depth = max(depth, height) + 1
            degree = degree + power if op == "*" else max(degree, power)
        return pos, nodes, depth, degree

    end, nodes, depth, degree = shape(0, 1)
    assert end == len(words) and nodes <= 63 and depth <= 24
    assert degree + len(indices) <= 10


def schema(record):
    assert type(record) is tuple and len(record) == 4
    label, source, params, expected = record
    assert type(label) is str and label.isascii() and len(label) <= 40
    assert all(part.isalpha() and part.islower() for part in label.split("-"))
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert all(c.isalnum() or c in " _()+-*" for c in source)
    assert source.startswith("sum(") and source.endswith("))")
    assert type(params) is dict and type(expected) is int
    for key, value in params.items():
        assert type(key) is str and type(value) is int and abs(value) <= 1000000
        name(key)
    expr, *clauses = source[4:-1].split(" for ")
    assert 1 <= len(clauses) <= 5
    indices, stops = (), ()
    for clause in clauses:
        index, stop = clause.split(" in range(")
        name(index)
        assert len(index) == 1 and index not in indices and index not in params
        assert stop.endswith(")")
        stops += (check_stop(stop[:-1], indices),)
        indices += (index,)
    check_expression(expr, indices, params)
    return stops


def verify_totals(records):
    totals = {label: answer for label, _, _, answer in records}
    n = 10**15
    first = n * (n - 1) // 2
    second = n * (n - 1) * (2*n - 1) // 6
    # Expand consecutive cubes and sum the odd-width rows independently.
    assert totals["capacity-credit"] == 3*second + 3*first + 2*n - n*1000000**5
    assert totals["tier-balance"] == 12*second + 6*first + (3 - 4*n)*(2*first + n)

    def bill(length):
        squares = (length - 1) * length * (2*length - 1) // 6
        return squares - n*length*(length - 1) + (n*n + 1)*length

    assert totals["tail-fee"] == bill(n + 1) - bill(n)
    weights = (12, -48, 72, -48, 12)
    assert totals["catalogue-audit"] == sum(w*(n+i)**4 for i, w in enumerate(weights))

    # Sum the final range analytically for each of the 48 small prefixes.
    mixed = 0
    for k in range(3):
        for l in range(4):
            base = n + 2*k + 5*l
            for displacement, sign in ((0, -1), (7, 1), (8, 1), (15, -1)):
                size = base + displacement
                mixed += sign * size * (size - 1) // 2
    assert totals["option-overlap"] == mixed

    # Reflection and exchanging endpoints cancel the large signed terms.
    assert totals["slot-credit"] == sum(i*(i - 4) for i in range(7))
    assert totals["route-fees"] == sum((i+j)*(i+j-3)//2 for i in range(4) for j in range(4))
    assert totals["empty-window"] == 0


def check():
    records = cases()
    assert type(records) is tuple and len(records) == 8 and records == cases()
    shapes = tuple(schema(record) for record in records)
    assert len({r[0] for r in records}) == len({r[1] for r in records}) == 8
    assert sum(len(s) == 5 for s in shapes) >= 2
    assert sum(s[0][0] == 10**15 for s in shapes) >= 2
    assert any((0, 0) in s[1:] for s in shapes)
    assert any(parents >= 2 for s in shapes for _, parents in s)
    assert any(r[3] < 0 for r in records) and any(r[3] > 0 for r in records)
    verify_totals(records)
    print("Eight schemas and all eight exact totals verified")


if __name__ == "__main__":
    check()
