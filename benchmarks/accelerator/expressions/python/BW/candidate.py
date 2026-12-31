"""Group exact expression sums over a tree of row choices."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, repeat
from operator import add, itemgetter, mul, neg, sub


# Each table gets four exponent bytes and up to seven child selector bytes.
# A product has at most 48 leaves. Addition of exponent codes cannot carry.
_BITS = 96
_FIELDS = (1 << 32) - 1


def _expand(expr):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        return {1 << (_BITS * a + 8 * b): 1}
    if op == "-" and a == b:
        return {}
    left = _expand(a)
    if op == "*" and not left:
        return left
    right = _expand(b)
    if op == "*":
        result = {}
        for x, u in left.items():
            for y, v in right.items():
                key = x + y
                result[key] = result.get(key, 0) + u * v
        return {key: value for key, value in result.items() if value}
    sign = 1 if op == "+" else -1
    for key, v in right.items():
        weight = left.get(key, 0) + sign * v
        if weight:
            left[key] = weight
        else:
            left.pop(key, None)
    return left


# An int denotes one value shared by every row. Other columns are lists.
def _times(x, y):
    if type(x) is int:
        if type(y) is int:
            return x * y
        if x == 1:
            return y
        if not x:
            return 0
        if x == -1:
            return list(map(neg, y))
        return list(map(mul, repeat(x), y))
    if type(y) is int:
        return _times(y, x)
    return list(map(mul, x, y))


def _field(rows, code):
    a, b, c, d = code.to_bytes(4, "little")
    degree = a + b + c + d
    if degree == 1:
        return list(map(itemgetter((code.bit_length() - 1) // 8), rows))
    if degree <= 3:
        fields = (0,) * a + (1,) * b + (2,) * c + (3,) * d
        if degree == 2:
            i, j = fields
            return [row[i] * row[j] for row in rows]
        i, j, k = fields
        return [row[i] * row[j] * row[k] for row in rows]
    return [x**a * y**b * z**c * w**d for x, y, z, w in rows]


def _bucket(values, bins, size):
    sums = [0] * size
    for i, value in zip(bins, values):
        sums[i] += value
    return sums


def _coalesce(tables, edges, group):
    """Find internal nodes whose incoming and outgoing keys all coincide."""
    output = [group] + [edge[3] for edge in edges]
    aligned = [False] * len(tables)
    for parent, a, op, _ in edges:
        if op != "*":
            if a != output[parent]:
                aligned[parent] = None
            elif aligned[parent] is False:
                aligned[parent] = True

    views = list(tables)
    folded = [None] * len(tables)
    for i, eligible in enumerate(aligned):
        if not eligible:
            continue
        rows, col = tables[i], output[i]
        distinct = {row[col]: row for row in rows}
        if len(distinct) * 2 > len(rows):
            continue
        # Representatives are used only for comparisons and final labels.
        # All local arithmetic still uses every original physical row.
        views[i] = tuple(distinct.values())
        index = {key: j for j, key in enumerate(distinct)}
        bins = [index[row[col]] for row in rows]
        counts = [0] * len(distinct)
        for j in bins:
            counts[j] += 1
        folded[i] = (rows, bins, counts)
    return views, folded


class _Node:
    """Multiply child columns and row fields before summing over rows."""

    __slots__ = ("rows", "children", "fields", "branches", "fold")

    def __init__(self, rows, children, fold):
        self.rows = rows
        self.children = children
        self.fold = fold
        self.fields = {0: 1 if fold is None else fold[2]}
        self.branches = {}

    def column(self, code):
        raw = code & _FIELDS
        value = self.fields.get(raw)
        if value is None:
            if self.fold is None:
                value = _field(self.rows, raw)
            else:
                source, bins, counts = self.fold
                value = _bucket(_field(source, raw), bins, len(counts))
            self.fields[raw] = value
        children = self.children
        if not children:
            return value
        selectors = code >> 32
        if len(children) == 1:
            # A chain needs no intermediate sibling products.
            return _times(value, children[0][selectors])
        # In a star, several local monomials can use the same child product.
        product = self.branches.get(selectors)
        if product is None:
            rest = selectors
            product = children[0][rest & 255]
            for branch in children[1:]:
                rest >>= 8
                product = _times(product, branch[rest & 255])
            self.branches[selectors] = product
        return _times(value, product)

    def linear(self, terms):
        vector = None
        constant = 0
        for code, coefficient in terms:
            value = self.column(code)
            if type(value) is int:
                constant += coefficient * value
            elif vector is None:
                vector = _times(coefficient, value)
            elif coefficient == -1:
                vector = list(map(sub, vector, value))
            else:
                vector = list(map(add, vector, _times(coefficient, value)))
        if vector is None:
            return constant
        if constant:
            return list(map(add, vector, repeat(constant)))
        return vector


class _Join:
    """Plan key buckets and one lookup per parent row, shared by all columns."""

    __slots__ = ("operation", "size", "bins", "probes", "freq")

    def __init__(self, rows, parents, a, op, b):
        self.operation = op
        keys = list(map(itemgetter(b), rows))
        if op in ("==", "!="):
            unique = dict.fromkeys(keys)
            index = {key: i for i, key in enumerate(unique)}
            self.probes = [index.get(row[a], -1) for row in parents]
            self.bins = None if len(index) == len(rows) else list(map(index.__getitem__, keys))
        else:
            unique = sorted(set(keys))
            index = {key: i for i, key in enumerate(unique)}
            self.bins = list(map(index.__getitem__, keys))
            # The left operand belongs to the parent. A strict parent >
            # uses child keys strictly below it, a parent <= the opposite.
            cut = bisect_left if op in (">", "<=") else bisect_right
            self.probes = [cut(unique, row[a]) for row in parents]
        self.size = len(index)
        first = self.probes[0]
        if self.probes.count(first) == len(self.probes):
            # Equal cut positions mean identical matching sets, even if
            # parent values differ. Equal counts alone would be insufficient.
            self.probes = first
        self.freq = None

    def project(self, values):
        if type(values) is int:
            if not values:
                return 0
            if self.freq is not None:
                return _times(values, self.freq)
            if self.bins is None:
                sums = [1] * self.size
            else:
                sums = [0] * self.size
                for i in self.bins:
                    sums[i] += 1
        elif self.bins is None:
            sums = values.copy()
        else:
            sums = _bucket(values, self.bins, self.size)

        op = self.operation
        if op == "==":
            sums.append(0)
        elif op == "!=":
            total = sum(sums)
            sums = [total - part for part in sums]
            sums.append(total)
        elif op in (">", ">="):
            sums = list(accumulate(sums, initial=0))
        else:
            sums = list(accumulate(reversed(sums), initial=0))
            sums.reverse()
        if type(self.probes) is int:
            result = sums[self.probes]
        else:
            result = list(map(sums.__getitem__, self.probes))
        if type(values) is int:
            self.freq = result
            return _times(values, result)
        return result


def _independent(node, shift, poly, join):
    """A subtree giving every parent exactly the same choices is a scalar."""
    def scalar(code):
        if join is None and not node.children and node.fold is None:
            if not code:
                return len(node.rows)
            if code in (1, 256, 65536, 16777216):
                return sum(map(itemgetter((code.bit_length() - 1) // 8), node.rows))
            return sum(_field(node.rows, code))
        column = node.column(code)
        if join is not None:
            return join.project(column)
        return column * len(node.rows) if type(column) is int else sum(column)

    count = scalar(0)
    if not count:
        return {}, None, 0
    totals = {0: count}
    out = {}
    for code, coefficient in poly.items():
        local = code >> shift
        rest = code ^ (local << shift)
        value = totals.get(local)
        if value is None:
            value = scalar(local)
            totals[local] = value
        out[rest] = out.get(rest, 0) + coefficient * value
    # Counts are restored at the root. Every nonzero weighted term already
    # includes its own scalar contribution, even when the local code is zero.
    return {k: v for k, v in out.items() if v}, None, count


def _contract(node, shift, poly, parent_rows, edge, slot):
    parent, a, op, b = edge
    if op == "*":
        return _independent(node, shift, poly, None)
    join = _Join(node.rows, parent_rows, a, op, b)
    if type(join.probes) is int:
        return _independent(node, shift, poly, join)

    population = join.project(node.column(0))
    if type(population) is not int and population.count(population[0]) == len(population):
        population = population[0]
    if type(population) is int and not population:
        return {}, None, 0

    # Terms with the same polynomial outside this subtree can be added
    # before the join. Only one projected column is needed for each such sum.
    groups = {}
    for code, coefficient in poly.items():
        local = code >> shift
        rest = code ^ (local << shift)
        groups.setdefault(rest, []).append((local, coefficient))

    out = {}
    vectors = [population]
    ids = {0: 0}
    offset = _BITS * parent + 32 + 8 * slot
    for rest, terms in groups.items():
        if len(terms) == 1:
            local, coefficient = terms[0]
            tag = ids.get(local)
            if tag is None:
                tag = len(vectors)
                vectors.append(join.project(node.column(local)))
                ids[local] = tag
        else:
            tag = len(vectors)
            vectors.append(join.project(node.linear(terms)))
            coefficient = 1
        out[rest | (tag << offset)] = coefficient
    return out, vectors, 1


def _group(node, group, poly, copies):
    counts = node.column(0)
    values = node.linear(poly.items())
    if type(counts) is int:
        counts = repeat(counts)
    if type(values) is int:
        values = repeat(values)
    groups = {}
    for row, count, value in zip(node.rows, counts, values):
        if count:
            label = row[group]
            n, total = groups.get(label, (0, 0))
            groups[label] = n + count, total + value
    return tuple((key, n * copies, total) for key, (n, total) in sorted(groups.items()))


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    poly = _expand(expr)
    rows, folded = _coalesce(tables, edges, group)
    pending = [[] for _ in tables]
    copies = 1
    for child in range(len(tables) - 1, 0, -1):
        edge = edges[child - 1]
        parent = edge[0]
        poly, vectors, count = _contract(
            _Node(rows[child], pending.pop(), folded[child]), _BITS * child, poly,
            rows[parent], edge, len(pending[parent]),
        )
        if not count:
            return ()
        copies *= count
        if vectors is not None:
            pending[parent].append(vectors)
    return _group(_Node(rows[0], pending[0], folded[0]), group, poly, copies)
