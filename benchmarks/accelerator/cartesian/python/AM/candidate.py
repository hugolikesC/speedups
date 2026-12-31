"""Exact elimination of one independent row source at a time."""

from itertools import groupby, repeat
from math import prod
from operator import add, itemgetter, mul, sub


def _prepare(expr, tables):
    # Leading tag is a table number, -1 for mixed sources or -2 for a scalar.
    if type(expr) is int:
        return (-2, expr)
    op, x, y = expr
    if op == "col":
        if len(tables[x]) == 1:
            return (-2, tables[x][0][y])
        return (x, op, y)

    a = _prepare(x, tables)
    if op == "*" and a == (-2, 0):
        return a
    b = _prepare(y, tables)
    if a[0] == b[0] == -2:
        f = mul if op == "*" else add if op == "+" else sub
        return (-2, f(a[1], b[1]))
    if op == "-" and a == b:
        return (-2, 0)
    if op == "+" and b < a:
        a, b = b, a
    if op == "+" and a == (-2, 0):
        return b
    if op == "-" and b == (-2, 0):
        return a
    if op == "+" and a == b:
        op, a = "*", (-2, 2)

    owner = b[0] if a[0] == -2 else a[0]
    if b[0] != -2 and owner != b[0]:
        owner = -1
    if op != "*":
        return (owner, op, a, b)

    # Flatten products so equal factors become adjacent even across parentheses.
    coefficient = 1
    factors = []
    for child in (a, b):
        if child[0] == -2:
            coefficient *= child[1]
        elif child[1] == "*":
            coefficient *= child[2]
            factors.extend(child[3])
        else:
            factors.append(child)
    if not coefficient:
        return (-2, 0)
    if coefficient == 1 and len(factors) == 1:
        return factors[0]
    return (owner, "*", coefficient, tuple(sorted(factors)))


def _accumulate(terms, key, value):
    value += terms.get(key, 0)
    if value:
        terms[key] = value
    else:
        terms.pop(key, None)


def _expand(node):
    # A term key is an ordered tuple of factors. Keep local sums opaque
    # inside products, distributing only over sums that mix tables.
    source, op = node[:2]
    if source == -2:
        return {(): op} if op else {}
    if op == "col":
        return {(node,): 1}
    if op != "*":
        terms = _expand(node[2])
        for key, value in _expand(node[3]).items():
            _accumulate(terms, key, value if op == "+" else -value)
        return terms

    factors = node[3]
    split = 0
    while split < len(factors) and factors[split][0] == -1:
        split += 1
    terms = {factors[split:]: node[2]}
    for mixed in factors[:split]:
        choices = _expand(mixed)
        result = {}
        for left, a in terms.items():
            for right, b in choices.items():
                _accumulate(result, tuple(sorted(left + right)), a * b)
        terms = result
        if not terms:
            break
    return terms


def _powers(factors):
    if len(factors) == 1:
        return ((factors[0], 1),)
    return tuple((atom, len(tuple(run))) for atom, run in groupby(factors))


def _column(rows, node):
    # Each stream follows exactly the same row order, including duplicates.
    source, op = node[:2]
    if source == -2:
        return repeat(op, len(rows))
    if op == "col":
        return map(itemgetter(node[2]), rows)
    if op == "*":
        values = _product(rows, _powers(node[3]), {})
        return values if node[2] == 1 else map(mul, repeat(node[2]), values)
    f = add if op == "+" else sub
    return map(f, _column(rows, node[2]), _column(rows, node[3]))


def _power(rows, atom, exponent):
    values = _column(rows, atom)
    return values if exponent == 1 else map(pow, values, repeat(exponent))


def _product(rows, powers, saved):
    result = None
    for factor in powers:
        values = saved.get(factor)
        if values is None:
            values = _power(rows, *factor)
        result = values if result is None else map(mul, result, values)
    return result


def _eliminate(source, rows, terms):
    # All terms with one identical local product need just one scalar moment.
    groups = {}
    for key, coefficient in terms.items():
        end = 0
        while end < len(key) and key[end][0] == source:
            end += 1
        groups.setdefault(key[:end], []).append((key[end:], coefficient))

    plans = {local: _powers(local) for local in groups}
    saved = {}
    if len(plans) > 1:
        reuse = {}
        for plan in plans.values():
            for factor in plan:
                if factor[1] > 1 or factor[0][1] != "col":
                    reuse[factor] = reuse.get(factor, 0) + 1
        # Limit retained vectors to three per source, released before the next.
        repeated = [factor for factor, uses in reuse.items() if uses > 1]
        repeated.sort(key=reuse.get, reverse=True)
        for factor in repeated[:3]:
            saved[factor] = tuple(_power(rows, *factor))

    result = {}
    for local, tails in groups.items():
        moment = sum(_product(rows, plans[local], saved)) if local else len(rows)
        if moment:
            for tail, coefficient in tails:
                _accumulate(result, tail, coefficient * moment)
    return result


def solve(tables, expr):
    if not all(tables):
        return 0
    # Each eliminated source accounts for its own cardinality, including
    # terms that omit it. Only untouched sources remain in this product.
    choices = prod(map(len, tables))
    tree = _prepare(expr, tables)
    if tree[0] == -2:
        return tree[1] * choices

    terms = _expand(tree)
    for source, rows in enumerate(tables):
        if not terms:
            return 0
        # A single term has no cross-term reuse left to discover.
        if len(terms) == 1:
            ((key, value),) = terms.items()
            for i, run in groupby(key, itemgetter(0)):
                local = tuple(run)
                data = tables[i]
                choices //= len(data)
                if len(local) == 1:
                    value *= sum(_column(data, local[0]))
                else:
                    value *= sum(_product(data, _powers(local), {}))
                if not value:
                    return 0
            return choices * value
        if any(key and key[0][0] == source for key in terms):
            choices //= len(rows)
            terms = _eliminate(source, rows, terms)
    return choices * terms.get((), 0)
