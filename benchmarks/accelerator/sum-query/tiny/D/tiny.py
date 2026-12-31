"""Scalar sums for small trees with at most 4,096 unfiltered choices."""


def _predicate(op):
    if op == "==":
        return int.__eq__
    if op == "<":
        return int.__lt__
    if op == "<=":
        return int.__le__
    if op == ">":
        return int.__gt__
    if op == ">=":
        return int.__ge__
    return int.__ne__


def _one(node, tables):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return tables[a][0][b]
    x, y = _one(a, tables), _one(b, tables)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def _schedule(node, slots, steps, needed):
    # Return the slot and the last table needed to determine its value.
    if type(node) is int:
        slots.append(node)
        return len(slots) - 1, -1
    op, a, b = node
    if op == "col":
        if steps[a] is None:
            return 4 * a + b, -1
        needed[a] = True
        return 4 * a + b, a

    left, i = _schedule(a, slots, steps, needed)
    right, j = _schedule(b, slots, steps, needed)
    fn = int.__add__ if op == "+" else int.__sub__ if op == "-" else int.__mul__
    level = max(i, j)
    target = len(slots)
    if level == -1:
        slots.append(fn(slots[left], slots[right]))
    else:
        slots.append(0)
        steps[level].append((target, fn, left, right))
    return target, level


def _walk(loops, i, slots, output):
    rows, test, parent, field, base, steps = loops[i]
    key = slots[parent]
    i += 1
    last = i == len(loops)
    if base is None:
        # A filtered leaf with no arithmetic use affects multiplicity alone.
        count = 0
        for row in rows:
            if test(key, row[field]):
                count += 1
        if not count:
            return 0
        return count * (slots[output] if last else _walk(loops, i, slots, output))

    if last and base <= output < base + 4:
        # The output is a direct field reference into this last table.
        column = output - base
        if test is None:
            return sum(row[column] for row in rows)
        return sum(row[column] for row in rows if test(key, row[field]))

    total = 0
    stop = base + 4
    for row in rows:
        if test is not None and not test(key, row[field]):
            continue
        slots[base:stop] = row
        for target, fn, left, right in steps:
            slots[target] = fn(slots[left], slots[right])
        total += slots[output] if last else _walk(loops, i, slots, output)
    return total


def solve(tables, edges, expr):
    if not all(tables) or expr == 0:
        return 0
    if type(expr) is int or expr[0] == "col":
        for edge in edges:
            if edge[2] != "*":
                break
        else:
            multiplicity = 1
            for rows in tables:
                multiplicity *= len(rows)
            if type(expr) is int:
                return expr * multiplicity
            _, source, field = expr
            rows = tables[source]
            return sum(row[field] for row in rows) * (multiplicity // len(rows))

    size = len(tables)
    if sum(map(len, tables)) == size:
        for c, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not _predicate(op)(tables[p][0][a], tables[c][0][b]):
                return 0
        return _one(expr, tables)

    slots = [0] * (4 * size)
    needed = [False] * size
    steps = []
    for i, rows in enumerate(tables):
        if len(rows) == 1:
            slots[4 * i:4 * i + 4] = rows[0]
            steps.append(None)
        else:
            steps.append([])
    output, _ = _schedule(expr, slots, steps, needed)

    checks = [(None, 0, 0)] * size
    for c, (p, a, op, b) in enumerate(edges, 1):
        if op != "*":
            # Fixed rows are already in their slots and need no assignment.
            test = _predicate(op)
            if steps[p] is None and steps[c] is None:
                if not test(slots[4 * p + a], slots[4 * c + b]):
                    return 0
                continue
            if steps[p] is not None:
                needed[p] = True
            checks[c] = test, 4 * p + a, b

    multiplier = 1
    loops = []
    for i, rows in enumerate(tables):
        test, parent, field = checks[i]
        if not needed[i] and test is None:
            multiplier *= len(rows)
        else:
            base = 4 * i if needed[i] else None
            loops.append((rows, test, parent, field, base, steps[i]))
    if not loops:
        return multiplier * slots[output]
    return multiplier * _walk(loops, 0, slots, output)
