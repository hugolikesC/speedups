"""Scalar sums over a forest of exact comparisons and row-local expressions."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


_COMPARE = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}
_CALC = {"+": add, "-": sub, "*": mul}


def _encode(value, atoms, masks):
    if type(value) is dict:
        return value
    if type(value) is int:
        return {0: value} if value else {}
    # One digit per distinct local expression. No product has more than
    # 48 leaves, so six bits prevent carries when exponent vectors add.
    unit = atoms.get(value)
    if unit is None:
        unit = 1 << (6 * len(atoms))
        atoms[value] = unit
        masks[value[0]] |= 63 * unit
    return {unit: 1}


def _form(expr, tables, edges, atoms, masks):
    # Integers are constants, tuples are programs over one row, and only
    # expressions spanning multiple tables need a polynomial dictionary.
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        while len(tables[a]) != 1:
            if not a:
                return a, b
            parent, field, test, child_key = edges[a - 1]
            if test != "==" or b != child_key:
                return a, b
            a, b = parent, field
        return tables[a][0][b]

    x = _form(a, tables, edges, atoms, masks)
    if op == "*" and not x:
        return 0
    y = _form(b, tables, edges, atoms, masks)
    fn = _CALC[op]
    if type(x) is int and type(y) is int:
        return fn(x, y)
    if op == "*":
        if not y:
            return 0
        if x == 1:
            return y
        if y == 1:
            return x
    elif not y:
        return x
    elif op == "+" and not x:
        return y
    elif op == "-" and x == y:
        return 0

    if type(x) is not dict and type(y) is not dict:
        if type(x) is int:
            return y[0], fn, x, y
        if type(y) is int or x[0] == y[0]:
            if op == "*" and x == y:
                return x[0], pow, x, 2
            return x[0], fn, x, y

    left = _encode(x, atoms, masks)
    right = _encode(y, atoms, masks)
    if op == "*":
        result = {}
        for u, c in left.items():
            for v, d in right.items():
                code = u + v
                result[code] = result.get(code, 0) + c * d
    else:
        result = left
        for code, d in right.items():
            result[code] = fn(result.get(code, 0), d)
    return {k: c for k, c in result.items() if c}


def _local(expr, rows, columns=None):
    if type(expr) is int:
        return repeat(expr)
    if len(expr) == 2:
        if columns is not None and expr[1] in columns:
            return columns[expr[1]]
        return map(itemgetter(expr[1]), rows)
    _, fn, a, b = expr
    return map(fn, _local(a, rows, columns), _local(b, rows, columns))


def _fixed(tables, edges):
    # A singleton incident on a link can impose a filter, then separate.
    rows = list(tables)
    links = list(edges)
    for child, (parent, a, op, b) in enumerate(edges, 1):
        if op == "*":
            continue
        left, right = rows[parent], rows[child]
        if len(left) == len(right) == 1:
            if not _COMPARE[op](left[0][a], right[0][b]):
                return None
        elif len(left) == 1:
            key = left[0][a]
            test = _COMPARE[op]
            rows[child] = [r for r in right if test(key, r[b])]
            if not rows[child]:
                return None
        elif len(right) == 1:
            key = right[0][b]
            test = _COMPARE[op]
            rows[parent] = [r for r in left if test(r[a], key)]
            if not rows[parent]:
                return None
        else:
            continue
        links[child - 1] = (parent, a, "*", b)
    return rows, links


def _scale(values, factor):
    if not factor:
        return 0
    return values if factor == 1 else map(mul, repeat(factor), values)


class _Node:
    __slots__ = ("rows", "local", "mask", "children", "edge", "ready",
                 "targets", "keys", "ranks", "remaining", "cache", "columns")

    def __init__(self, rows, mask, edge):
        self.rows = rows
        self.mask = self.local = mask
        self.children = []
        self.edge = edge
        self.ready = False
        self.remaining = None
        self.columns = None

    def column(self, field):
        if self.columns is None:
            self.columns = {}
        values = self.columns.get(field)
        if values is None:
            values = tuple(map(itemgetter(field), self.rows))
            self.columns[field] = values
        return values

    def plan(self, codes):
        # Code zero requests a count only if a real term omits this subtree.
        if len(codes) == 1:
            return
        if len(codes) == 2:
            x, y = codes
            for child in self.children:
                if (x ^ y) & child.mask:
                    child.plan(codes)
                else:
                    child.remaining = {x & child.mask: 2}
                    child.cache = {}
            return
        for child in self.children:
            if not child.mask:
                child.remaining = {0: len(codes)}
                child.cache = {}
                continue
            uses = Counter(code & child.mask for code in codes)
            if len(uses) < len(codes):
                child.remaining = uses
                child.cache = {}
            child.plan(uses)

    def prepare(self, parent):
        self.ready = True
        _, a, op, b = self.edge
        targets = parent.column(a)
        first = targets[0]
        if first == targets[-1] and targets.count(first) == len(targets):
            test = _COMPARE[op]
            self.rows = [r for r in self.rows if test(first, r[b])]
            self.edge = None
            return
        if op == "==" or op == "!=":
            if op == "==" and self.children:
                # Eliminate dead rows before asking any grandchildren.
                wanted = set(targets)
                self.rows = [r for r in self.rows if r[b] in wanted]
            self.targets = targets
            self.keys = self.column(b)
            return

        # The parent is the left operand. Reverse selected suffixes so
        # both directions can use the same prefix reduction.
        field = itemgetter(b)
        bare = not self.local and not self.children
        if bare:
            # Counts are already available from the cut positions.
            keys = sorted(map(field, self.rows))
        else:
            ordered = sorted(self.rows, key=field)
            keys = tuple(map(field, ordered))
        seek = bisect_right if op in (">=", "<") else bisect_left
        ranks = tuple(map(seek, repeat(keys), targets))
        if op in ("<", "<="):
            ranks = tuple(map(sub, repeat(len(keys)), ranks))
        self.ranks = ranks
        if bare:
            if not any(ranks):
                self.rows = ()
            elif ranks[0] == len(keys) and min(ranks) == len(keys):
                self.edge = None
            return
        if op in ("<", "<="):
            ordered.reverse()
        del ordered[max(ranks):]
        self.rows = ordered
        if ranks[0] == len(ordered) and min(ranks) == len(ordered):
            self.edge = None

    def weights(self, code, atoms):
        # Child selections are independent once their common row is fixed.
        values = None
        scale = 1
        for child in self.children:
            part = child.get(code & child.mask, atoms, self)
            if type(part) is int:
                if not part:
                    return 0
                scale *= part
            else:
                values = part if values is None else map(mul, values, part)
        local = code & self.local
        while local:
            index = ((local & -local).bit_length() - 1) // 6
            shift = 6 * index
            power = (local >> shift) & 63
            part = _local(atoms[index], self.rows, self.columns)
            if power > 1:
                part = map(pow, part, repeat(power))
            values = part if values is None else map(mul, values, part)
            local -= power << shift
        return scale if values is None else _scale(values, scale)

    def scalar(self, code, atoms):
        values = self.weights(code, atoms)
        return values * len(self.rows) if type(values) is int else sum(values)

    def message(self, code, atoms, parent):
        if not self.ready:
            self.prepare(parent)
        if not self.rows:
            return 0
        if self.edge is None:
            return self.scalar(code, atoms)

        weights = self.weights(code, atoms)
        op = self.edge[2]
        if op != "==" and op != "!=":
            if type(weights) is int:
                return _scale(self.ranks, weights)
            prefix = list(accumulate(weights, initial=0))
            return map(prefix.__getitem__, self.ranks)

        if type(weights) is int:
            if not weights:
                return 0
            groups = Counter(self.keys)
            scale = weights
        else:
            groups = {}
            get = groups.get
            for key, value in zip(self.keys, weights):
                groups[key] = get(key, 0) + value
            scale = 1
        hits = map(groups.get, self.targets, repeat(0))
        if op == "!=":
            hits = map(sub, repeat(sum(groups.values())), hits)
        return _scale(hits, scale)

    def get(self, code, atoms, parent):
        if self.remaining is None:
            return self.message(code, atoms, parent)
        remaining = self.remaining[code] - 1
        self.remaining[code] = remaining
        if code in self.cache:
            return self.cache[code] if remaining else self.cache.pop(code)
        value = self.message(code, atoms, parent)
        if remaining:
            if type(value) is not int:
                value = tuple(value)
                if not any(value):
                    value = 0
            self.cache[code] = value
        return value


def _contract(root, terms, atoms):
    # Each independent component contributes one scalar per distinct local
    # projection. Remove its exponents, then merge equal residual terms.
    mask = root.mask
    values = dict.fromkeys(code & mask for code in terms)
    root.plan(values)
    for code in values:
        values[code] = root.scalar(code, atoms)
    residual = {}
    for code, coefficient in terms.items():
        projected = code & mask
        value = values[projected]
        if value:
            rest = code ^ projected
            residual[rest] = residual.get(rest, 0) + coefficient * value
    return {k: v for k, v in residual.items() if v}


def solve(tables, edges, expr):
    """Return the exact sum over all qualifying physical selections."""
    if not all(tables) or expr == 0:
        return 0
    links = edges
    if edges and any(len(rows) == 1 for rows in tables):
        peeled = _fixed(tables, edges)
        if peeled is None:
            return 0
        tables, links = peeled

    registry = {}
    masks = [0] * len(tables)
    form = _form(expr, tables, edges, registry, masks)
    if not form:
        return 0
    if type(form) is not dict and all(link[2] == "*" for link in links):
        owner = -1 if type(form) is int else form[0]
        total = form if owner < 0 else sum(_local(form, tables[owner]))
        for i, rows in enumerate(tables):
            if i != owner:
                total *= len(rows)
        return total
    terms = _encode(form, registry, masks)
    atoms = tuple(registry)

    # Wildcard edges cut the tree into independent sums. Attach the other
    # children from the bottom up, so every mask already covers descendants.
    nodes = [_Node(rows, masks[i], links[i - 1] if i else None)
             for i, rows in enumerate(tables)]
    roots = []
    scale = 1
    for i in range(len(nodes) - 1, -1, -1):
        node = nodes[i]
        if i and node.edge[2] != "*":
            parent = nodes[node.edge[0]]
            parent.children.append(node)
            parent.mask |= node.mask
        elif not node.mask and not node.children:
            scale *= len(node.rows)
        else:
            roots.append(node)
    del nodes
    if not roots:
        return scale * terms.get(0, 0)

    if len(terms) == 1:
        # No projected value can be requested twice for a single product.
        code, coefficient = next(iter(terms.items()))
        scale *= coefficient
        for root in roots:
            scale *= root.scalar(code, atoms)
            if not scale:
                return 0
        return scale

    if len(roots) > 1:
        roots.sort(key=lambda node: (bool(node.children), len(node.rows)), reverse=True)
        while len(roots) > 1:
            terms = _contract(roots.pop(), terms, atoms)
            if not terms:
                return 0
    root = roots[-1]
    root.plan(terms)
    total = 0
    for code, coefficient in terms.items():
        total += coefficient * root.scalar(code, atoms)
    return scale * total
