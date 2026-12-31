"""Sum integer formulas using products of row-local sums."""

from math import prod
from operator import itemgetter


def _substitute(tables, expr):
    """A one-row source contributes a fixed value to every choice."""
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return tables[x][0][y] if len(tables[x]) == 1 else expr
    left = _substitute(tables, x)
    right = _substitute(tables, y)
    if type(left) is int and type(right) is int:
        if op == "+":
            return left + right
        if op == "-":
            return left - right
        return left * right
    return op, left, right


def _add(terms, factors, amount):
    value = terms.get(factors, 0) + amount
    if value:
        terms[factors] = value
    else:
        terms.pop(factors, None)


def _terms(expr):
    # Each term is a sorted tuple of factors with an integer coefficient.
    # Factors are (source, "", field) or (source, sign, field, field).
    if type(expr) is int:
        return {(): expr} if expr else {}
    op, x, y = expr
    if op == "col":
        return {((x, "", y),): 1}

    if (op != "*" and type(x) is tuple and type(y) is tuple
            and x[0] == y[0] == "col" and x[1] == y[1]):
        # Keep a local binomial intact for a fused product loop.
        source, a, b = x[1], x[2], y[2]
        if a == b:
            return {((source, "", a),): 2} if op == "+" else {}
        sign = 1
        if a > b:
            a, b = b, a
            if op == "-":
                sign = -1
        return {((source, op, a, b),): sign}

    left = _terms(x)
    if op == "*" and not left:
        return {}
    right = _terms(y)
    if op != "*":
        for factors, coefficient in right.items():
            _add(left, factors, coefficient if op == "+" else -coefficient)
        return left

    result = {}
    for a, u in left.items():
        for b, v in right.items():
            _add(result, tuple(sorted(a + b)), u * v)
    return result


def _product_sum(rows, factors):
    """Sum one monomial of fields from the same physical row."""
    fields = tuple(f[2] for f in factors)
    if len(fields) == 1:
        return sum(map(itemgetter(fields[0]), rows))
    if len(fields) == 2:
        a, b = fields
        return sum(r[a] * r[b] for r in rows)
    if len(fields) == 3:
        a, b, c = fields
        return sum(r[a] * r[b] * r[c] for r in rows)
    if len(fields) == 4:
        a, b, c, d = fields
        return sum(r[a] * r[b] * r[c] * r[d] for r in rows)

    # A high degree still uses at most four distinct fields.
    powers = tuple((k, fields.count(k)) for k in range(4) if k in fields)
    a, i = powers[0]
    if len(powers) == 1:
        return sum(r[a] ** i for r in rows)
    b, j = powers[1]
    if len(powers) == 2:
        return sum(r[a] ** i * r[b] ** j for r in rows)
    c, k = powers[2]
    if len(powers) == 3:
        return sum(r[a] ** i * r[b] ** j * r[c] ** k for r in rows)
    d, m = powers[3]
    return sum(r[a] ** i * r[b] ** j * r[c] ** k * r[d] ** m for r in rows)


def _pair_sum(rows, left, right):
    # Sorting puts single fields first and sums before differences.
    _, op, c, d = right
    a = left[2]
    if not left[1]:
        if op == "+":
            return sum(r[a] * (r[c] + r[d]) for r in rows)
        return sum(r[a] * (r[c] - r[d]) for r in rows)
    b = left[3]
    if left == right:
        total = 0
        if op == "+":
            for r in rows:
                x = r[a] + r[b]
                total += x * x
        else:
            for r in rows:
                x = r[a] - r[b]
                total += x * x
        return total
    if op == "+":
        return sum((r[a] + r[b]) * (r[c] + r[d]) for r in rows)
    if left[1] == "+":
        return sum((r[a] + r[b]) * (r[c] - r[d]) for r in rows)
    return sum((r[a] - r[b]) * (r[c] - r[d]) for r in rows)


def _moment(rows, factors, cache):
    found = cache.get(factors)
    if found is not None:
        return found
    if not factors[-1][1]:
        value = _product_sum(rows, factors)
    elif len(factors) == 2:
        value = _pair_sum(rows, *factors)
    elif len(factors) > 2 and factors[0] == factors[-1]:
        # Equal endpoints of a sorted tuple imply one repeated binomial.
        _, op, a, b = factors[0]
        power = len(factors)
        if op == "+":
            value = sum((r[a] + r[b]) ** power for r in rows)
        else:
            value = sum((r[a] - r[b]) ** power for r in rows)
    else:
        # Distribute only this source's remaining binomials. Single sums
        # can reuse column totals already requested by other terms.
        source, op, a, b = factors[-1]
        prefix = factors[:-1]
        x = tuple(sorted(prefix + ((source, "", a),)))
        y = tuple(sorted(prefix + ((source, "", b),)))
        u = _moment(rows, x, cache)
        v = _moment(rows, y, cache)
        value = u + v if op == "+" else u - v
    cache[factors] = value
    return value


def _sources(expr):
    if type(expr) is int:
        return 0
    op, x, y = expr
    if op == "col":
        return 1 << x
    return _sources(x) | _sources(y)


def _total(tables, sizes, choices, expr):
    if type(expr) is int:
        return choices * expr
    op, x, y = expr
    if op == "col":
        return (choices // sizes[x]) * sum(map(itemgetter(y), tables[x]))
    if op == "*":
        if type(x) is int:
            return x * _total(tables, sizes, choices, y) if x else 0
        if type(y) is int:
            return y * _total(tables, sizes, choices, x) if y else 0
        if not (_sources(x) & _sources(y)):
            # Both full totals include all choices. Independence means
            # their product counts each joint contribution choices times.
            left = _total(tables, sizes, choices, x)
            if not left:
                return 0
            return left * _total(tables, sizes, choices, y) // choices

    cache = {}
    total = 0
    for factors, coefficient in _terms(expr).items():
        unused = choices
        start = 0
        while start < len(factors):
            source = factors[start][0]
            end = start + 1
            while end < len(factors) and factors[end][0] == source:
                end += 1
            coefficient *= _moment(tables[source], factors[start:end], cache)
            if not coefficient:
                break
            unused //= sizes[source]
            start = end
        total += coefficient * unused
    return total


def solve(tables, expr):
    sizes = tuple(map(len, tables))
    choices = prod(sizes)
    if not choices:
        return 0
    if 1 in sizes:
        expr = _substitute(tables, expr)
    return _total(tables, sizes, choices, expr)
