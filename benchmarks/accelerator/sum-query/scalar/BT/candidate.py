"""Scalar sums of integer formulas over tree joins, adapted from V."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, compress, repeat
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, neg, sub


# At most 48 field occurrences fit in one term. Six bits per exponent
# suffice, with four fields (24 bits) per table and no carries.
_BLOCK = (1 << 24) - 1
_TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}


def _add(poly, key, value):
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
        # Equality permits substituting the parent key on every match.
        while a and len(tables[a]) != 1:
            parent, field, test, incoming = edges[a - 1]
            if test != "==" or incoming != b:
                break
            a, b = parent, field
        if len(tables[a]) == 1:
            value = tables[a][0][b]
            return {0: value} if value else {}
        return {1 << (24 * a + 6 * b): 1}
    left = _expand(a, tables, edges)
    if op == "*":
        if not left:
            return left
        right = _expand(b, tables, edges)
        if not right:
            return right
        if len(left) == len(right) == 1:
            x, cx = next(iter(left.items()))
            y, cy = next(iter(right.items()))
            return {x + y: cx * cy}
        out = {}
        for x, cx in left.items():
            for y, cy in right.items():
                _add(out, x + y, cx * cy)
        return out
    right = _expand(b, tables, edges)
    for k, c in right.items():
        _add(left, k, c if op == "+" else -c)
    return left


def _project(polys, mask, shift):
    """Request coefficients of outside monomials, including counts only on demand.

    Replace the child's powers in each parent term with a zero-based slot.
    Every term uses one slot, so slot zero can hold any polynomial.
    """
    if len(polys) == 1:
        p = polys[0]
        if len(p) == 1:
            key, coeff = next(iter(p.items()))
            inner = key & mask
            return [{inner: 1}], ([{key ^ inner: coeff}] if inner else polys)
        if all(k & mask == k for k in p):
            # The child can evaluate the whole polynomial without regrouping.
            return polys, [{0: 1}]
    if not any(k & mask for p in polys for k in p):
        return [{0: 1}], polys

    basis = {}
    slots = {}
    child = []
    parent = []
    for poly in polys:
        groups = {}
        for k, c in poly.items():
            inside = k & mask
            basis.setdefault(inside, len(basis))
            groups.setdefault(k ^ inside, {})[inside] = c
        out = {}
        for outside, part in groups.items():
            if len(part) == 1:
                tag, scale = next(iter(part.items()))
            else:
                tag, scale = tuple(sorted(part.items())), 1
            slot = slots.get(tag)
            if slot is None:
                slot = slots[tag] = len(child)
                child.append({tag: 1} if type(tag) is int else part)
            out[outside | (slot << shift)] = scale
        parent.append(out)

    # Use a smaller monomial basis when several different combinations
    # would otherwise need more slots than their constituent monomials.
    if len(child) > len(basis):
        child = [{k: 1} for k in basis]
        parent = [
            {(k ^ (k & mask)) | (basis[k & mask] << shift): c for k, c in p.items()}
            for p in polys
        ]
    return child, parent


def _substitute(polys, shift, totals):
    result = []
    for p in polys:
        out = {}
        for k, c in p.items():
            slot = (k >> shift) & _BLOCK
            value = totals[slot]
            if value:
                _add(out, k ^ (slot << shift), c * value)
        result.append(out)
    return result


def _values(poly, rows, shift, bindings, weight):
    """Align factors by physical row before multiplying correlated fields."""
    if not poly:
        return repeat(0, len(rows))
    if not bindings and len(poly) == 1 and 0 in poly:
        c = poly[0]
        if weight is None:
            return repeat(c, len(rows))
        return weight if c == 1 else map(mul, weight, repeat(c))

    terms = []
    for k, c in poly.items():
        local = (k >> shift) & _BLOCK
        values = None
        while local:
            field = ((local & -local).bit_length() - 1) // 6
            power = (local >> (6 * field)) & 63
            column = map(itemgetter(field), rows)
            if power > 1:
                column = map(pow, column, repeat(power))
            values = column if values is None else map(mul, values, column)
            local ^= power << (6 * field)
        for child_shift, aligned in bindings:
            slot = (k >> child_shift) & _BLOCK
            column = map(itemgetter(slot), aligned)
            values = column if values is None else map(mul, values, column)
        if values is None:
            values = repeat(c, len(rows))
        elif c == -1:
            values = map(neg, values)
        elif c != 1:
            values = map(mul, values, repeat(c))
        terms.append(values)
    if len(terms) == 1:
        values = terms[0]
    elif len(terms) == 2:
        values = map(add, *terms)
    else:
        values = map(sum, zip(*terms))
    return values if weight is None else map(mul, values, weight)


def _plus(left, right):
    return tuple(map(add, left, right))


def _aggregate(rows, key, polys, shift, bindings, weight):
    # Independent subtrees and the root have no grouping key.
    if key is None:
        return tuple(
            len(rows) * p[0] if weight is None and not bindings and len(p) == 1 and 0 in p
            else sum(_values(p, rows, shift, bindings, weight))
            for p in polys
        )

    groups = {}
    get = groups.get
    if len(polys) == 1:
        p = polys[0]
        if weight is None and not bindings and len(p) == 1 and p.get(0) == 1:
            return Counter(map(itemgetter(key), rows))
        values = _values(p, rows, shift, bindings, weight)
        for row, value in zip(rows, values):
            if value:
                k = row[key]
                groups[k] = get(k, 0) + value
        return groups if any(groups.values()) else None

    streams = [_values(p, rows, shift, bindings, weight) for p in polys]
    if len(streams) == 2:
        for row, x, y in zip(rows, *streams):
            if x or y:
                k = row[key]
                prev = get(k)
                if prev is not None:
                    x += prev[0]
                    y += prev[1]
                groups[k] = x, y
    else:
        for row, vector in zip(rows, zip(*streams)):
            k = row[key]
            prev = get(k)
            groups[k] = vector if prev is None else _plus(prev, vector)
    return groups if any(map(any, groups.values())) else None


def _align(groups, width, op, rows, field):
    """Stream the matching child sum at every parent row, zero on a miss."""
    parent = map(itemgetter(field), rows)
    zero = 0 if width == 1 else (0,) * width
    if op == "==":
        return map(groups.get, parent, repeat(zero))
    if op == "!=":
        if width == 1:
            return map(sub, repeat(sum(groups.values())), map(groups.get, parent, repeat(0)))
        total = tuple(map(sum, zip(*groups.values())))
        for key, vector in groups.items():
            groups[key] = tuple(map(sub, total, vector))
        return map(groups.get, parent, repeat(total))

    keys = sorted(groups)
    suffix = op in ("<", "<=")
    values = map(groups.__getitem__, reversed(keys) if suffix else keys)
    totals = list(accumulate(values, None if width == 1 else _plus, initial=zero))
    if suffix:
        totals.reverse()
    search = bisect_right if op in ("<", ">=") else bisect_left
    return map(totals.__getitem__, map(search, repeat(keys), parent))


def _run(node, rows, key, polys, tables, branches, masks, factors):
    weight = None
    bindings = []
    for child, a, op, b in branches[node]:
        shift = 24 * child
        need, polys = _project(polys, masks[child], shift)
        incoming = None if op == "*" else b
        child_rows = tables[child]
        width = len(need)
        count_only = (width == 1 and not branches[child]
                      and len(need[0]) == 1 and need[0].get(0) == 1)
        if incoming is None and count_only:
            factors.append(len(child_rows))
            continue
        if incoming is not None and (
            len(rows) == 1 or
            (rows[0][a] == rows[-1][a] and
             all(map(eq, repeat(rows[0][a]), map(itemgetter(a), rows))))
        ):
            # All parent rows use one threshold. Filter once without an index.
            kept = map(_TEST[op], repeat(rows[0][a]), map(itemgetter(b), child_rows))
            if count_only:
                matches = sum(kept)
                if not matches:
                    return None
                factors.append(matches)
                continue
            child_rows = tuple(compress(child_rows, kept))
            if not child_rows:
                return None
            incoming = None
        message = _run(child, child_rows, incoming, need, tables, branches, masks, factors)
        if message is None:
            return None
        if incoming is not None and len(message) == 1 and weight is None and not bindings:
            # One contributing key gives every surviving row the same vector.
            # Filter before building any aligned columns at this node.
            child_key, value = next(iter(message.items()))
            kept = map(_TEST[op], map(itemgetter(a), rows), repeat(child_key))
            rows = tuple(compress(rows, kept))
            if not rows:
                return None
            message = (value,) if width == 1 else value
            incoming = None
        if incoming is None:
            if width == 1:
                # Every term uses the same scalar exactly once. Move it
                # outside all remaining linear sums and multiply it once.
                if not message[0]:
                    return None
                factors.append(message[0])
            else:
                polys = _substitute(polys, shift, message)
                if not any(polys):
                    return None
        else:
            column = _align(message, width, op, rows, a)
            if width == 1:
                weight = column if weight is None else map(mul, weight, column)
            else:
                bindings.append((shift, list(column)))
        del message
    if weight is not None and len(polys) > 1:
        weight = list(weight)
    return _aggregate(rows, key, polys, 24 * node, bindings, weight)


def solve(tables, edges, expr):
    if not all(tables):
        return 0
    if len(tables) == 1:
        if type(expr) is int:
            return len(tables[0]) * expr
        if expr[0] == "col":
            return sum(map(itemgetter(expr[2]), tables[0]))
    poly = _expand(expr, tables, edges)
    if not poly:
        return 0
    if len(tables) == 1:
        if len(poly) == 1 and 0 in poly:
            return len(tables[0]) * poly[0]
        return sum(_values(poly, tables[0], 0, (), None))
    if len(tables[0]) == 1 and all(len(rows) == 1 for rows in tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not _TEST[op](tables[p][0][a], tables[i][0][b]):
                return 0
        return poly[0]
    if len(poly) == 1 and 0 in poly and all(e[2] == "*" for e in edges):
        total = poly[0]
        for rows in tables:
            total *= len(rows)
        return total
    branches = [[] for _ in tables]
    masks = [_BLOCK << (24 * i) for i in range(len(tables))]
    for i in range(len(edges), 0, -1):
        parent, a, op, b = edges[i - 1]
        if op == "*":
            parent = 0
        branches[parent].append((i, a, op, b))
        masks[parent] |= masks[i]
    for branch in branches:
        if len(branch) > 1:
            branch.sort(key=lambda e: (e[2] != "*", e[2] != "==", len(tables[e[0]])))
    factors = []
    result = _run(0, tables[0], None, [poly], tables, branches, masks, factors)
    if result is None:
        return 0
    total = result[0]
    for factor in factors:
        total *= factor
    return total
