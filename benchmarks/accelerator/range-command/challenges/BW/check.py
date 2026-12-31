"""Check the restricted spelling and verify totals using finite differences."""

from keyword import iskeyword
from math import comb, perm, prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def decimal(token):
    assert token.isdigit() and (len(token) == 1 or token[0] != "0")
    return int(token)


def dimensions(text, indices, params, used):
    # This recognizer only counts nodes, depth and degree.
    for symbol in "()+-*":
        text = text.replace(symbol, " " + symbol + " ")
    stream = iter(text.split())
    current = next(stream)

    def take():
        nonlocal current
        word = current
        current = next(stream, None)
        return word

    def atom():
        word = take()
        if word == "(":
            info = expression()
            assert take() == ")"
            return info
        if word in indices:
            return 1, 1, 1
        if word in params:
            assert abs(params[word]) <= 10**6
            used.add(word)
        else:
            if word == "-":
                word = take()
            assert decimal(word) <= 10**6
        return 1, 1, 0

    def multiply():
        count, depth, degree = atom()
        while current == "*":
            take()
            m, h, p = atom()
            count, depth, degree = count + m + 1, 1 + max(depth, h), degree + p
        return count, depth, degree

    def expression():
        count, depth, degree = multiply()
        while current in ("+", "-"):
            take()
            m, h, p = multiply()
            count, depth, degree = count + m + 1, 1 + max(depth, h), max(degree, p)
        return count, depth, degree

    result = expression()
    assert current is None
    return result


def inspect(source, params):
    assert type(source) is str and source.isascii() and source.isprintable()
    assert len(source) <= 1024 and source.startswith("sum(") and source.endswith(")")
    assert type(params) is dict
    for key, value in params.items():
        assert type(key) is str and key.isascii() and key.isalpha() and not iskeyword(key)
        assert key not in ("sum", "range") and type(value) is int
    body, *clauses = source[4:-1].split(" for ")
    assert 1 <= len(clauses) <= 5
    indices = []
    rows = []
    used = set()
    for clause in clauses:
        assert clause.endswith(")")
        name, stop = clause[:-1].split(" in range(")
        assert len(name) == 1 and name.isalpha() and name not in indices and name not in params
        row = [0] * (len(indices) + 1)
        has_offset = False
        for term in stop.split("+"):
            if "*" in term:
                scale, index = term.split("*")
                coefficient = decimal(scale)
                assert 1 <= coefficient <= 8 and index in indices
                row[1 + indices.index(index)] += coefficient
            elif term in indices:
                row[1 + indices.index(term)] += 1
            else:
                assert not has_offset
                has_offset = True
                if term in params:
                    used.add(term)
                    row[0] = params[term]
                else:
                    row[0] = decimal(term)
        assert 0 <= row[0] <= 10**15 and max(row[1:], default=0) <= 8
        rows.append(tuple(row))
        indices.append(name)
    size, depth, degree = dimensions(body, indices, params, used)
    assert used == set(params)
    assert size <= 63 and depth <= 24 and degree + len(indices) == 10
    return rows, size


def differences(values):
    while values:
        yield values[0]
        values = [b - a for a, b in zip(values, values[1:])]


def extrapolate(samples, x):
    return sum(comb(x, k) * c for k, c in enumerate(differences(samples)))


def power_sum(start, count, degree):
    values = [(start + i)**degree for i in range(degree + 1)]
    return sum(comb(count, k + 1) * c for k, c in enumerate(differences(values)))


def independent(label, rows, params):
    n = rows[0][0]
    if label == "test-vectors":
        return power_sum(0, n, 9)
    if label == "review-rebate":
        small = [sum(perm(j, 8) for i in range(m) for j in range(i)) for m in range(11)]
        return params["rebate"] * extrapolate(small, n)
    if label == "balance":
        small = [sum((k - i - j)**7 + params["fee"] for i in range(m)
                     for j in range(2*i + 1) for k in range(2*i + 2*j + 1))
                 for m in range(11)]
        return extrapolate(small, n)
    if label == "queue-loss":
        return -1000000 * sum(power_sum(i + j - k - 1, 8*j + 2*k, 6)
                              for i in range(n) for j in range(i+1) for k in range(j+1))
    if label == "no-vendors":
        assert rows[2] == (0, 0, 0)
        return 0
    if label == "job-score":
        total = 0
        for i in range(n):
            for j in range(i + 1):
                for k in range(1 + i + j):
                    for h in range(2*j + 1):
                        count = 1 + 2*i + 3*j + k + h
                        base = i + j - k + h + params["delta"]
                        total += params["price"] * power_sum(base, count, 5) - 17 * count
        return total
    if label == "configurations":
        assert [r[0] for r in rows] == [n - i for i in range(5)]
        small = [prod(sum(range(i + 1, m + 5)) for i in range(5)) for m in range(11)]
        return extrapolate(small, n - 4)
    assert label == "rack-stress"
    return sum(power_sum(params["pitch"] * i - params["target"], 8*i + 3, 8)
               for i in range(n))


def main():
    records = cases()
    assert type(records) is tuple and len(records) == 8 and records == cases()
    labels, sources = set(), set()
    five = huge = full = 0
    empty = several = signed = False
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, source, params, expected = record
        assert type(label) is str and label.isascii() and label.islower() and len(label) <= 20
        assert all(part.isalpha() for part in label.split("-"))
        assert label not in labels and source not in sources and type(expected) is int
        labels.add(label)
        sources.add(source)
        rows, size = inspect(source, params)
        five += len(rows) == 5
        huge += rows[0][0] == 10**15
        full += size == 63
        empty |= any(not any(row) for row in rows[1:])
        several |= any(sum(c > 0 for c in row[1:]) >= 2 for row in rows)
        signed |= expected < 0
        assert independent(label, rows, params) == expected, label
    assert five >= 2 and huge >= 2 and full >= 2 and empty and several and signed
    print("Verified eight maximum-degree challenges and all eight totals.")


if __name__ == "__main__":
    main()
