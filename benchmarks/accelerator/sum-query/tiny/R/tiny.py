"""Exact sums for tiny ordered tables, with a fast path for row-local factors."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, repeat
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


def _test(op):
    if op == "==":
        return eq
    if op == "<":
        return lt
    if op == "<=":
        return le
    if op == ">":
        return gt
    if op == ">=":
        return ge
    if op == "!=":
        return ne
    return None


def _stream(expr, rows, length):
    """One lazy stream per arithmetic node. Each column view has equal length."""
    if type(expr) is int:
        return repeat(expr, length)
    op, x, y = expr
    if op == "col":
        return map(itemgetter(y), rows[x])
    fn = mul if op == "*" else add if op == "+" else sub
    return map(fn, _stream(x, rows, length), _stream(y, rows, length))


def _one(expr, tables):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return tables[x][0][y]
    a = _one(x, tables)
    b = _one(y, tables)
    return a * b if op == "*" else a + b if op == "+" else a - b


def _owner(expr):
    """One table number, -1 for a constant or -2 for a mixed expression."""
    if type(expr) is int:
        return -1
    op, x, y = expr
    if op == "col":
        return x
    first = _owner(x)
    if first == -2:
        return -2
    second = _owner(y)
    if first == -1:
        return second
    return first if second == -1 or first == second else -2


def _factor(expr, tables, weights):
    """Collect row-local factors and return their scalar multiplier, or None."""
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "*":
        left = _factor(x, tables, weights)
        if left is None or left == 0:
            return left
        right = _factor(y, tables, weights)
        return None if right is None else left * right
    if op == "col":
        i = x
        part = map(itemgetter(y), tables[i])
    else:
        i = _owner(expr)
        if i == -2:
            return None
        if i == -1:
            return _one(expr, ())
        part = _stream(expr, tables, len(tables[i]))
    prior = weights[i]
    weights[i] = part if prior is None else map(mul, prior, part)
    return 1


def _totals(parents, a, op, rows, b, weights):
    """Sum matching child weights for each parent. Missing weights mean ones."""
    n = len(rows)
    if n <= 3:
        test = _test(op)
        u = rows[0][b]
        if n == 1:
            w = 1 if weights is None else next(iter(weights))
            return [w if test(row[a], u) else 0 for row in parents]
        v = rows[1][b]
        if n == 2:
            x, y = (1, 1) if weights is None else weights
        else:
            z = rows[2][b]
            x, y, w = (1, 1, 1) if weights is None else weights
            # Rows sharing a key have identical eligibility, even with opposite weights.
            if z == u:
                x += w
            elif z == v:
                y += w
            elif u == v:
                x, y, v = x + y, w, z
            else:
                return [(x if test(row[a], u) else 0) + (y if test(row[a], v) else 0)
                        + (w if test(row[a], z) else 0) for row in parents]
        if u == v:
            both = x + y
            return [both if test(row[a], u) else 0 for row in parents]
        return [(x if test(row[a], u) else 0) + (y if test(row[a], v) else 0)
                for row in parents]

    if op == "==" or op == "!=":
        groups = {}
        get = groups.get
        for row, value in zip(rows, repeat(1) if weights is None else weights):
            key = row[b]
            groups[key] = get(key, 0) + value
        if op == "==":
            return [get(row[a], 0) for row in parents]
        total = sum(groups.values())
        return [total - get(row[a], 0) for row in parents]

    keys = list(map(itemgetter(b), rows))
    if n * len(parents) <= 64:
        test = _test(op)
        if weights is None:
            return [sum(test(p[a], k) for k in keys) for p in parents]
        values = list(weights)
        return [sum(v for k, v in zip(keys, values) if test(p[a], k)) for p in parents]

    # p < k and p >= k both split after ties. The other two split before ties.
    split = bisect_right if op == "<" or op == ">=" else bisect_left
    prefix = op == ">" or op == ">="
    if weights is None:
        keys.sort()
        if prefix:
            return [split(keys, p[a]) for p in parents]
        return [n - split(keys, p[a]) for p in parents]
    values = list(weights)
    order = sorted(range(n), key=keys.__getitem__)
    keys = list(map(keys.__getitem__, order))
    sums = list(accumulate(map(values.__getitem__, order), initial=0))
    if prefix:
        return [sums[split(keys, p[a])] for p in parents]
    total = sums[-1]
    return [total - sums[split(keys, p[a])] for p in parents]


def _pair_sum(tables, edge, op, left, right):
    """Add or subtract one column from each table without storing a join."""
    parents, children = tables
    _, a, relation, b = edge
    reverse = left[1] == 1
    if reverse:
        left, right = right, left
    x, y = left[2], right[2]
    sign = 1 if op == "+" else -1
    if relation == "*":
        total = (len(children) * sum(map(itemgetter(x), parents))
                 + sign * len(parents) * sum(map(itemgetter(y), children)))
    else:
        test = _test(relation)
        total = 0
        for child in children:
            key, value = child[b], sign * child[y]
            for parent in parents:
                if test(parent[a], key):
                    total += parent[x] + value
    return -total if reverse and sign == -1 else total


def _mixed(tables, edges, expr):
    """Record matching row references by table, keeping complete rows aligned."""
    last = len(edges)
    columns = [[] for _ in tables]
    current = [None] * len(tables)
    tests = [_test(edge[2]) for edge in edges]

    # Pass the recursive operation explicitly so no closure cycle retains a job.
    def visit(descend, i):
        out = columns[i]
        start = len(out)
        test = tests[i - 1] if i else None
        if test is not None:
            p, a, _, b = edges[i - 1]
            key = current[p][a]
        if i == last:
            if test is None:
                out.extend(tables[i])
            else:
                for row in tables[i]:
                    if test(key, row[b]):
                        out.append(row)
        else:
            for row in tables[i]:
                if test is None or test(key, row[b]):
                    current[i] = row
                    count = descend(descend, i + 1)
                    if count == 1:
                        out.append(row)
                    elif count:
                        out.extend(repeat(row, count))
        return len(out) - start

    size = visit(visit, 0)
    return sum(_stream(expr, columns, size)) if size else 0


def solve(tables, edges, expr):
    """Sum the integer expression over valid physical row selections."""
    if not expr or not all(tables):
        return 0
    if not edges:
        rows = tables[0]
        if type(expr) is int:
            return expr * len(rows)
        if expr[0] == "col":
            return sum(map(itemgetter(expr[2]), rows))
        if len(rows) == 1:
            return _one(expr, tables)
        return sum(_stream(expr, tables, len(rows)))
    if len(tables[0]) == 1 and max(map(len, tables)) == 1:
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not _test(op)(tables[p][0][a], tables[i][0][b]):
                return 0
        return _one(expr, tables)

    if len(edges) == 1 and type(expr) is tuple and expr[0] in ("+", "-"):
        op, x, y = expr
        if type(x) is tuple and type(y) is tuple and x[0] == y[0] == "col" and x[1] != y[1]:
            return _pair_sum(tables, edges[0], op, x, y)

    weights = [None] * len(tables)
    if type(expr) is int:
        scale = expr
    elif expr[0] == "col":
        _, i, k = expr
        weights[i] = map(itemgetter(k), tables[i])
        scale = 1
    else:
        scale = _factor(expr, tables, weights)
    if scale is None:
        return _mixed(tables, edges, expr)
    if not scale:
        return 0
    for i in range(len(edges), 0, -1):
        p, a, op, b = edges[i - 1]
        child = weights[i]
        if op == "*":
            scale *= len(tables[i]) if child is None else sum(child)
            if not scale:
                return 0
        else:
            totals = _totals(tables[p], a, op, tables[i], b, child)
            if i > 1 and not any(totals):
                return 0
            parent = weights[p]
            weights[p] = totals if parent is None else map(mul, parent, totals)
    return scale * (len(tables[0]) if weights[0] is None else sum(weights[0]))
