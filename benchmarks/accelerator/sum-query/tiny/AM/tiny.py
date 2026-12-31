"""Exact scalar reductions for bounded trees of row selections."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, repeat
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


def _test(op):
    if op == "==":
        return eq
    if op == "<=":
        return le
    if op == ">=":
        return ge
    if op == "<":
        return lt
    if op == ">":
        return gt
    return ne


def _mask(expr):
    if type(expr) is int:
        return 0
    op, a, b = expr
    if op == "col":
        return 1 << a
    return _mask(a) | _mask(b)


def _values(expr, columns):
    # Scalar leaves broadcast over the variable columns. Each arithmetic
    # node runs once over the whole stream, even for a mixed expression.
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        rows = columns[a]
        if len(rows) == 1:
            return rows[0][b]
        return map(itemgetter(b), rows)
    x = _values(a, columns)
    y = _values(b, columns)
    fn = mul if op == "*" else add if op == "+" else sub
    if type(x) is int:
        if type(y) is int:
            return fn(x, y)
        x = repeat(x)
    elif type(y) is int:
        y = repeat(y)
    return map(fn, x, y)


def _sum(values, size):
    return values * size if type(values) is int else sum(values)


def _reverse(op):
    if op == "<":
        return ">"
    if op == ">":
        return "<"
    if op == "<=":
        return ">="
    if op == ">=":
        return "<="
    return op


def _weighted(left, a, op, right, b, x, y):
    # Sum x[i] * y[j] for qualifying pairs. A scalar right side needs only
    # match counts. Otherwise build its weighted groups or ordered prefixes.
    targets = map(itemgetter(a), left)
    keys = map(itemgetter(b), right)
    if op == "==" or op == "!=":
        totals = {}
        get = totals.get
        if type(y) is int:
            for key in keys:
                totals[key] = get(key, 0) + 1
        else:
            for key, value in zip(keys, y):
                totals[key] = get(key, 0) + value
        hit = map(totals.get, targets, repeat(0))
        if op == "!=":
            hit = map(sub, repeat(sum(totals.values())), hit)
    else:
        if type(y) is int:
            keys = sorted(keys)
        else:
            # Apply the same permutation to the keys and the expression.
            keys = list(keys)
            order = sorted(range(len(keys)), key=keys.__getitem__)
            keys = list(map(keys.__getitem__, order))
            weights = map(list(y).__getitem__, order)
            prefix = list(accumulate(weights, initial=0))
        seek = bisect_right if op in (">=", "<") else bisect_left
        hit = map(seek, repeat(keys), targets)
        if type(y) is not int:
            hit = map(prefix.__getitem__, hit)
        if op in ("<", "<="):
            total = len(right) if type(y) is int else prefix[-1]
            hit = map(sub, repeat(total), hit)
    answer = x * sum(hit) if type(x) is int else sum(map(mul, x, hit))
    return answer * y if type(y) is int else answer


def _pairs(tables, i, j, a, op, b, expr):
    # A very small join or a nonseparable formula needs no index. Align
    # matching references directly, without making a tuple per selection.
    left, right = tables[i], tables[j]
    if op == "*":
        n = len(left) * len(right)
        first = left * len(right)
        second = [row for row in right for _ in left]
    else:
        test = _test(op)
        if type(expr) is int:
            count = 0
            for row in left:
                key = row[a]
                for other in right:
                    count += test(key, other[b])
            return count * expr
        first, second = [], []
        for row in left:
            key = row[a]
            for other in right:
                if test(key, other[b]):
                    first.append(row)
                    second.append(other)
        n = len(first)
        if not n:
            return 0
    if len(tables) == 2:
        return _sum(_values(expr, (first, second)), n)
    columns = list(tables)
    columns[i], columns[j] = first, second
    return _sum(_values(expr, columns), n)


def _two(tables, i, j, edge, expr):
    left, right = tables[i], tables[j]
    _, a, op, b = edge
    n, m = len(left), len(right)
    if n == 1 or m == 1:
        if op != "*":
            test = _test(op)
            if n == 1:
                key = left[0][a]
                right = [r for r in right if test(key, r[b])]
            else:
                key = right[0][b]
                left = [r for r in left if test(r[a], key)]
            if not left or not right:
                return 0
            columns = list(tables)
            columns[i], columns[j] = left, right
            return _sum(_values(expr, columns), len(left) * len(right))
        return _sum(_values(expr, tables), n * m)
    if op != "*" and n * m <= 32:
        return _pairs(tables, i, j, a, op, b, expr)

    # Try a single split at the root. Avoid expanding a product of sums.
    second = 1 << j
    both = (1 << i) | second
    if type(expr) is int or expr[0] == "col":
        support = _mask(expr) & both
    else:
        combine, u, v = expr
        us, vs = _mask(u) & both, _mask(v) & both
        support = us | vs
    if support != both:
        if support == second:
            left, right, a, b, op = right, left, b, a, _reverse(op)
        x = _values(expr, tables)
        if op == "*":
            return _sum(x, len(left)) * len(right)
        return _weighted(left, a, op, right, b, x, 1)

    if not us or not vs or us & vs:
        return _pairs(tables, i, j, a, op, b, expr)
    if us == second:
        left, right, a, b, op = right, left, b, a, _reverse(op)
    x, y = _values(u, tables), _values(v, tables)
    if op == "*":
        sx, sy = _sum(x, len(left)), _sum(y, len(right))
        if combine == "*":
            return sx * sy
        sx *= len(right)
        sy *= len(left)
    elif combine == "*":
        return _weighted(left, a, op, right, b, x, y)
    else:
        sx = _weighted(left, a, op, right, b, x, 1)
        sy = _weighted(right, b, _reverse(op), left, a, y, 1)
    return sx + sy if combine == "+" else sx - sy


def _fixed(tables, edges, expr, first, second):
    # At most two sources vary. Each edge to a fixed source is a unary
    # filter. Two varying sources can have at most one edge between them.
    columns = list(tables)
    link = (0, 0, "*", 0)
    for child, edge in enumerate(edges, 1):
        parent, a, op, b = edge
        if op == "*":
            continue
        left, right = columns[parent], columns[child]
        if len(left) > 1 and len(right) > 1:
            link = edge
            continue
        test = _test(op)
        if len(left) > 1:
            key = right[0][b]
            columns[parent] = [r for r in left if test(r[a], key)]
            if not columns[parent]:
                return 0
        elif len(right) > 1:
            key = left[0][a]
            columns[child] = [r for r in right if test(key, r[b])]
            if not columns[child]:
                return 0
        elif not test(left[0][a], right[0][b]):
            return 0
    if second >= 0:
        return _two(columns, first, second, link, expr)
    if first < 0:
        return _values(expr, tables)
    return _sum(_values(expr, columns), len(columns[first]))


def _walk(plan, i, chosen):
    rows, rule, emit, fold = plan[i]
    if rule is not None:
        parent, a, compare, b, cache = rule
        key = chosen[parent][a]
        matches = cache.get(key)
        if matches is None:
            matches = [row for row in rows if compare(key, row[b])]
            cache[key] = matches
        if not matches:
            return 0
        rows = matches
    if i + 1 == len(plan):
        if emit is not None:
            emit.extend(rows)
        return len(rows)
    if fold:
        return len(rows) * _walk(plan, i + 1, chosen)

    # Each accepted prefix contributes a contiguous run of the same row
    # in its own column, one copy for each successful suffix.
    count = 0
    for row in rows:
        chosen[i] = row
        copies = _walk(plan, i + 1, chosen)
        if copies and emit is not None:
            emit.extend(repeat(row, copies))
        count += copies
    return count


def _many(tables, edges, expr):
    parents = 0
    rules = [None]
    for p, a, op, b in edges:
        if op == "*":
            rules.append(None)
        else:
            parents |= 1 << p
            rules.append((p, a, _test(op), b, {}))

    used = _mask(expr)
    if not parents and not used & (used - 1):
        # All other tables simply repeat the same reduction.
        index = used.bit_length() - 1 if used else 0
        result = _sum(_values(expr, tables), len(tables[index]))
        for i, rows in enumerate(tables):
            if i != index:
                result *= len(rows)
        return result

    columns = list(tables)
    plan = []
    for i, rows in enumerate(tables):
        emit = None
        if used & (1 << i) and len(rows) > 1:
            columns[i] = emit = []
        # A non-parent can collapse to a multiplicity when no later
        # projection depends on the number of times the suffix is visited.
        fold = emit is None and not (parents & (1 << i)) and not (used >> (i + 1))
        plan.append((rows, rules[i], emit, fold))
    count = _walk(plan, 0, [None] * len(tables))
    if not count:
        return 0
    return _sum(_values(expr, columns), count)


def solve(tables, edges, expr):
    """Sum over at most 4096 unfiltered choices, with at most 128 rows per table."""
    if not all(tables) or expr == 0:
        return 0
    if not edges:
        rows = tables[0]
        if type(expr) is int:
            return len(rows) * expr
        if expr[0] == "col":
            return sum(map(itemgetter(expr[2]), rows))
        return _sum(_values(expr, tables), len(rows))
    if len(edges) == 1:
        return _two(tables, 0, 1, edges[0], expr)
    first = second = -1
    for i, rows in enumerate(tables):
        if len(rows) > 1:
            if first < 0:
                first = i
            elif second < 0:
                second = i
            else:
                return _many(tables, edges, expr)
    return _fixed(tables, edges, expr, first, second)
