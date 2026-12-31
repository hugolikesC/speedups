"""Exact scalar sums over small predicate trees."""

from itertools import repeat
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


def _reads(expr):
    if type(expr) is int:
        return 0
    op, x, y = expr
    if op == "col":
        return 1 << x
    return _reads(x) | _reads(y)


def _one(expr, columns):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return columns[x][0][y]
    left, right = _one(x, columns), _one(y, columns)
    if op == "*":
        return left * right
    return left + right if op == "+" else left - right


def _stream(expr, columns, size):
    if type(expr) is int:
        return repeat(expr, size)
    op, x, y = expr
    if op == "col":
        return map(itemgetter(y), columns[x])
    fn = mul if op == "*" else add if op == "+" else sub
    return map(fn, _stream(x, columns, size), _stream(y, columns, size))


def _walk(plan, depth, bound):
    i, rows, p, a, test, b, out = plan[depth]
    key = bound[p][a] if test is not None else None
    depth += 1
    hits = 0
    if depth == len(plan):
        # The last constrained table cannot itself have a later child.
        if out is None:
            for row in rows:
                if test(key, row[b]):
                    hits += 1
            return hits
        before = len(out)
        for row in rows:
            if test(key, row[b]):
                out.append(row)
        return len(out) - before

    for row in rows:
        if test is not None and not test(key, row[b]):
            continue
        bound[i] = row
        count = _walk(plan, depth, bound)
        if count:
            hits += count
            if out is not None:
                if count == 1:
                    out.append(row)
                else:
                    out.extend(repeat(row, count))
    return hits


def solve(tables, edges, expr):
    """For up to 4096 choices before filters and at most 128 rows per table."""
    if not all(tables) or expr == 0:
        return 0
    if not edges:
        n = len(tables[0])
        if type(expr) is int:
            return expr * n
        if n == 1:
            return _one(expr, tables)
        return sum(_stream(expr, tables, n))

    tests = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge, "*": None}
    if max(map(len, tables)) == 1:
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not tests[op](tables[p][0][a], tables[i][0][b]):
                return 0
        return _one(expr, tables)

    joined = 0
    for i, (p, _, op, _) in enumerate(edges, 1):
        if op != "*":
            joined |= (1 << p) | (1 << i)

    needed = _reads(expr)
    columns = [None] * len(tables)
    plan = []
    free = []
    multiplier = 1
    for i, rows in enumerate(tables):
        bit = 1 << i
        if joined & bit:
            p, a, op, b = edges[i - 1] if i else (0, 0, "*", 0)
            if needed & bit:
                columns[i] = []
            plan.append((i, rows, p, a, tests[op], b, columns[i]))
        elif needed & bit:
            free.append(i)
        else:
            multiplier *= len(rows)

    hits = _walk(plan, 0, [None] * len(tables)) if plan else 1
    if not hits:
        return 0
    if not needed:
        return multiplier * hits * _one(expr, tables)

    # Each independent choice becomes a new outer loop. Repeat entire
    # earlier blocks only once, after the final block length is known.
    if free:
        if not (needed & joined):
            # All filtered selections give the same independent sum.
            multiplier *= hits
            hits = 1
        for i in free:
            rows = tables[i]
            if hits == 1:
                columns[i] = rows
            else:
                vector = []
                for row in rows:
                    vector.extend(repeat(row, hits))
                columns[i] = vector
            hits *= len(rows)
        for i, vector in enumerate(columns):
            if vector is not None and len(vector) < hits:
                columns[i] = vector * (hits // len(vector))

    if hits == 1:
        return multiplier * _one(expr, columns)
    return multiplier * sum(_stream(expr, columns, hits))
