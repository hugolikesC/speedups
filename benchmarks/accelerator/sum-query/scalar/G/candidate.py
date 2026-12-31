"""Exact scalar sums for tree joins, adapted from the BJ grouped solver."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, compress, repeat
from operator import eq, ge, gt, itemgetter, le, lt, mul, ne, sub


# Four six-bit exponents per table. Even an entire product has at most 48 leaves.
_MASK = (1 << 24) - 1
_TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}


def _add(poly, code, weight):
    if weight:
        weight += poly.get(code, 0)
        if weight:
            poly[code] = weight
        else:
            del poly[code]


def _expand(expr, tables):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, left, right = expr
    if op == "col":
        if len(tables[left]) == 1:
            value = tables[left][0][right]
            return {0: value} if value else {}
        return {1 << (24 * left + 6 * right): 1}
    a = _expand(left, tables)
    if op == "*" and not a:
        return {}
    b = _expand(right, tables)
    if op == "*":
        out = {}
        for x, c in a.items():
            for y, d in b.items():
                _add(out, x + y, c * d)
        return out
    for y, d in b.items():
        _add(a, y, d if op == "+" else -d)
    return a


def _values(rows, code):
    # A missing stream stands for one per physical row.
    stream = None
    while code:
        bit = (code & -code).bit_length() - 1
        field = bit // 6
        shift = 6 * field
        power = (code >> shift) & 63
        values = map(itemgetter(field), rows)
        if power > 1:
            values = map(pow, values, repeat(power))
        stream = values if stream is None else map(mul, stream, values)
        code ^= power << shift
    return stream


def _column(columns, tables, i, field):
    key = i, field
    col = columns.get(key)
    if col is None:
        values = tuple(map(itemgetter(field), tables[i]))
        columns[key] = col = values, set(values)
    return col


def _route(parent, child, op):
    """Return False for no pairs, None for all pairs, or a reusable reduction."""
    xs, px = parent
    ys, cy = child
    if len(px) == 1:
        keep = list(map(_TEST[op], repeat(xs[0]), ys))
        count = sum(keep)
        if not count:
            return False
        return None if count == len(ys) else ("filter", count, keep, None)
    if len(cy) == 1:
        keep = list(map(_TEST[op], xs, repeat(ys[0])))
        if not any(keep):
            return False
        return None if all(keep) else ("step", len(ys), None, keep)

    if op in ("==", "!="):
        common = px & cy
        if not common:
            return None if op == "!=" else False
        # Bucket zero holds keys absent on the other side. No two such
        # keys are equal across sides, even though their bucket is shared.
        ids = {key: i for i, key in enumerate(common, 1)}
        bins = list(map(ids.get, ys, repeat(0)))
        probes = list(map(ids.get, xs, repeat(0)))
        return op, len(ids) + 1, bins, probes

    # Sort the shorter distinct domain. Each child contributes from its
    # first qualifying parent onwards, or each parent selects a child prefix.
    descending = op[0] == "<"
    by_parent = len(px) <= len(cy)
    indexed, searched = (px, cy) if by_parent else (cy, px)
    keys = sorted(indexed)
    size = len(keys)
    left = op in (">=", "<")
    cut = bisect_left if left == by_parent else bisect_right
    if descending:
        offsets = {k: size - cut(keys, k) for k in searched}
        keys.reverse()
    else:
        offsets = {k: cut(keys, k) for k in searched}
    lo, hi = min(offsets.values()), max(offsets.values())
    if by_parent:
        if lo == size:
            return False
        if hi == 0:
            return None
    else:
        if hi == 0:
            return False
        if lo == size:
            return None
    ranks = {k: i for i, k in enumerate(keys, 0 if by_parent else 1)}
    bins, probes = (offsets, ranks) if by_parent else (ranks, offsets)
    return ("prefix", size + 1, list(map(bins.__getitem__, ys)),
            list(map(probes.__getitem__, xs)))


def _hash(rows, stream, parent, a, op, b):
    # A single projection needs no separate key sets or numbered buckets.
    keys = map(itemgetter(b), rows)
    if stream is None:
        sums = Counter(keys)
    else:
        sums = {}
        get = sums.get
        for k, v in zip(keys, stream):
            sums[k] = get(k, 0) + v
        if not any(sums.values()):
            return 0
    matches = map(sums.get, map(itemgetter(a), parent), repeat(0))
    if op == "!=":
        return map(sub, repeat(sum(sums.values())), matches)
    return matches


def _bucket(route, stream, scale):
    kind, width, bins, _ = route
    if kind == "filter":
        return scale * (width if stream is None else sum(compress(stream, bins)))
    if kind == "step":
        total = scale * (width if stream is None else sum(stream))
        return [0, total] if total else 0
    sums = [0] * width
    if stream is None:
        for i in bins:
            sums[i] += 1
    else:
        for i, value in zip(bins, stream):
            sums[i] += value
    if kind == "prefix":
        sums = list(accumulate(sums))
    elif kind == "==":
        sums[0] = 0
    else:
        total = sum(sums)
        sums[0] = 0
        sums = list(map(sub, repeat(total), sums))
    if not any(sums):
        return 0
    if scale != 1:
        sums = list(map(mul, repeat(scale), sums))
    return sums


class _Node:
    __slots__ = ("i", "rows", "mask", "shift", "children", "route", "saved",
                 "fixed", "scale")

    def __init__(self, i, rows):
        self.i = i
        self.rows = rows
        self.shift = 24 * i
        self.mask = _MASK << self.shift
        self.children = []
        self.route = self.saved = None
        self.fixed = None
        self.scale = 1

    def prepare(self, codes, tables, edges, columns):
        varying = []
        fixed = None
        for child in self.children:
            mask = child.mask
            if len(codes) == 1:
                projections = (next(iter(codes)) & mask,)
            else:
                projections = set()
                shared = {}
                for code in codes:
                    key = code & mask
                    if key in projections:
                        shared[key] = None
                    projections.add(key)
                if len(projections) > 1:
                    child.saved = shared or None

            p, a, op, b = edges[child.i - 1]
            if op in ("==", "!=") and len(projections) == 1:
                child.route = ("hash", self.rows, a, op, b)
            else:
                child.route = _route(_column(columns, tables, p, a),
                                     _column(columns, tables, child.i, b), op)
                if child.route is False:
                    return False
            if child.children and not child.prepare(projections, tables, edges, columns):
                return False

            if len(codes) == 1 or len(projections) > 1:
                varying.append(child)
                continue
            # Every term uses this exact factor. Multiply fixed siblings
            # once and keep at most one aligned vector at this node.
            incoming = child.message(next(iter(projections)))
            if type(incoming) is int:
                if not incoming:
                    return False
                self.scale *= incoming
            else:
                fixed = incoming if fixed is None else map(mul, fixed, incoming)
        self.children = varying
        if fixed is not None:
            self.fixed = list(fixed)
            if not any(self.fixed):
                return False
        return True

    def message(self, key):
        # Only multi-projection routes can be cached here. Store a scalar
        # or bucket sums, never a consumed iterator or repeated parent rows.
        saved = self.saved
        if saved is None or key not in saved:
            data = self.reduce(key)
        else:
            data = saved[key]
            if data is None:
                data = saved[key] = self.reduce(key)
        if type(data) is list:
            return map(data.__getitem__, self.route[3])
        return data

    def reduce(self, code):
        # A child supplies either a scalar or one value per row of this node.
        stream = self.fixed
        scale = self.scale
        for child in self.children:
            incoming = child.message(code & child.mask)
            if type(incoming) is int:
                if not incoming:
                    return 0
                scale *= incoming
            else:
                stream = incoming if stream is None else map(mul, stream, incoming)

        local = (code >> self.shift) & _MASK
        if local:
            values = _values(self.rows, local)
            stream = values if stream is None else map(mul, stream, values)

        route = self.route
        if route is None:
            return scale * (len(self.rows) if stream is None else sum(stream))
        if route[0] != "hash":
            return _bucket(route, stream, scale)
        output = _hash(self.rows, stream, *route[1:])
        if scale == 1 or type(output) is int:
            return output
        return map(mul, repeat(scale), output)


def _parents(tables, edges):
    # Removing an edge incident on a singleton amounts to filtering the
    # opposite table. The singleton still participates in its other edges.
    parents = [-1] * len(tables)
    for i in range(len(edges), 0, -1):
        p, a, op, b = edges[i - 1]
        if op == "*":
            continue
        if len(tables[i]) != 1:
            parents[i] = p
            continue
        if len(tables[p]) == 1:
            if not _TEST[op](tables[p][0][a], tables[i][0][b]):
                return None
        else:
            rows = tables[p]
            keep = map(_TEST[op], map(itemgetter(a), rows), repeat(tables[i][0][b]))
            tables[p] = tuple(compress(rows, keep))
            if not tables[p]:
                return None
    for i, p in enumerate(parents):
        if p >= 0 and len(tables[p]) == 1:
            _, a, op, b = edges[i - 1]
            rows = tables[i]
            keep = map(_TEST[op], repeat(tables[p][0][a]), map(itemgetter(b), rows))
            tables[i] = tuple(compress(rows, keep))
            if not tables[i]:
                return None
            parents[i] = -1
    return parents


def _fold_rows(terms, i, rows):
    """Integrate one independent table and collect like remaining terms."""
    shift = 24 * i
    mask = _MASK << shift
    moments = {0: len(rows)}
    out = {}
    for code, weight in terms.items():
        key = code & mask
        value = moments.get(key)
        if value is None:
            value = moments[key] = sum(_values(rows, key >> shift))
        _add(out, code ^ key, weight * value)
    return out


def solve(tables, edges, expr):
    """Return the exact scalar sum over valid selections, including duplicates."""
    if not all(tables) or expr == 0:
        return 0
    if not edges:
        if type(expr) is int:
            return expr * len(tables[0])
        if expr[0] == "col":
            return sum(map(itemgetter(expr[2]), tables[0]))

    tables = list(tables)
    parents = _parents(tables, edges)
    if parents is None:
        return 0
    terms = _expand(expr, tables)
    if not terms:
        return 0
    if len(terms) == 1 and max(parents) == -1:
        code, total = next(iter(terms.items()))
        for rows in tables:
            local = code & _MASK
            total *= sum(_values(rows, local)) if local else len(rows)
            if not total:
                return 0
            code >>= 24
        return total

    # Collapse isolated variables first. Each fold can cancel coefficients
    # before any of the comparison keys have to be sorted or indexed.
    nodes = [None] * len(tables)
    roots = []
    for i, p in enumerate(parents):
        if p < 0 and i not in parents:
            terms = _fold_rows(terms, i, tables[i])
            if not terms:
                return 0
            continue
        node = nodes[i] = _Node(i, tables[i])
        if p < 0:
            roots.append(node)
        else:
            nodes[p].children.append(node)

    if not roots:
        return terms[0]
    for i in range(len(edges), 0, -1):
        if parents[i] >= 0:
            nodes[parents[i]].mask |= nodes[i].mask

    for root in roots:
        last = root is roots[-1]
        codes = terms if last else {code & root.mask for code in terms}
        if not root.prepare(codes, tables, edges, {}):
            return 0
        if last:
            return sum(weight * root.reduce(code) for code, weight in terms.items())
        moments = {key: root.reduce(key) for key in codes}
        out = {}
        for code, weight in terms.items():
            key = code & root.mask
            _add(out, code ^ key, weight * moments[key])
        if not out:
            return 0
        terms = out
