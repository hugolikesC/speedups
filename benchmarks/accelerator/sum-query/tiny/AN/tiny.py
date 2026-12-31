"""Cold scalar sums on small trees of row choices."""

from bisect import bisect_left, bisect_right
from collections import defaultdict
from itertools import accumulate, repeat
from math import prod
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


def _values(expr, columns):
    # Each iterator reads an aligned sequence of rows. No iterator is
    # advanced until its source has been filled with the matching choices.
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return map(itemgetter(b), columns[a])
    if (op == "-" and a == b) or (op == "*" and (a == 0 or b == 0)):
        return 0
    x = _values(a, columns)
    y = _values(b, columns)
    action = add if op == "+" else sub if op == "-" else mul
    if type(x) is int:
        if type(y) is int:
            return action(x, y)
        x = repeat(x)
    elif type(y) is int:
        y = repeat(y)
    return map(action, x, y)


def _test(op):
    if op == "==":
        return eq
    if op == "!=":
        return ne
    if op == "<":
        return lt
    if op == ">":
        return gt
    return le if op == "<=" else ge


def _reverse(op):
    if op[0] in "<>":
        return ("<" if op[0] == ">" else ">") + op[1:]
    return op


def _counts(target, a, op, leaf, b, weight):
    """Number of extensions of each target row into one eliminated branch."""
    probes = map(itemgetter(a), target)
    keys = list(map(itemgetter(b), leaf))
    if weight is not None:
        buckets = {}
        for key, count in zip(keys, weight):
            buckets[key] = buckets.get(key, 0) + count
        total = sum(weight)
    else:
        total = len(keys)
    if op == "==" or op == "!=":
        if weight is None:
            hits = list(map(keys.count, probes))
        else:
            hits = [buckets.get(x, 0) for x in probes]
        return hits if op == "==" else [total - v for v in hits]

    rank = bisect_left if op in (">", "<=") else bisect_right
    if weight is None:
        keys.sort()
        hits = [rank(keys, x) for x in probes]
    else:
        keys = sorted(buckets)
        prefix = list(accumulate(map(buckets.__getitem__, keys), initial=0))
        hits = [prefix[rank(keys, x)] for x in probes]
    return hits if op in (">", ">=") else [total - v for v in hits]


def _prune(tables, edges, used, weights, live):
    # An unused vertex with two surviving neighbours can still relate them.
    incident = [[] for _ in tables]
    for i, (p, _, op, _) in enumerate(edges, 1):
        if op != "*":
            incident[p].append(i)
            incident[i].append(i)
    todo = [i for i, links in enumerate(incident) if i not in used and len(links) <= 1]
    factor = 1
    while todo:
        i = todo.pop()
        live[i] = False
        if not incident[i]:
            factor *= len(tables[i]) if weights[i] is None else sum(weights[i])
            continue
        edge = incident[i][0]
        p, a, op, b = edges[edge - 1]
        if i == p:
            p, a, b = edge, b, a
            op = _reverse(op)
        counts = _counts(tables[p], a, op, tables[i], b, weights[i])
        if weights[p] is not None:
            counts = list(map(mul, counts, weights[p]))
        if not any(counts):
            return 0
        weights[p] = counts
        incident[p].remove(edge)
        if len(incident[p]) == 1 and p not in used:
            todo.append(p)
    return factor


def _pair(tables, edge, columns, values):
    left, right = tables
    _, a, op, b = edge
    if len(columns) < 2:
        if 1 in columns:
            left, right = right, left
            a, b, op = b, a, _reverse(op)
        counts = _counts(left, a, op, right, b, None)
        if type(values) is int:
            return values * sum(counts)
        next(iter(columns.values())).extend(left)
        return sum(map(mul, values, counts))

    check = _test(op)
    x, y = columns[0], columns[1]
    for first in left:
        key = first[a]
        for second in right:
            if check(key, second[b]):
                x.append(first)
                y.append(second)
    return sum(values)


def _independent(tables, expr):
    # A column used alone needs one scan, even across many other tables.
    size = prod(map(len, tables))
    if type(expr) is int:
        return size * expr
    op, a, b = expr
    if op == "col":
        return (size // len(tables[a])) * sum(map(itemgetter(b), tables[a]))
    if (type(a) is tuple and type(b) is tuple and a[0] == b[0] == "col"
            and a[1] != b[1]):
        left, right = tables[a[1]], tables[b[1]]
        x = sum(map(itemgetter(a[2]), left))
        y = sum(map(itemgetter(b[2]), right))
        if op == "*":
            return size // (len(left) * len(right)) * x * y
        return size // len(left) * x + size // len(right) * (y if op == "+" else -y)

    columns = defaultdict(list)
    values = _values(expr, columns)
    if type(values) is int:
        return size * values
    # Broadcast only referenced tables. Other choices have uniform weight.
    inner = prod(len(tables[i]) for i in columns)
    factor = size // inner
    outer = 1
    for i, column in columns.items():
        rows = tables[i]
        inner //= len(rows)
        if inner == 1:
            column.extend(rows * outer)
        else:
            block = [row for row in rows for _ in range(inner)]
            column.extend(block * outer)
        outer *= len(rows)
    return factor * sum(values)


def _join(tables, edges, columns, values, live, weights):
    # Keep original parent order. A removed parent is already counted.
    plan = []
    for i, active in enumerate(live):
        if active:
            test = None
            p = a = b = 0
            if i:
                p, a, op, b = edges[i - 1]
                if live[p] and op != "*":
                    test = _test(op)
            plan.append((i, p, a, test, b, tables[i], weights[i]))
    chosen = [None] * len(tables)
    copies = [] if any(part[-1] is not None for part in plan) else None
    last = len(plan) - 1

    def visit(level, count):
        i, parent, a, test, b, rows, w = plan[level]
        if test is not None:
            key = chosen[parent][a]
        for j, row in enumerate(rows):
            if test is not None and not test(key, row[b]):
                continue
            ways = count if w is None else count * w[j]
            if not ways:
                continue
            chosen[i] = row
            if level != last:
                visit(level + 1, ways)
            else:
                for ref, dest in columns.items():
                    dest.append(chosen[ref])
                if copies is not None:
                    copies.append(ways)

    visit(0, 1)
    del visit
    return sum(values) if copies is None else sum(map(mul, values, copies))


def solve(tables, edges, expr):
    if not all(tables) or expr == 0:
        return 0
    if not edges:
        values = _values(expr, tables)
        return len(tables[0]) * values if type(values) is int else sum(values)
    if all(len(rows) == 1 for rows in tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not _test(op)(tables[p][0][a], tables[i][0][b]):
                return 0
        values = _values(expr, tables)
        return values if type(values) is int else next(values)

    if all(e[2] == "*" for e in edges):
        return _independent(tables, expr)
    columns = defaultdict(list)
    values = _values(expr, columns)
    if type(values) is int and not values:
        return 0
    if len(edges) == 1:
        return _pair(tables, edges[0], columns, values)

    live = [True] * len(tables)
    weights = [None] * len(tables)
    factor = 1
    if len(columns) < len(tables):
        factor = _prune(tables, edges, columns, weights, live)
        if not factor:
            return 0
        if type(values) is int:
            return factor * values
        if len(columns) == 1:
            i, column = next(iter(columns.items()))
            column.extend(tables[i])
            w = weights[i]
            return factor * (sum(values) if w is None else sum(map(mul, values, w)))
    return factor * _join(tables, edges, columns, values, live, weights)
