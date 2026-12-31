"""Exact scalar contraction of a polynomial over a tree of integer relations."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, compress, repeat
from math import gcd, prod
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, neg, sub


# BY's six bits per exponent cover all 48 leaves. Once a table is
# eliminated, its 24 bits can instead identify a conditional sum.
_MASK = (1 << 24) - 1
_TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}


def _uniform(values):
    x = values[0]
    n = len(values)
    return x == values[-1] == values[n // 2] and values.count(x) == n


def _expand(expr, nodes, edges):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        # Along a matching equality chain either endpoint has the same value.
        while a and len(nodes[a].rows) > 1:
            p, k, test, child_key = edges[a - 1]
            if test != "==" or child_key != b:
                break
            a, b = p, k
        source = nodes[a]
        rows = source.rows
        if rows[0][b] == rows[-1][b] == rows[len(rows) // 2][b]:
            value = source.column(b)
            if type(value) is int:
                return {0: value} if value else {}
        return {1 << (source.shift + 6 * b): 1}

    left = _expand(a, nodes, edges)
    if op == "*" and not left:
        return {}
    right = _expand(b, nodes, edges)
    if op == "*":
        result = {}
        for u, c in left.items():
            for v, d in right.items():
                key = u + v
                result[key] = result.get(key, 0) + c * d
    else:
        result = left
        for v, d in right.items():
            result[v] = result.get(v, 0) + (d if op == "+" else -d)
    return {k: c for k, c in result.items() if c}


def _multiply(x, y):
    if type(x) is int:
        if type(y) is int:
            return x * y
        if x == 1:
            return y
        if not x:
            return 0
        if x == -1:
            return map(neg, y)
        return map(mul, repeat(x), y)
    if type(y) is int:
        return _multiply(y, x)
    return map(mul, x, y)


def _add(x, y, c):
    if type(x) is int:
        if not x:
            return _multiply(c, y)
        if type(y) is int:
            return x + c * y
        x = repeat(x)
    elif type(y) is int:
        if not y:
            return x
        y = repeat(y)
    if c == 1:
        return map(add, x, y)
    if c == -1:
        return map(sub, x, y)
    return map(add, x, map(mul, y, repeat(c)))


def _sum(values, size):
    return values * size if type(values) is int else sum(values)


def _dot(x, y, size):
    if type(x) is int:
        return x * _sum(y, size)
    if type(y) is int:
        return y * sum(x)
    return sum(map(mul, x, y))


class _Table:
    __slots__ = ("rows", "shift", "mask", "columns", "orders", "ordered",
                 "children", "powers", "single")

    def __init__(self, i, rows):
        self.rows = rows
        self.shift = i * 24
        self.mask = _MASK << self.shift
        self.columns = [None] * 4
        self.orders = {}
        self.ordered = 0
        self.children = []
        self.powers = {}
        self.single = False

    def column(self, k):
        values = self.columns[k]
        if values is None:
            if len(self.rows) == 1:
                values = self.rows[0][k]
            else:
                values = tuple(map(itemgetter(k), self.rows))
                if _uniform(values):
                    values = values[0]
            self.columns[k] = values
        return values

    def order(self, k, values):
        """Share a rank assignment when several edges index the same field."""
        if k not in self.orders:
            if self.ordered & (1 << k):
                keys = tuple(sorted(set(values)))
            else:
                keys = tuple(dict.fromkeys(values))
            index = dict(zip(keys, range(len(keys))))
            ranks = None if values == keys else tuple(map(index.__getitem__, values))
            self.orders[k] = keys, index, ranks
        return self.orders[k]

    def product(self, key):
        """Return a scalar or a single-use stream of row products."""
        code = (key >> self.shift) & _MASK
        result = 1
        while code:
            k = ((code & -code).bit_length() - 1) // 6
            bits = 6 * k
            power = (code >> bits) & 63
            code ^= power << bits
            if self.single and power == 1 and self.columns[k] is None:
                values = map(itemgetter(k), self.rows)
            elif power == 1:
                values = self.column(k)
            else:
                token = power << bits
                values = self.powers.get(token)
                if values is None:
                    col = self.column(k)
                    values = map(mul, col, col) if power == 2 else map(pow, col, repeat(power))
                    if not self.single:
                        values = self.powers[token] = tuple(values)
            result = _multiply(result, values)
        for shift, sums in self.children:
            index = (key >> shift) & _MASK
            if index:
                result = _multiply(result, sums[index])
        return result

    def combine(self, parts):
        if len(parts) == 1:
            key, c = parts[0]
            return _multiply(c, self.product(key))
        # Pull equal powers and identical child factors outside the sum.
        first = parts[0][0]
        changed = 0
        for key, _ in parts:
            changed |= first ^ key
        common = 0
        for shift in range(self.shift, self.shift + 24, 6):
            if not ((changed >> shift) & 63):
                common |= first & (63 << shift)
        for shift, _ in self.children:
            if not ((changed >> shift) & _MASK):
                common |= first & (_MASK << shift)
        result = 0
        for key, c in parts:
            result = _add(result, self.product(key ^ common), c)
        if common:
            result = _multiply(result, self.product(common))
        return result


def _masked(flags, n):
    """Each parent admits either the entire child or none of it."""
    if _uniform(flags):
        return None if flags[0] else False
    choose = itemgetter(*flags)
    return lambda v: choose((0, _sum(v, n)))


def _transfer(parent, a, op, child, b):
    """Return False for no pairs, None for all pairs, else a projection."""
    x = parent.column(a)
    y = child.column(b)
    n = len(child.rows)
    if type(x) is int:
        if type(y) is int:
            return None if _TEST[op](x, y) else False
        flags = tuple(map(_TEST[op], repeat(x), y))
        matches = sum(flags)
        if matches == 0:
            return False
        if matches == n:
            return None
        return lambda v: v * matches if type(v) is int else sum(compress(v, flags))
    if type(y) is int:
        return _masked(tuple(map(_TEST[op], x, repeat(y))), n)

    # For a child index, scatter by its actual keys and look up a parent
    # threshold. For a parent index, scatter each child at a threshold.
    by_child = n < len(x)
    if by_child:
        keys, index, ranks = child.order(b, y)
        probes = x
    else:
        keys, index, ranks = parent.order(a, x)
        probes = y
    m = len(keys)
    ordered = op not in ("==", "!=")
    reverse = op in ("<", "<=")
    if ordered:
        right = (op in ("<", ">=")) == by_child
        search = bisect_right if right else bisect_left
        cuts = tuple(map(search, repeat(keys), probes))
    else:
        cuts = tuple(map(index.get, probes, repeat(m)))

    if by_child:
        bins = ranks
        size = m
        if _uniform(cuts):
            k = cuts[0]
            if ordered and k in (0, m):
                return None if (k == 0) == reverse else False
            if not ordered and k == m:
                return None if op == "!=" else False
            gather = itemgetter(m - k if reverse else k)
        elif reverse:
            gather = itemgetter(*map(sub, repeat(m), cuts))
        else:
            gather = itemgetter(*cuts)
    else:
        bins = cuts
        size = m + 1
        if ranks is None:
            ranks = range(m)
        if _uniform(bins):
            test = (lt if reverse else ge) if ordered else _TEST[op]
            return _masked(tuple(map(test, ranks, repeat(bins[0]))), n)
        if reverse:
            gather = itemgetter(*map(sub, repeat(m), ranks))
        elif ordered:
            gather = itemgetter(*map(add, ranks, repeat(1)))
        else:
            gather = itemgetter(*ranks)

    def project(values):
        if bins is None:
            sums = [values] * size if type(values) is int else list(values)
        else:
            sums = [0] * size
            if type(values) is int:
                for idx in bins:
                    sums[idx] += values
            else:
                for idx, value in zip(bins, values):
                    sums[idx] += value
        if ordered:
            if reverse:
                sums.reverse()
            return gather(tuple(accumulate(sums, initial=0)))
        if by_child:
            sums.append(0)
        if op == "!=":
            return gather(tuple(map(sub, repeat(sum(sums)), sums)))
        return gather(sums)

    return project


def _groups(terms, mask):
    """Combine local products that multiply proportional outside expressions."""
    uses = {}
    for code, c in terms.items():
        local = code & mask
        uses.setdefault(local, []).append((code ^ local, c))
    if len(uses) == 1:
        local, rest = uses.popitem()
        yield [(local, 1)], rest
        return

    # Normalize by the signed gcd so integer multiples share a projection.
    shared = {}
    for local, rest in uses.items():
        if len(rest) == 1:
            key, scale = rest[0]
            shape = ((key, 1),)
        else:
            rest.sort()
            scale = gcd(*(c for _, c in rest))
            if rest[0][1] < 0:
                scale = -scale
            shape = tuple((k, c // scale) for k, c in rest)
        shared.setdefault(shape, []).append((local, scale))

    for shape, parts in shared.items():
        if len(parts) == 1:
            key, scale = parts[0]
            parts = [(key, 1)]
        else:
            scale = gcd(*(c for _, c in parts))
            if parts[0][1] < 0:
                scale = -scale
            if scale != 1:
                parts = [(k, c // scale) for k, c in parts]
        if scale != 1:
            shape = [(k, c * scale) for k, c in shape]
        yield parts, shape


def _independent(node, terms):
    """An unfiltered child can be summed straight into outside coefficients."""
    size = len(node.rows)
    mask = node.mask
    if node.single:
        code, c = next(iter(terms.items()))
        value = _sum(node.product(code), size)
        return {code & ~mask: c * value} if value else {}

    totals = {}
    result = {}
    for code, c in terms.items():
        local = code & mask
        value = totals.get(local)
        if value is None:
            value = totals[local] = _sum(node.product(local), size)
        if value:
            outer = code ^ local
            result[outer] = result.get(outer, 0) + c * value
    return {k: c for k, c in result.items() if c}


def _conditional(node, terms, parent, project):
    # Zero in a retired field slot represents a factor of one. If a term
    # omits the child, local product one is projected like any other value.
    # Its sum is the conditional count, which may need a nonzero slot.
    if node.single:
        code, c = next(iter(terms.items()))
        outer = code & ~node.mask
        v = project(node.product(code))
        if type(v) is not int and _uniform(v):
            v = v[0]
        if type(v) is int:
            return {outer: c * v} if v else {}
        parent.mask |= _MASK << node.shift
        parent.children.append((node.shift, (1, v)))
        return {outer | (1 << node.shift): c}

    sums = [1]
    result = {}
    for parts, outside in _groups(terms, node.mask):
        v = project(node.combine(parts))
        if type(v) is not int and _uniform(v):
            v = v[0]
        if type(v) is int:
            if not v:
                continue
            for key, c in outside:
                result[key] = result.get(key, 0) + c * v
        else:
            tag = len(sums) << node.shift
            sums.append(v)
            for key, c in outside:
                result[key | tag] = c

    if len(sums) > 1:
        parent.mask |= _MASK << node.shift
        parent.children.append((node.shift, sums))
    return {k: c for k, c in result.items() if c}


def _hash_pair(left, keys, right, probes, op, terms):
    """For one final product, stream the longer side without a rank index."""
    if len(keys) > len(probes):
        left, right, keys, probes = right, left, probes, keys
    code, c = next(iter(terms.items()))
    weights = left.product(code)
    if type(weights) is int:
        c *= weights
        totals = Counter(keys)
    else:
        totals = {}
        get = totals.get
        for key, v in zip(keys, weights):
            totals[key] = get(key, 0) + v
    matches = map(totals.get, probes, repeat(0))
    if op == "!=":
        matches = map(sub, repeat(sum(totals.values())), matches)
    return c * _dot(matches, right.product(code), len(probes))


def _finish(root, child, terms, project):
    """Consume each last projection immediately, with no new child slots."""
    n = len(root.rows)
    if child.single:
        code, c = next(iter(terms.items()))
        values = project(child.product(code))
        if type(values) is int and not values:
            return 0
        return c * _dot(values, root.product(code), n)

    total = 0
    for parts, outside in _groups(terms, child.mask):
        values = project(child.combine(parts))
        if type(values) is int and not values:
            continue
        if len(outside) == 1:
            code, c = outside[0]
            total += c * _dot(values, root.product(code), n)
        else:
            total += _dot(values, root.combine(outside), n)
    return total


def _scalar(tables, expr):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return tables[a][0][b]
    x = _scalar(tables, a)
    y = _scalar(tables, b)
    return x * y if op == "*" else x + y if op == "+" else x - y


def solve(tables, edges, expr):
    """Return one exact integer without constructing a grouped report."""
    if not all(tables) or expr == 0:
        return 0
    if (type(expr) is int or expr[0] == "col") and all(e[2] == "*" for e in edges):
        if type(expr) is int:
            return expr * prod(map(len, tables))
        _, i, k = expr
        copies = prod(len(rows) for j, rows in enumerate(tables) if j != i)
        return copies * sum(map(itemgetter(k), tables[i]))
    if all(len(t) == 1 for t in tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not _TEST[op](tables[p][0][a], tables[i][0][b]):
                return 0
        return _scalar(tables, expr)
    nodes = [_Table(i, rows) for i, rows in enumerate(tables)]
    terms = _expand(expr, nodes, edges)
    if not terms:
        return 0

    for i, (p, a, op, b) in enumerate(edges, 1):
        if op in ("<", ">", "<=", ">="):
            if len(tables[i]) < len(tables[p]):
                nodes[i].ordered |= 1 << b
            else:
                nodes[p].ordered |= 1 << a

    for i in range(len(tables) - 1, 0, -1):
        p, a, op, b = edges[i - 1]
        parent = nodes[p]
        node = nodes.pop()
        node.single = len(terms) == 1
        if i == 1:
            parent.single = node.single
            if node.single and op in ("==", "!="):
                x, y = parent.column(a), node.column(b)
                if type(x) is not int and type(y) is not int:
                    return _hash_pair(parent, x, node, y, op, terms)
        project = None if op == "*" else _transfer(parent, a, op, node, b)
        if project is False:
            return 0
        if project is None:
            terms = _independent(node, terms)
        elif i == 1:
            return _finish(parent, node, terms, project)
        else:
            terms = _conditional(node, terms, parent, project)
        if not terms:
            return 0
        del node, project

    root = nodes[0]
    root.single = len(terms) == 1
    result = 0
    for code, c in terms.items():
        result += c * _sum(root.product(code), len(root.rows))
    return result
