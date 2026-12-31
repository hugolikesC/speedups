"""Exact scalar sums for small trees of integer rows."""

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
    return ne


def _reads(expr, tables):
    """A reference to a singleton is constant on every surviving selection."""
    if type(expr) is int:
        return 0
    op, x, y = expr
    if op == "col":
        return 1 << x if len(tables[x]) > 1 else 0
    return _reads(x, tables) | _reads(y, tables)


def _column(expr, rows):
    """Visit each arithmetic node once to form a scalar or a stream."""
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        source = rows[x]
        if len(source) == 1:
            return source[0][y]
        return map(itemgetter(y), source)
    left = _column(x, rows)
    right = _column(y, rows)
    fn = mul if op == "*" else add if op == "+" else sub
    if type(left) is int:
        if type(right) is int:
            return fn(left, right)
        left = repeat(left)
    elif type(right) is int:
        right = repeat(right)
    return map(fn, left, right)


def _total(expr, rows, count, weights):
    values = _column(expr, rows)
    if type(values) is int:
        return values * (count if weights is None else sum(weights))
    if weights is None:
        return sum(values)
    return sum(map(mul, values, weights))


def _counts(parents, a, op, children, b, weights):
    """For each parent row, count compatible physical child selections."""
    if len(parents) == 1:
        test = _test(op)
        key = parents[0][a]
        good = map(test, repeat(key), map(itemgetter(b), children))
        return [sum(good) if weights is None else sum(map(mul, good, weights))]
    if len(children) == 1:
        test = _test(op)
        key = children[0][b]
        copies = 1 if weights is None else weights[0]
        return [copies if test(parent[a], key) else 0 for parent in parents]
    if len(children) == 2:
        # Two tests per parent avoid building a dictionary or a sorted index.
        test = _test(op)
        x, y = children[0][b], children[1][b]
        if weights is None:
            return [test(r[a], x) + test(r[a], y) for r in parents]
        u, v = weights
        return [(u if test(r[a], x) else 0) + (v if test(r[a], y) else 0)
                for r in parents]

    if op in ("==", "!=") or weights is not None:
        bins = {}
        get = bins.get
        for child, w in zip(children, repeat(1) if weights is None else weights):
            key = child[b]
            bins[key] = get(key, 0) + w
        if op == "==":
            return [get(row[a], 0) for row in parents]
        if op == "!=":
            total = sum(bins.values())
            return [total - get(row[a], 0) for row in parents]
        keys = sorted(bins)
        prefix = list(accumulate(map(bins.__getitem__, keys), initial=0))
    else:
        keys = sorted(map(itemgetter(b), children))
        prefix = None

    cut = bisect_right if op in ("<", ">=") else bisect_left
    indices = map(cut, repeat(keys), map(itemgetter(a), parents))
    values = indices if prefix is None else map(prefix.__getitem__, indices)
    if op in ("<", "<="):
        total = len(keys) if prefix is None else prefix[-1]
        return [total - x for x in values]
    return list(values)


def _one_source(tables, edges, keep, weights, expr):
    """Only one table varies in the arithmetic. The retained edges form a path."""
    source = keep.bit_length() - 1
    keep &= keep - 1
    while keep:
        i = (keep & -keep).bit_length() - 1
        p, a, op, b = edges[i - 1]
        # Count from ancestor to descendant, reversing the comparison.
        if op == "<":
            op = ">"
        elif op == "<=":
            op = ">="
        elif op == ">":
            op = "<"
        elif op == ">=":
            op = "<="
        counts = _counts(tables[i], b, op, tables[p], a, weights[p])
        if weights[i] is not None:
            counts = list(map(mul, counts, weights[i]))
        if not any(counts):
            return 0
        weights[i] = counts
        keep &= keep - 1
    return _total(expr, tables, len(tables[source]), weights[source])


def _multiplicity(mask, tables, weights):
    copies = 1
    while mask:
        i = (mask & -mask).bit_length() - 1
        copies *= len(tables[i]) if weights[i] is None else sum(weights[i])
        mask &= mask - 1
    return copies


