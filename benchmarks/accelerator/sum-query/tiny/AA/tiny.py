"""One-shot integer sums on tiny trees of table comparisons."""

from bisect import bisect_left, bisect_right
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


def _relation(op):
    if op == "==":
        return eq
    if op == "!=":
        return ne
    if op == "<":
        return lt
    if op == "<=":
        return le
    if op == ">":
        return gt
    return ge


def _scaled(tables, atom, n):
    if type(atom) is int:
        return atom * n
    table = tables[atom[1]]
    return (n // len(table)) * sum(map(itemgetter(atom[2]), table))


def _free(tables, expr):
    """Answer a single atom or pair of atoms on an unrestricted product."""
    n = 1
    for table in tables:
        n *= len(table)
    if type(expr) is int or expr[0] == "col":
        return _scaled(tables, expr, n)
    op, u, v = expr
    if (type(u) is tuple and u[0] != "col") or (type(v) is tuple and v[0] != "col"):
        return None
    if type(u) is tuple and type(v) is tuple and u[1] == v[1]:
        # These fields must come from the same physical row.
        rows = tables[u[1]]
        i, j = u[2], v[2]
        if op == "*":
            total = sum(row[i] * row[j] for row in rows)
        elif op == "+":
            total = sum(row[i] + row[j] for row in rows)
        else:
            total = sum(row[i] - row[j] for row in rows)
        return (n // len(rows)) * total
    left = _scaled(tables, u, n)
    right = _scaled(tables, v, n)
    if op == "*":
        # Both marginal sums include the common multiplicity n.
        return left * right // n
    return left + right if op == "+" else left - right


def _bind(expr, slots):
    """Return a constant, a column descriptor or a zero-argument reader."""
    if type(expr) is int:
        return expr
    op, u, v = expr
    if op == "col":
        if slots[u]:
            return slots[u][v]
        slots[u] = ()
        return expr

    return _combine(slots, op, _bind(u, slots), _bind(v, slots))


def _combine(slots, op, left, right):
    """Read columns directly inside their owning arithmetic operation."""
    if type(left) is tuple and type(right) is tuple:
        _, i, a = left
        _, j, b = right
        if op == "*":
            return lambda: slots[i][a] * slots[j][b]
        if op == "+":
            return lambda: slots[i][a] + slots[j][b]
        return lambda: slots[i][a] - slots[j][b]

    combine = mul if op == "*" else add if op == "+" else sub
    if type(left) is tuple:
        _, i, a = left
        if type(right) is int:
            return lambda: combine(slots[i][a], right)
        return lambda: combine(slots[i][a], right())
    if type(right) is tuple:
        _, j, b = right
        if type(left) is int:
            return lambda: combine(left, slots[j][b])
        return lambda: combine(left(), slots[j][b])
    if type(left) is int:
        if type(right) is int:
            return combine(left, right)
        return lambda: combine(left, right())
    if type(right) is int:
        return lambda: combine(left(), right)
    return lambda: combine(left(), right())


def _read(slots, i, k):
    return lambda: slots[i][k]


def _counts(rows, op, b):
    """Return the number of rows satisfying key op row[b] for each key."""
    n = len(rows)
    if n == 1:
        test = _relation(op)
        value = rows[0][b]
        return lambda key: test(key, value)
    column = map(itemgetter(b), rows)
    if op == "==" or op == "!=":
        count = tuple(column).count
        if op == "==":
            return count
        return lambda key: n - count(key)
    keys = sorted(column)
    if op == "<":
        return lambda key: n - bisect_right(keys, key)
    if op == "<=":
        return lambda key: n - bisect_left(keys, key)
    if op == ">":
        return lambda key: bisect_left(keys, key)
    return lambda key: bisect_right(keys, key)


def _pair(tables, edge, expr):
    """Handle two filtered tables without creating a chain of calls."""
    left, right = tables
    _, a, op, b = edge
    if type(expr) is int:
        count = _counts(right, op, b)
        return expr * sum(map(count, map(itemgetter(a), left)))
    kind, u, v = expr
    if kind == "col":
        if u == 1:
            left, right, a, b = right, left, b, a
            if op[0] in "<>":
                op = (">" if op[0] == "<" else "<") + op[1:]
        count = _counts(right, op, b)
        return sum(row[v] * count(row[a]) for row in left)
    if (type(u) is not tuple or type(v) is not tuple or
            u[0] != "col" or v[0] != "col" or u[1] == v[1]):
        return None
    combine = mul if kind == "*" else add if kind == "+" else sub
    sign = 1
    if u[1] == 1:
        u, v = v, u
        if kind == "-":
            sign = -1
    i, j = u[2], v[2]
    if op == "==":
        return sign * sum(combine(x[i], y[j]) for x in left for y in right if x[a] == y[b])
    test = _relation(op)
    return sign * sum(combine(x[i], y[j]) for x in left for y in right if test(x[a], y[b]))


def _weight(slots, p, a, count, visit):
    if visit is None:
        return lambda: count(slots[p][a])

    def weighted():
        n = count(slots[p][a])
        return n * visit() if n else 0

    return weighted


def _loop(slots, i, rows, visit, edge):
    if edge is None:
        def free():
            total = 0
            for row in rows:
                slots[i] = row
                total += visit()
            return total

        return free
    p, a, op, b = edge
    if op == "==":
        def equal():
            key = slots[p][a]
            total = 0
            for row in rows:
                if row[b] == key:
                    slots[i] = row
                    total += visit()
            return total

        return equal
    test = _relation(op)

    def filtered():
        key = slots[p][a]
        total = 0
        for row in rows:
            if test(key, row[b]):
                slots[i] = row
                total += visit()
        return total

    return filtered


def solve(tables, edges, expr):
    if not all(tables) or (type(expr) is int and expr == 0):
        return 0
    if not edges:
        if type(expr) is int:
            return len(tables[0]) * expr
        if expr[0] == "col":
            return sum(map(itemgetter(expr[2]), tables[0]))
    for edge in edges:
        if edge[2] != "*":
            if len(edges) == 1:
                result = _pair(tables, edge, expr)
                if result is not None:
                    return result
            break
    else:
        result = _free(tables, expr)
        if result is not None:
            return result

    # During binding a singleton is already fixed, None is unused and ()
    # marks a row needed by a column read or a later comparison.
    slots = [t[0] if len(t) == 1 else None for t in tables]
    visit = _bind(expr, slots)
    factor = 1
    if type(visit) is int:
        if not visit:
            return 0
        factor, visit = visit, None
    elif type(visit) is tuple:
        visit = _read(slots, visit[1], visit[2])

    # Wrap inner loops first. A child marks its parent before the parent
    # decides whether it can be replaced by a simple count.
    for i in range(len(tables) - 1, -1, -1):
        rows = tables[i]
        edge = edges[i - 1] if i else None
        if edge is None or edge[2] == "*":
            if slots[i] is None:
                factor *= len(rows)
            elif not slots[i]:
                visit = _loop(slots, i, rows, visit, None)
            continue
        p, a, op, b = edge
        if slots[p] and slots[i]:
            if not _relation(op)(slots[p][a], slots[i][b]):
                return 0
            continue
        if not slots[p]:
            slots[p] = ()
        if slots[i] == ():
            visit = _loop(slots, i, rows, visit, edge)
        else:
            count = _counts(rows, op, b)
            if slots[p]:
                factor *= count(slots[p][a])
                if not factor:
                    return 0
            else:
                visit = _weight(slots, p, a, count, visit)
    return factor if visit is None else factor * visit()
