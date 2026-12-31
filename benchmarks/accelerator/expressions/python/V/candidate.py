"""Grouped sums of integer polynomials over a tree of comparisons."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import repeat
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, neg, sub


# At most 48 leaves contribute to a monomial. Six bits per exponent
# make a table's four fields occupy a 24-bit block without carries.
_BLOCK = 0xFFFFFF


def _accumulate(poly, key, value):
    value += poly.get(key, 0)
    if value:
        poly[key] = value
    else:
        poly.pop(key, None)


def _expand(expr, tables, edges):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        # On a matching path an equality key can be read at its parent.
        # The join itself is still required for existence and multiplicity.
        while a and len(tables[a]) != 1:
            parent, field, test, incoming = edges[a - 1]
            if test != "==" or incoming != b:
                break
            a, b = parent, field
        if len(tables[a]) == 1:
            x = tables[a][0][b]
            return {0: x} if x else {}
        return {1 << (24 * a + 6 * b): 1}
    left = _expand(a, tables, edges)
    right = _expand(b, tables, edges)
    if op == "*":
        out = {}
        for x, cx in left.items():
            for y, cy in right.items():
                _accumulate(out, x + y, cx * cy)
        return out
    sign = 1 if op == "+" else -1
    for key, value in right.items():
        _accumulate(left, key, sign * value)
    return left


def _project(polys, mask, shift):
    """Collect child coefficients of each distinct outside monomial.

    A consumed child block now holds a vector index instead of powers.
    Slot zero always counts choices, including for an unreferenced branch.
    """
    if not any(key & mask for poly in polys for key in poly):
        return [{0: 1}], polys
    basis = {0: 0}
    slots = {0: 0}
    child = [{0: 1}]
    parent = []
    for poly in polys:
        groups = {}
        for key, coeff in poly.items():
            inside = key & mask
            if inside not in basis:
                basis[inside] = len(basis)
            groups.setdefault(key ^ inside, {})[inside] = coeff
        rewritten = {}
        for outside, part in groups.items():
            if len(part) == 1:
                tag, scale = next(iter(part.items()))
            else:
                tag, scale = tuple(sorted(part.items())), 1
            slot = slots.get(tag)
            if slot is None:
                slot = slots[tag] = len(child)
                child.append({tag: 1} if type(tag) is int else part)
            rewritten[outside | (slot << shift)] = scale
        parent.append(rewritten)

    # Several different linear combinations of the same small set of
    # monomials can take more slots than the monomials themselves.
    if len(child) > len(basis):
        child = [{key: 1} for key in basis]
        parent = [
            {(key ^ (key & mask)) | (basis[key & mask] << shift): coeff
             for key, coeff in poly.items()}
            for poly in polys
        ]
    return child, parent


def _substitute(polys, shift, vector):
    """An unrestricted child has the same vector for every parent row."""
    if vector == (1,):
        return polys
    result = []
    for poly in polys:
        out = {}
        for key, coeff in poly.items():
            slot = (key >> shift) & _BLOCK
            _accumulate(out, key ^ (slot << shift), coeff * vector[slot])
        result.append(out)
    return result


def _values(poly, rows, shift, bindings):
    """Stream one requested polynomial across aligned rows and child slots."""
    terms = []
    for key, coefficient in poly.items():
        local = (key >> shift) & _BLOCK
        field = 0
        values = None
        while local:
            power = local & 63
            if power:
                column = map(itemgetter(field), rows)
                if power > 1:
                    column = map(pow, column, repeat(power))
                values = column if values is None else map(mul, values, column)
            local >>= 6
            field += 1
        for child_shift, offset in bindings:
            slot = (key >> child_shift) & _BLOCK
            column = map(itemgetter(offset + slot), rows)
            values = column if values is None else map(mul, values, column)
        if values is None:
            values = repeat(coefficient, len(rows))
        elif coefficient == -1:
            values = map(neg, values)
        elif coefficient != 1:
            values = map(mul, values, repeat(coefficient))
        terms.append(values)
    if not terms:
        return repeat(0, len(rows))
    if len(terms) == 1:
        return terms[0]
    if len(terms) == 2:
        return map(add, *terms)
    return map(sum, zip(*terms))


def _aggregate(rows, key, polys, shift, bindings):
    if key is None:
        return tuple(
            len(rows) * p[0] if not bindings and len(p) == 1 and 0 in p
            else sum(_values(p, rows, shift, bindings))
            for p in polys
        )
    if len(polys) == 1 and not bindings:
        scale = polys[0][0]
        counts = Counter(map(itemgetter(key), rows))
        return {k: (n * scale,) for k, n in counts.items()}

    streams = [_values(p, rows, shift, bindings) for p in polys]
    grouped = {}
    get = grouped.get
    if len(streams) == 2:
        for row, count, total in zip(rows, *streams):
            k = row[key]
            prev = get(k)
            if prev is not None:
                count += prev[0]
                total += prev[1]
            grouped[k] = count, total
    else:
        for row, vector in zip(rows, zip(*streams)):
            k = row[key]
            prev = get(k)
            grouped[k] = vector if prev is None else tuple(map(add, prev, vector))
    return grouped


def _lookup(groups, op):
    """Return a lookup for the parent operand in parent op child."""
    if op == "==":
        return groups.get
    if op == "!=":
        total = tuple(map(sum, zip(*groups.values())))
        for k, value in groups.items():
            groups[k] = None if value[0] == total[0] else tuple(map(sub, total, value))
        return lambda x: groups.get(x, total)

    keys = sorted(groups)
    values = [None] * (len(keys) + 1)
    # Parents smaller than their children need suffixes. Larger parents
    # need prefixes. The empty end of each lookup array stays None.
    suffix = op in ("<", "<=")
    order = range(len(keys) - 1, -1, -1) if suffix else range(len(keys))
    cumulative = None
    for i in order:
        value = groups[keys[i]]
        cumulative = value if cumulative is None else tuple(map(add, cumulative, value))
        values[i if suffix else i + 1] = cumulative
    search = bisect_right if op in ("<", ">=") else bisect_left
    return lambda x: values[search(keys, x)]


def _run(node, rows, key, polys, tables, children, masks):
    bindings = []
    for child, a, op, b in children[node]:
        shift = 24 * child
        need, polys = _project(polys, masks[child], shift)
        incoming = None if op == "*" else b
        child_rows = tables[child]
        if incoming is not None and len(rows) == 1:
            # A single threshold needs neither an index nor a sort.
            test = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}[op]
            x = rows[0][a]
            child_rows = tuple(r for r in child_rows if test(x, r[b]))
            if not child_rows:
                return None
            incoming = None
        message = _run(child, child_rows, incoming, need, tables, children, masks)
        del child_rows
        if message is None:
            return None
        if incoming is None:
            polys = _substitute(polys, shift, message)
        else:
            first = next(iter(message.values()))
            uniform = len(message) == 1 or (
                op == "==" and all(v == first for v in message.values())
            )
            lookup = _lookup(message, op)
            if uniform:
                rows = [r for r in rows if lookup(r[a]) is not None]
                polys = _substitute(polys, shift, first)
            else:
                bindings.append((shift, len(rows[0])))
                rows = [r + v for r in rows if (v := lookup(r[a])) is not None]
            if not rows:
                return None
            del lookup
        del message
    return _aggregate(rows, key, polys, 24 * node, bindings)


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    children = [[] for _ in tables]
    masks = [_BLOCK << (24 * i) for i in range(len(tables))]
    for i in range(len(tables) - 1, 0, -1):
        parent, a, op, b = edges[i - 1]
        children[parent].append((i, a, op, b))
        masks[parent] |= masks[i]
    for branch in children:
        if len(branch) > 1:
            branch.sort(key=lambda e: (e[2] != "*", e[2] != "==", len(tables[e[0]])))
    polys = [{0: 1}, _expand(expr, tables, edges)]
    result = _run(0, tables[0], group, polys, tables, children, masks)
    if result is None:
        return ()
    return tuple((label, *result[label]) for label in sorted(result))
