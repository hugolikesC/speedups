"""Exact grouped polynomial sums over a tree of comparisons."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, islice, repeat
from math import gcd
from operator import add, itemgetter, mul, sub


# A monomial uses four six-bit exponents per table. At most 48 leaves
# can contribute to any one exponent. A retired table's slot instead
# selects one of its summaries, with zero denoting the matching count.
_MASK = (1 << 24) - 1


def _expand(expr):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        return {1 << (24 * a + 6 * b): 1}
    left = _expand(a)
    right = _expand(b)
    if op == "*":
        out = {}
        for u, x in left.items():
            for v, y in right.items():
                k = u + v
                out[k] = out.get(k, 0) + x * y
    else:
        out = left
        for k, y in right.items():
            out[k] = out.get(k, 0) + (y if op == "+" else -y)
    return {k: c for k, c in out.items() if c}


def _local_mask(shift, children):
    mask = _MASK << shift
    for bit, _ in children:
        mask |= _MASK << bit
    return mask


def _split(poly, shift, children):
    """Group local terms whose exterior polynomials are proportional."""
    mask = _local_mask(shift, children)
    remaining = {}
    outside = {}
    for key, coeff in poly.items():
        local = key & mask
        if local:
            outside.setdefault(local, []).append((key ^ local, coeff))
        else:
            # An absent subtree contributes its count, encoded by slot zero.
            remaining[key] = coeff

    groups = {}
    for local, terms in outside.items():
        if len(terms) == 1:
            signature, scale = terms[0]
        else:
            terms.sort()
            scale = gcd(*(c for _, c in terms))
            if terms[0][1] < 0:
                scale = -scale
            signature = tuple((k, c // scale) for k, c in terms)
        groups.setdefault(signature, []).append((local, scale))

    for number, signature in enumerate(groups, 1):
        tag = number << shift
        if type(signature) is int:
            remaining[signature | tag] = 1
        else:
            for key, coeff in signature:
                remaining[key | tag] = coeff
    return remaining, groups.values()


def _times(x, y):
    """A scalar broadcasts. A non-scalar has one element per current row."""
    if type(x) is int:
        if type(y) is int:
            return x * y
        if x == 0 or x == 1:
            return 0 if x == 0 else y
        return map(mul, repeat(x), y)
    if type(y) is int:
        if y == 0 or y == 1:
            return 0 if y == 0 else x
        return map(mul, x, repeat(y))
    return map(mul, x, y)


def _plus(x, y):
    if type(x) is int:
        if type(y) is int:
            return x + y
        if not x:
            return y
        return map(add, repeat(x), y)
    if type(y) is int:
        return map(add, x, repeat(y)) if y else x
    return map(add, x, y)


def _count(children):
    result = 1
    for _, columns in children:
        result = _times(result, columns[0])
    return result


def _column(rows, shift, children, terms):
    # Pull any child summary common to the entire sum outside it. In
    # particular this avoids repeating counts of uninvolved subtrees.
    common = 1
    varying = []
    for bit, columns in children:
        slot = (terms[0][0] >> bit) & _MASK
        if len(columns) == 1 or all(((key >> bit) & _MASK) == slot for key, _ in terms):
            common = _times(common, columns[slot])
        else:
            varying.append((bit, columns))

    result = 0
    for key, coeff in terms:
        value = coeff
        for bit, columns in varying:
            value = _times(value, columns[(key >> bit) & _MASK])
        powers = (key >> shift) & _MASK
        field = 0
        while powers:
            exponent = powers & 63
            if exponent:
                data = map(itemgetter(field), rows)
                if exponent != 1:
                    data = map(pow, data, repeat(exponent))
                value = _times(value, data)
            field += 1
            powers >>= 6
        result = _plus(result, value)
    return _times(result, common)


def _absorb(poly, rows, shift, children, project, count):
    """Identical qualifying subsets let us eliminate this component now."""
    mask = _local_mask(shift, children)
    sums = {0: count}
    out = {}
    for key, coeff in poly.items():
        local = key & mask
        if local not in sums:
            sums[local] = project(_column(rows, shift, children, ((local, 1),)))
        rest = key ^ local
        out[rest] = out.get(rest, 0) + coeff * sums[local]
    return {k: c for k, c in out.items() if c}


def _projector(rows, parent, edge):
    """A scalar result certifies identical matches for every parent row."""
    _, a, op, b = edge
    n = len(rows)
    if op == "*":
        return lambda col: n * col if type(col) is int else sum(col)

    x = map(itemgetter(a), parent)
    y = map(itemgetter(b), rows)
    if op in ("==", "!="):
        # Deduplicate only the key labels. Every physical row has a bucket.
        index = {}
        codes = [index.setdefault(key, len(index)) for key in y]
        size = len(index)
        picks = list(map(index.get, x, repeat(size)))
        uniform = picks[0] == picks[-1] and picks.count(picks[0]) == len(picks)

        def equality(col):
            if size == n:
                totals = [col] * n if type(col) is int else list(col)
                totals.append(0)
            else:
                totals = [0] * (size + 1)
                source = repeat(col) if type(col) is int else col
                for code, value in zip(codes, source):
                    totals[code] += value
            if uniform:
                same = totals[picks[0]]
                return same if op == "==" else sum(totals) - same
            if op == "!=":
                totals = list(map(sub, repeat(sum(totals)), totals))
            return list(map(totals.__getitem__, picks))

        return equality

    # Ordered tables are already in qualifying-prefix order. Use ascending
    # keys for the binary searches, reversing the rank for descending rows.
    keys = list(y)
    descending = op in ("<", "<=")
    if descending:
        keys.reverse()
    cut = bisect_left if op in (">", "<=") else bisect_right
    # The sample only decides whether to share binary searches. Distinct
    # keys are always determined over the entire parent column.
    if len(parent) >= 128 and len({row[a] for row in parent[:64]}) <= 32:
        distinct = dict.fromkeys(map(itemgetter(a), parent))
        by_key = dict(zip(distinct, map(cut, repeat(keys), distinct)))
        ranks = map(by_key.__getitem__, x)
    else:
        ranks = map(cut, repeat(keys), x)
    picks = list(map(sub, repeat(n), ranks)) if descending else list(ranks)
    if picks[0] == picks[-1] and picks.count(picks[0]) == len(picks):
        length = picks[0]
        return lambda col: length * col if type(col) is int else sum(islice(col, length))

    def ordered(col):
        if type(col) is int:
            return picks if col == 1 else list(map(mul, repeat(col), picks))
        prefix = list(accumulate(col, initial=0))
        return list(map(prefix.__getitem__, picks))

    return ordered


def _finish(rows, children, group, poly, multiplicity):
    counts = _count(children)
    count_col = repeat(counts) if type(counts) is int else counts
    groups = {}
    get = groups.get
    if not poly or (len(poly) == 1 and 0 in poly):
        factor = poly.get(0, 0)
        for row, count in zip(rows, count_col):
            if count:
                key = row[group]
                groups[key] = get(key, 0) + count
        return tuple((k, n * multiplicity, n * factor) for k, n in sorted(groups.items()))

    totals = _column(rows, 0, children, tuple(poly.items()))
    total_col = repeat(totals) if type(totals) is int else totals
    for row, count, value in zip(rows, count_col, total_col):
        if count:
            key = row[group]
            c, s = get(key, (0, 0))
            groups[key] = (c + count, s + value)
    return tuple((k, n * multiplicity, s) for k, (n, s) in sorted(groups.items()))


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    rows = list(tables)
    # Fix row order before aligning any descendant summaries to these rows.
    for i, (_, _, op, b) in enumerate(edges, 1):
        if op in ("<", "<=", ">", ">="):
            rows[i] = sorted(rows[i], key=itemgetter(b), reverse=op in ("<", "<="))

    pending = [[] for _ in rows]
    poly = _expand(expr)
    multiplicity = 1
    for i in range(len(edges), 0, -1):
        edge = edges[i - 1]
        parent = edge[0]
        shift = 24 * i
        children = pending[i]
        project = _projector(rows[i], rows[parent], edge)
        count = project(_count(children))
        if type(count) is int:
            if not count:
                return ()
            # Counts still need this factor. Signed sums absorb the entire
            # component, including its count for terms with no local fields.
            multiplicity *= count
            poly = _absorb(poly, rows[i], shift, children, project, count)
        else:
            if not any(count):
                return ()
            poly, parts = _split(poly, shift, children)
            columns = [count]
            for part in parts:
                columns.append(project(_column(rows[i], shift, children, part)))
            pending[parent].append((shift, columns))
        pending[i] = None
    return _finish(rows[0], pending[0], group, poly, multiplicity)
