"""Scalar polynomial joins adapted from the BT grouped expression engine."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from math import gcd, prod
from operator import add, itemgetter, mul, neg, sub


_MASK = (1 << 24) - 1


def _expand(expr, aliases):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        field = 4 * a + b
        return {1 << (6 * aliases.get(field, field)): 1}
    left = _expand(a, aliases)
    if op == "*" and not left:
        return {}
    right = _expand(b, aliases)
    if op == "*":
        # No carry between six-bit exponents since there are at most 48 leaves.
        result = {}
        for i, x in left.items():
            for j, y in right.items():
                k = i + j
                result[k] = result.get(k, 0) + x * y
    else:
        result = left
        sign = 1 if op == "+" else -1
        for k, v in right.items():
            result[k] = result.get(k, 0) + sign * v
    return {k: v for k, v in result.items() if v}


def _split(poly, mask, shift):
    """Plan only the sums actually used. Even slot zero can be weighted."""
    if len(poly) == 1:
        key, scale = next(iter(poly.items()))
        local = key & mask
        return {key ^ local: scale}, (((local, 1),),)

    groups = {}
    for key, coeff in poly.items():
        local = key & mask
        groups.setdefault(key ^ local, []).append((local, coeff))
    if len(groups) == 1:
        rest, form = next(iter(groups.items()))
        return {rest: 1}, (form,)

    # Factor out the exterior monomial and share proportional local sums.
    reduced, channels = {}, {}
    for rest, parts in groups.items():
        if len(parts) == 1:
            k, scale = parts[0]
            form = ((k, 1),)
        else:
            parts.sort()
            scale = gcd(*(v for _, v in parts))
            if parts[0][1] < 0:
                scale = -scale
            form = tuple((k, v // scale) for k, v in parts)
        slot = channels.setdefault(form, len(channels))
        reduced[rest | (slot << shift)] = scale

    # Fewer independent products can beat sending many different mixtures.
    if len(channels) > 1 and any(len(form) > 1 for form in channels):
        basis = {}
        for form in channels:
            for k, _ in form:
                basis.setdefault(k, len(basis))
        if len(basis) < len(channels):
            reduced = {}
            for rest, parts in groups.items():
                for k, v in parts:
                    reduced[rest | (basis[k] << shift)] = v
            return reduced, tuple(((k, 1),) for k in basis)
    return reduced, tuple(channels)


def _scale(values, factor):
    if factor == 1:
        return values
    if factor == -1:
        return map(neg, values)
    return map(mul, values, repeat(factor))


def _product(key, coeff, rows, shift, children):
    """Stream one term, selecting a child sum even when its slot is zero."""
    values = None
    bits = (key >> shift) & _MASK
    while bits:
        k = ((bits & -bits).bit_length() - 1) // 6
        power = (bits >> (6 * k)) & 63
        bits ^= power << (6 * k)
        column = map(itemgetter(k), rows)
        if power > 1:
            column = map(pow, column, repeat(power))
        values = column if values is None else map(mul, values, column)
    for offset, lanes in children:
        factor = lanes[(key >> offset) & _MASK]
        if type(factor) is int:
            coeff *= factor
        else:
            values = factor if values is None else map(mul, values, factor)
    if values is None:
        return repeat(coeff, len(rows))
    return _scale(values, coeff)


def _values(form, rows, shift, children):
    """Multiply each shared child sum only after adding its local terms."""
    if len(form) == 1:
        k, v = next(iter(form))
        return _product(k, v, rows, shift, children)
    total = None
    if children:
        offset, lanes = children[-1]
        chunks = {}
        for k, v in form:
            slot = (k >> offset) & _MASK
            chunks.setdefault(slot, []).append((k, v))
        for slot, terms in chunks.items():
            if len(terms) == 1:
                k, v = terms[0]
                stream = _product(k, v, rows, shift, children)
            else:
                stream = _values(terms, rows, shift, children[:-1])
                factor = lanes[slot]
                if type(factor) is int:
                    stream = _scale(stream, factor)
                else:
                    stream = map(mul, stream, factor)
            total = stream if total is None else map(add, total, stream)
    else:
        for k, v in form:
            stream = _product(k, v, rows, shift, children)
            total = stream if total is None else map(add, total, stream)
    return total


def _moment(key, rows, shift, children):
    if not key and not children:
        return len(rows)
    return sum(_product(key, 1, rows, shift, children))


def _independent(poly, mask, rows, shift, children):
    """Absorb a disconnected component, counting it only if requested."""
    moments, reduced = {}, {}
    for key, coeff in poly.items():
        local = key & mask
        if local not in moments:
            moments[local] = _moment(local, rows, shift, children)
        rest = key ^ local
        reduced[rest] = reduced.get(rest, 0) + moments[local] * coeff
    return {k: v for k, v in reduced.items() if v}


def _compact(lane):
    first = lane[0]
    if first == lane[-1] == lane[len(lane) // 2] and lane.count(first) == len(lane):
        return first
    return lane


def _align(rows, field, op, parents, parent_field, forms, shift, children):
    """Return requested channels as scalars or columns in parent row order."""
    probes = map(itemgetter(parent_field), parents)
    aligned = []
    if op in ("==", "!="):
        keys = map(itemgetter(field), rows)
        if len(forms) == 1:
            # A single aggregate needs neither a rank table nor a slot array.
            if not children and forms[0] == ((0, 1),):
                sums = Counter(keys)
            else:
                sums = {}
                get = sums.get
                for k, v in zip(keys, _values(forms[0], rows, shift, children)):
                    sums[k] = get(k, 0) + v
            matches = map(sums.get, probes, repeat(0))
            if op == "!=":
                matches = map(sub, repeat(sum(sums.values())), matches)
            return (_compact(tuple(matches)),)

        rank = {}
        slots = [rank.setdefault(k, len(rank)) for k in keys]
        size = len(rank)
        picks = tuple(map(rank.get, probes, repeat(size)))
        for form in forms:
            values = _values(form, rows, shift, children)
            if size == len(rows):
                sums = list(values)
                sums.append(0)
            else:
                sums = [0] * (size + 1)
                for j, v in zip(slots, values):
                    sums[j] += v
            if op == "!=":
                sums = list(map(sub, repeat(sum(sums)), sums))
            aligned.append(_compact(tuple(map(sums.__getitem__, picks))))
        return aligned

    # Children were ordered before any of their descendants were aligned.
    descending = op in ("<", "<=")
    keys = list(map(itemgetter(field), reversed(rows) if descending else rows))
    search = bisect_left if op in ("<=", ">") else bisect_right
    limits = tuple(map(search, repeat(keys), probes))
    if descending:
        limits = tuple(map(sub, repeat(len(keys)), limits))
    for form in forms:
        if not children and form == ((0, 1),):
            lane = limits
        else:
            prefix = list(accumulate(_values(form, rows, shift, children), initial=0))
            lane = tuple(map(prefix.__getitem__, limits))
        aligned.append(_compact(lane))
    return aligned


def _attach(poly, shift, lanes, pending):
    """Remove zero channels and substitute constant messages where possible."""
    if len(lanes) == 1:
        value = lanes[0]
        if type(value) is int:
            if not value:
                return {}
            if value == 1:
                return poly
            return {k: v * value for k, v in poly.items()}
        pending.append((shift, lanes))
        return poly
    if all(type(lane) is int for lane in lanes):
        reduced = {}
        mask = _MASK << shift
        for k, v in poly.items():
            rest = k & ~mask
            reduced[rest] = reduced.get(rest, 0) + v * lanes[(k >> shift) & _MASK]
        return {k: v for k, v in reduced.items() if v}
    if 0 in lanes:
        poly = {k: v for k, v in poly.items() if lanes[(k >> shift) & _MASK] != 0}
    pending.append((shift, lanes))
    return poly


def _single(expr, tables):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return tables[a][0][b]
    x, y = _single(a, tables), _single(b, tables)
    if op == "+":
        return x + y
    return x - y if op == "-" else x * y


def solve(tables, edges, expr):
    if not expr or not all(tables):
        return 0
    if type(expr) is int or expr[0] == "col":
        if all(op == "*" for _, _, op, _ in edges):
            choices = prod(map(len, tables))
            if type(expr) is int:
                return choices * expr
            _, i, k = expr
            return (choices // len(tables[i])) * sum(map(itemgetter(k), tables[i]))
    if all(len(t) == 1 for t in tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            x, y = tables[p][0][a], tables[i][0][b]
            if ((op == "==" and x != y) or (op == "!=" and x == y)
                    or (op == "<" and x >= y) or (op == ">" and x <= y)
                    or (op == "<=" and x > y) or (op == ">=" and x < y)):
                return 0
        return _single(expr, tables)

    aliases, sorts = {}, {}
    masks = [_MASK << (24 * i) for i in range(len(tables))]
    for i, (p, a, op, b) in enumerate(edges, 1):
        if op == "==":
            field = p * 4 + a
            aliases[i * 4 + b] = aliases.get(field, field)
        elif op in ("<", "<=", ">", ">="):
            sorts[i] = b, op in ("<", "<=")
        if op != "*":
            masks[p] |= _MASK << (24 * i)
    poly = _expand(expr, aliases)
    if not poly:
        return 0

    ordered = list(tables)
    pending = [[] for _ in tables]
    for i in range(len(tables) - 1, 0, -1):
        p, a, op, b = edges[i - 1]
        # Order a table just before its first alignment on either side.
        # An earlier cancellation may make later sorts unnecessary.
        if sorts and op != "*":
            for j in (i, p):
                if j in sorts:
                    field, descending = sorts.pop(j)
                    ordered[j] = sorted(ordered[j], key=itemgetter(field), reverse=descending)
        rows, shift, children = ordered.pop(), 24 * i, pending.pop()
        if op == "*":
            poly = _independent(poly, masks[i], rows, shift, children)
        else:
            poly, forms = _split(poly, masks[i], shift)
            lanes = _align(rows, b, op, ordered[p], a, forms, shift, children)
            poly = _attach(poly, shift, lanes, pending[p])
        if not poly:
            return 0

    # The last reduction has no parent, no label buckets and no count output.
    root, children = ordered[0], pending[0]
    if not children or len(poly) == 1:
        return sum(v * _moment(k, root, 0, children) for k, v in poly.items())
    return sum(_values(poly.items(), root, 0, children))
