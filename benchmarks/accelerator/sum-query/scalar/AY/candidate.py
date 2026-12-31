"""Compute a scalar sum of integer products over a forest of joins."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, compress, repeat
from operator import eq, ge, gt, itemgetter, le, lt, mul, ne, sub


_BLOCK = (1 << 24) - 1
_TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}
_ZERO = (0, None)


def _expand(expr, tables):
    # Six bits per exponent suffice for 48 leaves. Adding codes multiplies
    # their monomials without carrying from one field into the next.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            value = tables[a][0][b]
            return {0: value} if value else {}
        return {1 << (24 * a + 6 * b): 1}
    left = _expand(a, tables)
    if op == "*":
        if not left:
            return {}
        right = _expand(b, tables)
        if len(left) == len(right) == 1:
            i, x = next(iter(left.items()))
            j, y = next(iter(right.items()))
            return {i + j: x * y}
        result = {}
        for i, x in left.items():
            for j, y in right.items():
                code = i + j
                result[code] = result.get(code, 0) + x * y
        return {k: v for k, v in result.items() if v}
    sign = 1 if op == "+" else -1
    for code, coefficient in _expand(b, tables).items():
        value = left.get(code, 0) + sign * coefficient
        if value:
            left[code] = value
        else:
            left.pop(code, None)
    return left


def _scan(rows, values, parents, a, op, b):
    """Send one projection directly without building a reusable index."""
    if len(parents) == 1:
        hits = map(_TEST[op], repeat(parents[0][a]), map(itemgetter(b), rows))
        amount = sum(hits) if values is None else sum(compress(values, hits))
        return amount, None
    keys = map(itemgetter(a), parents)
    if len(rows) == 1:
        factor = 1 if values is None else sum(values)
        return factor, map(_TEST[op], keys, repeat(rows[0][b]))

    if values is None:
        totals = Counter(map(itemgetter(b), rows))
    else:
        totals = {}
        get = totals.get
        for row, value in zip(rows, values):
            if value:
                key = row[b]
                totals[key] = get(key, 0) + value
        if not any(totals.values()):
            return _ZERO

    if len(totals) == 1:
        key, factor = next(iter(totals.items()))
        return factor, map(_TEST[op], keys, repeat(key))
    if op == "==" or op == "!=":
        matched = map(totals.get, keys, repeat(0))
        if op == "!=":
            matched = map(sub, repeat(sum(totals.values())), matched)
        return 1, matched

    if len(totals) > 4 * len(parents):
        # Use the smaller set of parent boundaries to limit the sort and
        # cumulative array. Each child weight enters one bucket.
        labels = sorted(set(keys))
        bins = [0] * (len(labels) + 1)
        search = bisect_right if op in (">", "<=") else bisect_left
        for key, weight in totals.items():
            bins[search(labels, key)] += weight
        if op in ("<", "<="):
            results = dict(zip(reversed(labels), accumulate(reversed(bins))))
        else:
            results = dict(zip(labels, accumulate(bins)))
        if len(labels) == 1:
            return results[labels[0]], None
        return 1, map(results.__getitem__, map(itemgetter(a), parents))

    cuts = sorted(totals)
    search = bisect_right if op in (">=", "<") else bisect_left
    if op in ("<", "<="):
        sums = list(accumulate(map(totals.__getitem__, reversed(cuts)), initial=0))
        sums.reverse()
    else:
        sums = list(accumulate(map(totals.__getitem__, cuts), initial=0))
    return 1, map(sums.__getitem__, map(search, repeat(cuts), keys))


def _common(mapping):
    values = iter(mapping.values())
    first = next(values)
    return first if all(v == first for v in values) else None


def _index(rows, b, op, dst, parent):
    """Prepare row slots and parent lookups shared by distinct projections."""
    src = tuple(map(itemgetter(b), rows))
    child = set(src)
    if op in ("==", "!="):
        if parent.isdisjoint(child):
            return False if op == "==" else None
        if len(parent) == len(child) == 1:
            return None if op == "==" else False
        # A missing parent key addresses an extra zero bin.
        unique = len(child) == len(rows)
        ids = {v: j for j, v in enumerate(src if unique else child)}
        slots = None if unique else tuple(map(ids.__getitem__, src))
        take = ids[dst[0]] if len(parent) == 1 else tuple(map(ids.get, dst, repeat(len(child))))
        size = len(child) + 1
    else:
        suffix = op in ("<", "<=")
        if len(parent) <= len(child):
            # The cut separates accepting parent keys from rejecting ones.
            cuts = sorted(parent)
            search = bisect_right if op in (">", "<=") else bisect_left
            bins = {v: search(cuts, v) for v in child}
            common = _common(bins)
            if common in (0, len(cuts)):
                return None if (common != 0) == suffix else False
            ids = {v: j + 1 for j, v in enumerate(cuts)}
            slots = tuple(map(bins.__getitem__, src))
            take = 1 if len(parent) == 1 else tuple(map(ids.__getitem__, dst))
            size = len(cuts) + 1
        else:
            cuts = sorted(child)
            search = bisect_right if op in (">=", "<") else bisect_left
            ids = {v: j for j, v in enumerate(cuts)}
            limits = {v: search(cuts, v) for v in parent}
            common = _common(limits)
            if common in (0, len(cuts)):
                return None if (common == 0) == suffix else False
            slots = tuple(map(ids.__getitem__, src))
            take = common if common is not None else tuple(map(limits.__getitem__, dst))
            size = len(cuts)
        op = "suffix" if suffix else "prefix"
    return size, slots, take, op


def _gather(plan, values):
    size, slots, take, mode = plan
    if slots is None:
        if values is None:
            if type(take) is int or size - 1 not in take:
                return (1 if mode == "==" else size - 2), None
            sums = [1] * (size - 1)
        else:
            sums = list(values)
        sums.append(0)
    else:
        sums = [0] * size
        if values is None:
            for slot in slots:
                sums[slot] += 1
        else:
            for slot, value in zip(slots, values):
                sums[slot] += value
    if not any(sums):
        return _ZERO
    if mode == "prefix":
        sums = list(accumulate(sums, initial=0))
    elif mode == "suffix":
        sums = list(accumulate(reversed(sums), initial=0))
        sums.reverse()
    elif mode == "!=":
        total = sum(sums)
        sums = [total - value for value in sums]
    if type(take) is int:
        return sums[take], None
    return 1, map(sums.__getitem__, take)


class _Table:
    __slots__ = ("rows", "shift", "mask", "children", "up", "plan", "cache")

    def __init__(self, rows, i):
        self.rows = rows
        self.shift = 24 * i
        self.mask = _BLOCK << self.shift
        self.children = []
        self.up = self.plan = self.cache = None

    def prepare(self, codes):
        last_axis = None
        for child in self.children:
            mask = child.mask
            freq = {}
            for key in codes:
                part = key & mask
                freq[part] = freq.get(part, 0) + 1
            if len(freq) < len(codes):
                repeated = [key for key, n in freq.items() if n > 1]
                if len(repeated) > 4:
                    repeated = sorted(repeated, key=freq.get, reverse=True)[:4]
                child.cache = dict.fromkeys(repeated)
            if len(freq) > 1:
                if len(child.rows) > 1 and len(child.up[0]) > 1:
                    # Reuse one parent axis across neighboring sibling edges.
                    parents, a, op, b = child.up
                    if a != last_axis:
                        dst = tuple(map(itemgetter(a), parents))
                        parent = set(dst)
                        last_axis = a
                    child.plan = _index(child.rows, b, op, dst, parent)
                    if child.plan is False:
                        return False
                    if child.plan is None:
                        child.up = None
                if child.children and not child.prepare(freq):
                    return False
        return True

    def reduce(self, code):
        # A message consists of a scalar and an optional stream in physical
        # parent row order. Keep the scalar outside all row multiplications.
        values = None
        scale = 1
        for child in self.children:
            key = code & child.mask
            cache = child.cache
            if cache is not None and key in cache:
                pair = cache[key]
                if pair is None:
                    factor, stream = child.reduce(key)
                    if factor and stream is not None:
                        stream = tuple(stream)
                        if not any(stream):
                            factor, stream = _ZERO
                    pair = cache[key] = (factor, stream)
                factor, stream = pair
            else:
                factor, stream = child.reduce(key)
            if not factor:
                return _ZERO
            scale *= factor
            if stream is not None:
                values = stream if values is None else map(mul, values, stream)

        bits = (code >> self.shift) & _BLOCK
        while bits:
            field = ((bits & -bits).bit_length() - 1) // 6
            power = (bits >> (6 * field)) & 63
            column = map(itemgetter(field), self.rows)
            if power != 1:
                column = map(pow, column, repeat(power))
            values = column if values is None else map(mul, values, column)
            bits ^= power << (6 * field)

        if self.up is None:
            return scale * (len(self.rows) if values is None else sum(values)), None
        if self.plan is None:
            weight, out = _scan(self.rows, values, *self.up)
        else:
            weight, out = _gather(self.plan, values)
        if not weight:
            return _ZERO
        return scale * weight, out


def _forest(tables, edges):
    nodes = [_Table(rows, i) for i, rows in enumerate(tables)]
    roots = []
    for i in range(len(edges), 0, -1):
        p, a, op, b = edges[i - 1]
        child = nodes[i]
        if op == "*":
            roots.append(child)
        elif len(tables[p]) == len(tables[i]) == 1:
            if not _TEST[op](tables[p][0][a], tables[i][0][b]):
                return []
            roots.append(child)
        else:
            child.up = (tables[p], a, op, b)
            nodes[p].children.append(child)
            nodes[p].mask |= child.mask

    roots.append(nodes[0])
    return roots


def solve(tables, edges, expr):
    """Sum the expression over the matching physical row selections."""
    if not all(tables):
        return 0
    if not edges:
        if type(expr) is int:
            return expr * len(tables[0])
        if expr[0] == "col":
            return sum(map(itemgetter(expr[2]), tables[0]))
    terms = _expand(expr, tables)
    if not terms:
        return 0

    roots = _forest(tables, edges)
    if not roots:
        return 0
    if len(terms) == 1:
        code, coefficient = next(iter(terms.items()))
        for component in roots:
            coefficient *= component.reduce(code)[0]
            if not coefficient:
                return 0
        return coefficient

    # Replace each disconnected component by its scalar sums. Terms that
    # now have the same remaining fields can merge or cancel immediately.
    scale = 1
    if len(roots) > 1:
        # Fold smaller components first, leaving the largest tree for last.
        roots.sort(key=lambda t: (t.mask.bit_count(), len(t.rows)), reverse=True)
    while len(roots) > 1:
        root = roots.pop()
        mask = root.mask
        parts = dict.fromkeys(code & mask for code in terms)
        if len(parts) == 1:
            scale *= root.reduce(next(iter(parts)))[0]
            if not scale:
                return 0
            continue
        if root.children and not root.prepare(parts):
            return 0
        remaining = {}
        for code, coefficient in terms.items():
            part = code & mask
            value = parts[part]
            if value is None:
                value = parts[part] = root.reduce(part)[0]
            if value:
                key = code ^ part
                remaining[key] = remaining.get(key, 0) + coefficient * value
        terms = {k: v for k, v in remaining.items() if v}
        if not terms:
            return 0

    root = roots[0]
    if len(terms) > 1 and root.children and not root.prepare(terms):
        return 0
    total = 0
    for code, coefficient in terms.items():
        total += coefficient * root.reduce(code)[0]
    return scale * total
