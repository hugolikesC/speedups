"""Exact scalar sums over small, ordered trees of row choices."""

from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


def _test(op):
    if op == "==":
        return eq
    if op == "*":
        return None
    if op == "<":
        return lt
    if op == "<=":
        return le
    if op == ">":
        return gt
    if op == ">=":
        return ge
    return ne


def _only(expr, tables):
    """Read a single surviving assignment without preparing a program."""
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return tables[x][0][y]
    a = _only(x, tables)
    b = _only(y, tables)
    if op == "*":
        return a * b
    return a + b if op == "+" else a - b


def _schedule(expr, tables, steps, values):
    """Return the row, field and last changing table for this value."""
    if type(expr) is int:
        values.append(expr)
        return -1, len(values) - 1, -1
    op, x, y = expr
    if op == "col":
        if len(tables[x]) == 1:
            values.append(tables[x][0][y])
            return -1, len(values) - 1, -1
        return x, y, x
    a, j, first = _schedule(x, tables, steps, values)
    b, k, second = _schedule(y, tables, steps, values)
    when = max(first, second)
    fn = mul if op == "*" else add if op == "+" else sub
    dest = len(values)
    if when < 0:
        values.append(fn(values[j], values[k]))
    else:
        values.append(0)
        steps[when].append((fn, a, j, b, k, dest))
    return -1, dest, when


def _pair(tables, edge, expr):
    """Handle a constant, a field, or one operation across two rows."""
    outer, inner = tables
    _, a, relation, b = edge
    total = 0
    if type(expr) is int or expr[0] == "col":
        if type(expr) is int:
            if relation == "*":
                return expr * len(outer) * len(inner)
            side, field, scale = -1, 0, expr
        else:
            _, side, field = expr
            if relation == "*":
                return sum(map(itemgetter(field), tables[side])) * len(tables[1 - side])
            scale = 1
        test = _test(relation)
        for row in outer:
            key = row[a]
            value = row[field] if side == 0 else 1
            for other in inner:
                if test(key, other[b]):
                    total += other[field] if side == 1 else value
        return total * scale

    op, x, y = expr
    if (type(x) is int or type(y) is int or x[0] != "col"
            or y[0] != "col" or x[1] == y[1]):
        return None
    # Read the outer operand once. A reversed subtraction changes the sign.
    if x[1] == 0:
        u, v = x[2], y[2]
    else:
        u, v = y[2], x[2]
    fn = mul if op == "*" else add if op == "+" else sub
    if relation == "*":
        left = sum(map(itemgetter(u), outer))
        right = sum(map(itemgetter(v), inner))
        if fn is mul:
            return left * right
        total = fn(left * len(inner), right * len(outer))
    else:
        test = _test(relation)
        for row in outer:
            key, value = row[a], row[u]
            for other in inner:
                if test(key, other[b]):
                    total += fn(value, other[v])
    return -total if op == "-" and x[1] == 1 else total


def solve(tables, edges, expr):
    """Sum matching selections for up to 4096 choices before filtering."""
    if type(expr) is int and expr == 0:
        return 0
    single = True
    for table in tables:
        if not table:
            return 0
        if len(table) > 1:
            single = False
    if single:
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not _test(op)(tables[p][0][a], tables[i][0][b]):
                return 0
        return _only(expr, tables)

    if not edges:
        table = tables[0]
        if type(expr) is int:
            return len(table) * expr
        op, x, y = expr
        if op == "col":
            return sum(map(itemgetter(y), table))
        if (type(x) is int or x[0] == "col") and (type(y) is int or y[0] == "col"):
            fn = mul if op == "*" else add if op == "+" else sub
            if type(x) is int:
                if type(y) is int:
                    return len(table) * fn(x, y)
                total = sum(map(itemgetter(y[2]), table))
                return x * total if fn is mul else fn(x * len(table), total)
            if type(y) is int:
                total = sum(map(itemgetter(x[2]), table))
                return total * y if fn is mul else fn(total, y * len(table))
            return sum(map(fn, map(itemgetter(x[2]), table), map(itemgetter(y[2]), table)))
    elif len(edges) == 1:
        result = _pair(tables, edges[0], expr)
        if result is not None:
            return result
    elif type(expr) is int or expr[0] == "col":
        # Unfiltered, unused tables contribute just their multiplicities.
        choices = len(tables[0])
        for i, edge in enumerate(edges, 1):
            if edge[2] != "*":
                break
            choices *= len(tables[i])
        else:
            if type(expr) is int:
                return choices * expr
            source = tables[expr[1]]
            return (choices // len(source)) * sum(map(itemgetter(expr[2]), source))
    return _search(tables, edges, expr)


def _search(tables, edges, expr):
    last = len(tables) - 1
    tests = [None]
    for i, (p, a, relation, b) in enumerate(edges, 1):
        test = _test(relation)
        if test is not None and len(tables[p]) == len(tables[i]) == 1:
            if not test(tables[p][0][a], tables[i][0][b]):
                return 0
            test = None
        tests.append(test)
    values = []
    # Row -1 holds constants and scalar results of arithmetic operations.
    rows = [None] * len(tables)
    rows.append(values)
    steps = [[] for _ in tables]
    result, field, _ = _schedule(expr, tables, steps, values)
    tail = tables[last]
    final = steps[last]

    # If only one operation becomes ready at the last table, its result
    # either combines two fields of one row or is affine in a single field.
    if len(final) == 1:
        combine, left, u, right, v, _ = final[0]
        if left == last:
            column, prior, index = u, right, v
        else:
            column, prior, index = v, left, u
    elif not final:
        column = field if result == last else None

    # A final-table reduction only depends on its parent's comparison key.
    # Keep one such reduction per call, never a prefix-dependent operand.
    remembered = None
    count = -1
    subtotal = 0

    def visit(level, descend):
        nonlocal remembered, count, subtotal
        test = tests[level]
        key = None
        if test is not None:
            parent, a, _, b = edges[level - 1]
            key = rows[parent][a]
        if level == last and len(final) <= 1:
            if count < 0 or key != remembered:
                remembered = key
                count = subtotal = 0
                if column is None:
                    if test is None:
                        count = len(tail)
                    else:
                        for row in tail:
                            if test(key, row[b]):
                                count += 1
                elif final and prior == last:
                    for row in tail:
                        if test is None or test(key, row[b]):
                            subtotal += combine(row[u], row[v])
                elif test is None:
                    count = len(tail)
                    subtotal = sum(map(itemgetter(column), tail))
                else:
                    for row in tail:
                        if test(key, row[b]):
                            subtotal += row[column]
                            count += 1
            if column is None:
                return count * rows[result][field]
            if not final or prior == last:
                return subtotal
            value = rows[prior][index]
            if combine is mul:
                return subtotal * value
            if left == last:
                return combine(subtotal, count * value)
            return combine(count * value, subtotal)

        total = 0
        actions = steps[level]
        for row in tables[level]:
            if test is not None and not test(key, row[b]):
                continue
            rows[level] = row
            for fn, p, x, q, y, slot in actions:
                values[slot] = fn(rows[p][x], rows[q][y])
            if level == last:
                total += rows[result][field]
            else:
                total += descend(level + 1, descend)
        return total

    return visit(0, visit)