def _cross(tables, keep, weights, expr):
    """Align only the columns read by an independent product."""
    if keep & (keep - 1) == 0:
        i = keep.bit_length() - 1
        return _total(expr, tables, len(tables[i]), weights[i])

    # Expanding by runs avoids creating a tuple for each possible selection.
    rows = list(tables)
    count = 1
    mass = None
    for i in range(len(tables) - 1, -1, -1):
        if keep & (1 << i):
            table = tables[i]
            w = weights[i]
            if w is not None:
                expanded = [x for x in w for _ in range(count)]
                mass = expanded if mass is None else list(map(mul, expanded, mass * len(table)))
            elif mass is not None:
                mass *= len(table)
            if count > 1:
                rows[i] = [row for row in table for _ in range(count)]
            count *= len(table)
    for i, values in enumerate(rows):
        if keep & (1 << i) and len(values) < count:
            rows[i] = values * (count // len(values))
    return _total(expr, rows, count, mass)


def _pair(tables, edge, expr):
    """Both tables are read and there are no other constraints."""
    _, a, op, b = edge
    test = _test(op)
    left, right = [], []
    for parent in tables[0]:
        key = parent[a]
        for child in tables[1]:
            if test(key, child[b]):
                left.append(parent)
                right.append(child)
    return _total(expr, (left, right), len(left), None) if left else 0


def _filtered(tables, edges, expr, reads, keep, weights):
    """Descend only through matching prefixes. Store row references by column."""
    chosen = [None] * len(tables)
    rows = list(tables)
    plan = []
    weighted = False
    for i, table in enumerate(tables):
        if keep & (1 << i):
            p, a, op, b = edges[i - 1] if i else (0, 0, "*", 0)
            test = None if op == "*" else _test(op)
            target = None
            if reads & (1 << i):
                target = rows[i] = []
            if weights[i] is not None:
                weighted = True
            plan.append((i, table, p, a, test, b, weights[i], target))

    last = len(plan) - 1
    mass = [] if weighted else None

    def walk(recurse, depth, multiplier):
        i, table, p, a, test, b, w, target = plan[depth]
        key = chosen[p][a] if test is not None else 0
        # The last retained table must be read by the arithmetic.
        if depth == last and not weighted:
            if test is None:
                target.extend(table)
                return len(table)
            start = len(target)
            for row in table:
                if test(key, row[b]):
                    target.append(row)
            return len(target) - start
        count = 0
        for j, row in enumerate(table):
            if test is not None and not test(key, row[b]):
                continue
            ways = multiplier
            if w is not None:
                if not w[j]:
                    continue
                ways *= w[j]
            if depth == last:
                n = 1
                mass.append(ways)
            else:
                chosen[i] = row
                n = recurse(recurse, depth + 1, ways)
            if target is not None:
                if n == 1:
                    target.append(row)
                elif n:
                    target.extend(repeat(row, n))
            count += n
        return count

    count = walk(walk, 0, 1)
    return _total(expr, rows, count, mass) if count else 0


def solve(tables, edges, expr):
    """Return the sum over all valid selections in the tiny input domain."""
    if not all(tables) or expr == 0:
        return 0
    if not edges:
        if type(expr) is int:
            return len(tables[0]) * expr
        if expr[0] == "col":
            return sum(map(itemgetter(expr[2]), tables[0]))
        return _total(expr, tables, len(tables[0]), None)
    if max(map(len, tables)) == 1:
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not _test(op)(tables[p][0][a], tables[i][0][b]):
                return 0
        return _column(expr, tables)

    if type(expr) is tuple and expr[0] != "col":
        left = _reads(expr[1], tables)
        right = _reads(expr[2], tables)
        keep = reads = left | right
    else:
        keep = reads = _reads(expr, tables)
        left = right = 0
    if len(tables) == 2 and reads == 3 and edges[0][2] != "*":
        return _pair(tables, edges[0], expr)
    scale = 1
    weights = [None] * len(tables)
    filtered = False
    for i in range(len(tables) - 1, -1, -1):
        p, a, op, b = edges[i - 1] if i else (0, 0, "*", 0)
        if keep & (1 << i):
            if op != "*":
                keep |= 1 << p
                filtered = True
            continue
        w = weights[i]
        if op == "*":
            scale *= len(tables[i]) if w is None else sum(w)
            if not scale:
                return 0
            continue

        counts = _counts(tables[p], a, op, tables[i], b, w)
        if weights[p] is not None:
            counts = list(map(mul, weights[p], counts))
        if counts.count(counts[0]) == len(counts):
            if not counts[0]:
                return 0
            scale *= counts[0]
            weights[p] = None
        else:
            weights[p] = counts

    if not reads:
        return scale * _column(expr, tables)
    if filtered:
        if reads & (reads - 1) == 0:
            return scale * _one_source(tables, edges, keep, weights, expr)
        return scale * _filtered(tables, edges, expr, reads, keep, weights)
    if reads & (reads - 1) and left and right:
        # With independent live rows, sum separate factors once. Additive
        # terms also need the multiplicities of variables they omit.
        op, x, y = expr
        if op == "*" and not (left & right):
            return scale * _cross(tables, left, weights, x) * _cross(tables, right, weights, y)
        if op != "*" and left != right:
            first = _cross(tables, left, weights, x) * _multiplicity(right & ~left, tables, weights)
            second = _cross(tables, right, weights, y) * _multiplicity(left & ~right, tables, weights)
            return scale * (first + second if op == "+" else first - second)
    return scale * _cross(tables, keep, weights, expr)
