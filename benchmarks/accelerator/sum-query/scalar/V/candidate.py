"""Exact scalar sums over a tree of row comparisons."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, islice, repeat
from math import gcd, prod
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, neg, sub


# A table has four six-bit exponents. A monomial has at most 48 leaves.
# Once a table is eliminated its slot selects a projected column instead.
_MASK = (1 << 24) - 1
_TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}


def _expand(expr):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, x, y = expr
    if op == "col":
        return {1 << (24 * x + 6 * y): 1}
    left = _expand(x)
    if op == "*" and not left:
        return {}
    right = _expand(y)
    if op == "*":
        if not right:
            return {}
        if len(left) == 1:
            key, scale = next(iter(left.items()))
            return {key + k: scale * c for k, c in right.items()}
        if len(right) == 1:
            key, scale = next(iter(right.items()))
            return {key + k: scale * c for k, c in left.items()}
        out = {}
        for k, a in left.items():
            for j, b in right.items():
                out[k + j] = out.get(k + j, 0) + a * b
    else:
        out = left
        for k, c in right.items():
            out[k] = out.get(k, 0) + (c if op == "+" else -c)
    return {k: c for k, c in out.items() if c}


def _parts(poly, mask):
    """Return pairs of local and exterior polynomials whose products sum to poly."""
    if len(poly) == 1:
        key, coeff = next(iter(poly.items()))
        local = key & mask
        return [(((local, 1),), ((key ^ local, coeff),))]
    outside = {}
    for key, coeff in poly.items():
        local = key & mask
        outside.setdefault(local, []).append((key ^ local, coeff))
    if len(outside) == 1:
        local, terms = next(iter(outside.items()))
        return [(((local, 1),), terms)]

    # Include the constant local monomial in the same grouping as the others.
    # This permits projecting e.g. x + 1 once, with no separate count.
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

    result = []
    for signature, local in groups.items():
        exterior = ((signature, 1),) if type(signature) is int else signature
        if len(local) == 1 and local[0][1] != 1:
            # Move a single coefficient outside the row loop.
            key, scale = local[0]
            local = ((key, 1),)
            exterior = [(k, c * scale) for k, c in exterior]
        result.append((local, exterior))
    return result


def _times(x, y):
    if type(x) is int:
        if type(y) is int:
            return x * y
        if x == 1:
            return y
        if x == -1:
            return map(neg, y)
        return map(mul, repeat(x), y) if x else 0
    if type(y) is int:
        if y == 1:
            return x
        return map(mul, x, repeat(y)) if y else 0
    return map(mul, x, y)


def _plus(x, y):
    if type(x) is int:
        if type(y) is int:
            return x + y
        return map(add, repeat(x), y) if x else y
    if type(y) is int:
        return map(add, x, repeat(y)) if y else x
    return map(add, x, y)


def _term(rows, shift, children, key, coeff):
    for bit, columns in children:
        slot = (key >> bit) & _MASK
        if slot:
            coeff = _times(coeff, columns[slot])
    powers = (key >> shift) & _MASK
    field = 0
    while powers:
        exponent = powers & 63
        if exponent:
            values = map(itemgetter(field), rows)
            if exponent != 1:
                values = map(pow, values, repeat(exponent))
            coeff = _times(coeff, values)
        powers >>= 6
        field += 1
    return coeff


def _column(rows, shift, children, terms):
    if len(terms) == 1:
        key, coeff = terms[0]
        return _term(rows, shift, children, key, coeff)
    common = 1
    varying = []
    for bit, columns in children:
        slot = (terms[0][0] >> bit) & _MASK
        if all((key >> bit) & _MASK == slot for key, _ in terms):
            common = _times(common, columns[slot])
        else:
            varying.append((bit, columns))
    result = 0
    for key, coeff in terms:
        result = _plus(result, _term(rows, shift, varying, key, coeff))
    return _times(common, result)


def _eliminate(poly, rows, shift, mask, children):
    """Integrate an independent component directly into the remaining terms."""
    if len(poly) == 1:
        key, coeff = next(iter(poly.items()))
        local = key & mask
        if not local:
            return {key: len(rows) * coeff}
        total = sum(_term(rows, shift, children, local, 1))
        return {key ^ local: coeff * total} if total else {}
    totals = {}
    out = {}
    for key, coeff in poly.items():
        local = key & mask
        if local not in totals:
            col = _term(rows, shift, children, local, 1)
            totals[local] = len(rows) * col if type(col) is int else sum(col)
        other = key ^ local
        out[other] = out.get(other, 0) + coeff * totals[local]
    return {k: c for k, c in out.items() if c}


def _finish(poly, rows, children):
    # Zero slots are units. Every nonzero key includes at least one vector.
    # Apply each coefficient once after summation, even for large integers.
    answer = 0
    for key, coeff in poly.items():
        if key:
            answer += coeff * sum(_term(rows, 0, children, key, 1))
        else:
            answer += coeff * len(rows)
    return answer


def _last_edge(parts, project, rows, pending):
    """Stream the final child summaries straight into the scalar reduction."""
    total = 0
    for local, exterior in parts:
        child = project(_column(rows[1], 24, pending[1], local))
        if type(child) is int and not child:
            continue
        if len(exterior) == 1:
            key, coeff = exterior[0]
            parent = _term(rows[0], 0, pending[0], key, 1) if key else 1
        else:
            coeff = 1
            parent = _column(rows[0], 0, pending[0], exterior)
        joint = _times(parent, child)
        total += coeff * (len(rows[0]) * joint if type(joint) is int else sum(joint))
    return total


def _equality(rows, parent, a, b, invert, single):
    if single:
        # One column needs neither a code vector nor a parent index.
        def direct(col):
            buckets = {}
            get = buckets.get
            if type(col) is int:
                for row in rows:
                    key = row[b]
                    buckets[key] = get(key, 0) + col
            else:
                for row, value in zip(rows, col):
                    key = row[b]
                    buckets[key] = get(key, 0) + value
            hits = map(get, map(itemgetter(a), parent), repeat(0))
            if invert:
                return map(sub, repeat(sum(buckets.values())), hits)
            return hits
        return direct

    index = {}
    codes = [index.setdefault(row[b], len(index)) for row in rows]
    size = len(index)
    picks = list(map(index.get, map(itemgetter(a), parent), repeat(size)))
    if picks[0] == size and picks[-1] == size and picks.count(size) == len(picks):
        if invert:
            return lambda col: len(rows) * col if type(col) is int else sum(col)
        return None

    def grouped(col):
        if size == len(rows):
            totals = [col] * size if type(col) is int else list(col)
            totals.append(0)
        else:
            totals = [0] * (size + 1)
            values = repeat(col) if type(col) is int else col
            for k, v in zip(codes, values):
                totals[k] += v
        if invert:
            totals = list(map(sub, repeat(sum(totals)), totals))
        return map(totals.__getitem__, picks)
    return grouped


def _ordered(rows, parent, a, op, b):
    # Child rows are already ordered so the qualifying set is a prefix.
    keys = list(map(itemgetter(b), rows))
    descending = op == "<" or op == "<="
    if descending:
        keys.reverse()
    cut = bisect_left if op == ">" or op == "<=" else bisect_right
    ranks = map(cut, repeat(keys), map(itemgetter(a), parent))
    picks = list(map(sub, repeat(len(keys)), ranks)) if descending else list(ranks)
    limit = max(picks)
    if not limit:
        return None
    if picks.count(limit) == len(picks):
        return lambda col: limit * col if type(col) is int else sum(islice(col, limit))

    def project(col):
        if type(col) is int:
            return picks if col == 1 else map(mul, repeat(col), picks)
        prefix = list(accumulate(islice(col, limit), initial=0))
        return map(prefix.__getitem__, picks)
    return project


def _fixed(rows, k):
    key = rows[0][k]
    return len(rows) == 1 or (rows[-1][k] == key and all(row[k] == key for row in rows))


def solve(tables, edges, expr):
    if expr == 0 or not all(tables):
        return 0
    if type(expr) is int and all(edge[2] == "*" for edge in edges):
        return expr * prod(map(len, tables))
    poly = _expand(expr)
    if not poly:
        return 0
    if not edges:
        return _finish(poly, tables[0], ())
    rows = list(tables)
    links = list(edges)
    # A fixed key makes a comparison a filter on just the opposite table.
    # Finish filtering and sorting before aligning any child summaries.
    for i, (p, a, op, b) in enumerate(edges, 1):
        if op == "*":
            links[i - 1] = None
        elif _fixed(rows[p], a):
            key, test = rows[p][0][a], _TEST[op]
            rows[i] = [row for row in rows[i] if test(key, row[b])]
            if not rows[i]:
                return 0
            links[i - 1] = None
        elif _fixed(rows[i], b):
            key, test = rows[i][0][b], _TEST[op]
            rows[p] = [row for row in rows[p] if test(row[a], key)]
            if not rows[p]:
                return 0
            links[i - 1] = None
        elif op != "==" and op != "!=":
            rows[i] = sorted(rows[i], key=itemgetter(b), reverse=op in ("<", "<="))

    pending = [[] for _ in rows]
    for i in range(len(links), 0, -1):
        shift = 24 * i
        children = pending[i]
        mask = _MASK << shift
        for bit, _ in children:
            mask |= _MASK << bit
        edge = links[i - 1]
        if edge is None:
            poly = _eliminate(poly, rows[i], shift, mask, children)
        else:
            p, a, op, b = edge
            parts = _parts(poly, mask)
            if op == "==" or op == "!=":
                project = _equality(rows[i], rows[p], a, b, op == "!=", len(parts) == 1)
            else:
                project = _ordered(rows[i], rows[p], a, op, b)
            if project is None:
                return 0
            if i == 1:
                return _last_edge(parts, project, rows, pending)
            # Slot zero is a unit. Counts appear only through the projection
            # of the constant monomial in the local formula.
            columns = [1]
            out = {}
            for local, exterior in parts:
                values = project(_column(rows[i], shift, children, local))
                if type(values) is not int:
                    if type(values) is not list:
                        values = list(values)
                    first = values[0]
                    if first == values[-1] and values.count(first) == len(values):
                        values = first
                if type(values) is int:
                    if values:
                        for key, coeff in exterior:
                            out[key] = out.get(key, 0) + coeff * values
                else:
                    tag = len(columns) << shift
                    columns.append(values)
                    for key, coeff in exterior:
                        out[key | tag] = coeff
            poly = {k: c for k, c in out.items() if c}
            if len(columns) > 1:
                pending[p].append((shift, columns))
        if not poly:
            return 0
        pending[i] = None

    # No grouping, root labels or separate count pass.
    return _finish(poly, rows[0], pending[0])
