"""Exact scalar sums on a forest of comparison joins, adapted from BQ."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, compress, repeat
from operator import eq, ge, gt, itemgetter, le, lt, mul, ne, sub

_BLOCK = (1 << 24) - 1
_FIELD = {1: 0, 64: 1, 4096: 2, 262144: 3}
_TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}


def _terms(expr, tables):
    # At most 48 leaves can contribute to any one six-bit exponent.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            v = tables[a][0][b]
            return {0: v} if v else {}
        return {1 << (24 * a + 6 * b): 1}

    if op == "-" and a == b:
        return {}
    left = _terms(a, tables)
    if not left and op == "*":
        return {}
    right = left if a == b else _terms(b, tables)
    if op == "*":
        result = {}
        for x, u in left.items():
            for y, v in right.items():
                k = x + y
                result[k] = result.get(k, 0) + u * v
    else:
        result = left.copy()
        for k, v in right.items():
            result[k] = result.get(k, 0) + (v if op == "+" else -v)
    return {k: v for k, v in result.items() if v}


def _local(rows, powers):
    """Multiply powers pointwise before summing across different rows."""
    field = _FIELD.get(powers)
    if field is not None:
        return map(itemgetter(field), rows)
    values = None
    while powers:
        field = ((powers & -powers).bit_length() - 1) // 6
        exponent = (powers >> (6 * field)) & 63
        column = map(itemgetter(field), rows)
        if exponent > 1:
            column = map(pow, column, repeat(exponent))
        values = column if values is None else map(mul, values, column)
        powers ^= exponent << (6 * field)
    return values


def _moment(rows, powers):
    return sum(_local(rows, powers)) if powers else len(rows)


def _single(rows, values, b, op, parents, a):
    """One requested child sum needs no reusable row-to-bucket index."""
    keys = map(itemgetter(b), rows)
    if len(rows) == 1:
        value = 1 if values is None else next(iter(values))
        if not value:
            return None
        sums = {rows[0][b]: value}
    elif values is None:
        sums = Counter(keys)
    else:
        sums = {}
        get = sums.get
        for key, v in zip(keys, values):
            sums[key] = get(key, 0) + v
        if not any(sums.values()):
            return None

    queries = map(itemgetter(a), parents)
    if len(sums) == 1:
        key, value = next(iter(sums.items()))
        hits = map(_TEST[op], queries, repeat(key))
        return hits if value == 1 else map(mul, repeat(value), hits)
    if op in ("==", "!="):
        hits = map(sums.get, queries, repeat(0))
        return hits if op == "==" else map(sub, repeat(sum(sums.values())), hits)

    ordered = sorted(sums)
    prefix = list(accumulate(map(sums.__getitem__, ordered), initial=0))
    cut = bisect_left if op in (">", "<=") else bisect_right
    hits = map(prefix.__getitem__, map(cut, repeat(ordered), queries))
    if op in ("<", "<="):
        return map(sub, repeat(prefix[-1]), hits)
    return hits


class _Plan:
    """Shared row weights and remaining term-dependent children."""

    __slots__ = ("rows", "shift", "scale", "fixed", "links")

    def __init__(self, rows, i, scale, fixed, links):
        self.rows = rows
        self.shift = 24 * i
        self.scale = scale
        self.fixed = fixed
        self.links = links

    def weights(self, code):
        values = self.fixed
        scale = self.scale
        powers = (code >> self.shift) & _BLOCK
        if powers:
            local = _local(self.rows, powers)
            values = local if values is None else map(mul, values, local)
        for link in self.links:
            part = link.read(code & link.mask)
            if type(part) is int:
                if not part:
                    return 0, None
                scale *= part
            else:
                values = part if values is None else map(mul, values, part)
        return scale, values

    def scalar(self, code):
        scale, values = self.weights(code)
        return scale * (len(self.rows) if values is None else sum(values))


class _Link:
    """A comparison reused by several different child projections."""

    __slots__ = ("child", "mask", "cache", "op", "bins", "size", "take")

    def __init__(self, child, mask, uses, op, b, parents, a):
        self.child = child
        self.mask = mask
        self.cache = {code: [n, None] for code, n in uses.items() if n > 1}
        self.op = op
        self.take = None
        if len(parents) == 1:
            return  # The child has already been restricted to this parent.

        rows = child.rows
        if op in ("==", "!="):
            rank = {}
            bins = [rank.setdefault(r[b], len(rank)) for r in rows]
            size = len(rank)
            self.bins = bins if size < len(rows) else None
            if op == "!=" and size == 1:
                only = rows[0][b]
                self.take = [-1 if r[a] == only else 0 for r in parents]
            else:
                missing = -1 if op == "==" else size
                get = rank.get
                self.take = [get(r[a], missing) for r in parents]
        else:
            keys = sorted(set(map(itemgetter(b), rows)))
            size = len(keys)
            cut = bisect_left if op in (">", "<=") else bisect_right
            if op in ("<", "<="):
                rank = {k: j for j, k in enumerate(reversed(keys))}
                last = size - 1
                self.take = [last - cut(keys, r[a]) for r in parents]
            else:
                rank = {k: j for j, k in enumerate(keys)}
                self.take = [cut(keys, r[a]) - 1 for r in parents]
            self.bins = [rank[r[b]] for r in rows]
        self.size = size

    def _reduce(self, code):
        if self.take is None or self.size == 1:
            return self.child.scalar(code)
        scale, values = self.child.weights(code)
        if not scale:
            return 0
        if self.bins is None:
            if values is None and self.op == "==":
                return scale
            result = [1] * self.size if values is None else list(values)
        else:
            result = [0] * self.size
            if values is None:
                for j in self.bins:
                    result[j] += 1
            else:
                for j, v in zip(self.bins, values):
                    result[j] += v
        if not any(result):
            return 0
        if self.op == "!=":
            total = sum(result)
            result = [total - v for v in result] + [total]
        elif self.op != "==":
            result = list(accumulate(result))
        return result if scale == 1 else [scale * v for v in result]

    def read(self, code):
        slot = self.cache.get(code)
        if slot is None:
            data = self._reduce(code)
            return data if type(data) is int else map(data.__getitem__, self.take)
        count, data = slot
        if data is None:
            data = self._reduce(code)
            if type(data) is not int and len(self.take) <= self.size:
                data = list(map(data.__getitem__, self.take))
            slot[1] = data
        if count == 1:
            del self.cache[code]
        else:
            slot[0] -= 1
        if type(data) is int or len(self.take) <= self.size:
            return data
        return map(data.__getitem__, self.take)


def _restrict(rows, parents, a, op, b):
    if len(parents) != 1:
        return rows
    test, key = _TEST[op], parents[0][a]
    return tuple(row for row in rows if test(key, row[b]))


def _build(i, rows, wanted, tables, children, masks):
    if not rows:
        return None
    single = len(wanted) == 1
    if single:
        only = next(iter(wanted))
    scale, fixed, pending = 1, None, []
    for c, a, op, b in children[i]:
        if single:
            # Only local powers matter. A single signature can pass through
            # the whole branch without allocating projection dictionaries.
            key, uses = only, wanted
        else:
            uses = {}
            mask = masks[c]
            for k in wanted:
                code = k & mask
                uses[code] = uses.get(code, 0) + 1
            if len(uses) > 1:
                pending.append((c, a, op, b, uses))
                continue
            key = next(iter(uses))

        # All terms use precisely the same child factor, even if signed.
        subset = _restrict(tables[c], rows, a, op, b)
        child = _build(c, subset, uses, tables, children, masks)
        if child is None:
            return None
        if len(rows) == 1:
            scale *= child.scalar(key)
            if not scale:
                return None
            continue
        child_scale, weights = child.weights(key)
        scale *= child_scale
        if not scale:
            return None
        part = _single(child.rows, weights, b, op, rows, a)
        if part is None:
            return None
        fixed = part if fixed is None else map(mul, fixed, part)

    if fixed is not None and not single:
        # Reuse the common product. A zero kills every term on that row.
        fixed = list(fixed)
        if 0 in fixed:
            rows = tuple(compress(rows, fixed))
            if not rows:
                return None
            fixed = list(filter(None, fixed))

    links = []
    for c, a, op, b, uses in pending:
        subset = _restrict(tables[c], rows, a, op, b)
        child = _build(c, subset, uses, tables, children, masks)
        if child is None:
            return None
        link = _Link(child, masks[c], uses, op, b, rows, a)
        if link.take is not None and -1 in link.take:
            live = [j >= 0 for j in link.take]
            rows = tuple(compress(rows, live))
            if not rows:
                return None
            if fixed is not None:
                fixed = list(compress(fixed, live))
            for prior in links:
                prior.take = list(compress(prior.take, live))
            link.take = list(compress(link.take, live))
        links.append(link)
    return _Plan(rows, i, scale, fixed, links)


def solve(tables, edges, expr):
    if not all(tables):
        return 0
    terms = _terms(expr, tables)
    if not terms:
        return 0
    if not edges:
        return sum(v * _moment(tables[0], k) for k, v in terms.items())
    children = [[] for _ in tables]
    masks = [_BLOCK << (24 * i) for i in range(len(tables))]
    roots = [0]
    for i in range(len(edges), 0, -1):
        p, a, op, b = edges[i - 1]
        if op == "*":
            roots.append(i)
        else:
            children[p].append((i, a, op, b))
            masks[p] |= masks[i]

    # Fold isolated tables first so remaining terms can merge or cancel
    # before any connected component needs comparison indexes.
    if len(roots) > 1:
        roots.sort(key=lambda i: bool(children[i]))
    factor = 1
    for i in roots:
        mask = masks[i]
        if len(terms) == 1:
            wanted = (next(iter(terms)) & mask,)
        else:
            wanted = {k & mask for k in terms} if len(roots) > 1 else terms
        if children[i]:
            part = _build(i, tables[i], wanted, tables, children, masks)
            if part is None:
                return 0
            if len(roots) == 1:
                return sum(v * part.scalar(k) for k, v in terms.items())
        # A common projection cannot distinguish any two terms. Keep that
        # portion of the signature unchanged and pull its sum outside.
        if len(wanted) == 1:
            key = next(iter(wanted))
            if children[i]:
                factor *= part.scalar(key)
                del part
            else:
                factor *= _moment(tables[i], key >> (24 * i))
            if not factor:
                return 0
            continue
        if children[i]:
            totals = {key: part.scalar(key) for key in wanted}
            del part
        else:
            rows = tables[i]
            shift = 24 * i
            totals = {k: _moment(rows, k >> shift) for k in wanted}

        remaining = {}
        for code, v in terms.items():
            key = code & mask
            rest = code ^ key
            remaining[rest] = remaining.get(rest, 0) + v * totals[key]
        terms = {k: v for k, v in remaining.items() if v}
        if not terms:
            return 0
    return factor * sum(terms.values())
