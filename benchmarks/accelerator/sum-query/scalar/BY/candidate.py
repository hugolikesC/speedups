"""Exact scalar sums of integer expressions over a tree of joins."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, compress, repeat
from operator import attrgetter, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


_TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}
_LOCAL = (1 << 24) - 1


def _expand(expr, tables, edges):
    # A binary tree with at most 95 nodes has at most 48 leaves. Six bits
    # hold each exponent, so integer addition multiplies packed monomials.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, x, y = expr
    if op == "col":
        while True:
            if len(tables[x]) == 1:
                value = tables[x][0][y]
                return {0: value} if value else {}
            if not x:
                break
            parent, col, relation, key = edges[x - 1]
            if relation != "==" or y != key:
                break
            x, y = parent, col
        return {1 << (24 * x + 6 * y): 1}

    left = _expand(x, tables, edges)
    if not left and op == "*":
        return {}
    right = _expand(y, tables, edges)
    if op == "*":
        result = {}
        for a, c in left.items():
            for b, d in right.items():
                code = a + b
                value = result.get(code, 0) + c * d
                if value:
                    result[code] = value
                else:
                    del result[code]
        return result
    for code, value in right.items():
        value = left.get(code, 0) + (value if op == "+" else -value)
        if value:
            left[code] = value
        else:
            del left[code]
    return left


def _fix_children(tables, edges):
    # Once a child is fixed, it only filters its parent. Work upwards so
    # that a newly fixed parent can in turn restrict the row above it.
    for i in range(len(tables) - 1, 0, -1):
        p, a, op, b = edges[i - 1]
        if op == "*" or len(tables[i]) != 1:
            continue
        if type(tables) is tuple:
            tables = list(tables)
        rows = tables[p]
        key = tables[i][0][b]
        if len(rows) == 1:
            if not _TEST[op](rows[0][a], key):
                return None
        else:
            keep = map(_TEST[op], map(itemgetter(a), rows), repeat(key))
            tables[p] = tuple(compress(rows, keep))
            if not tables[p]:
                return None
    return tables


class _Node:
    __slots__ = ("rows", "shift", "mask", "children", "columns", "op", "targets",
                 "key", "cuts", "uses", "cache", "work")

    def __init__(self, rows, i):
        self.rows = rows
        self.shift = 24 * i
        self.mask = _LOCAL << self.shift
        self.children = []
        self.columns = {}
        self.uses = None

    def column(self, field):
        values = self.columns.get(field)
        if values is None:
            values = tuple(map(itemgetter(field), self.rows))
            self.columns[field] = values
        return values

    def connect(self, parent, a, op, b, counts_only):
        # Return false when this edge has become an independent choice.
        targets = parent.column(a)
        first = targets[0]
        if first == targets[-1] and targets.count(first) == len(targets):
            keep = map(_TEST[op], repeat(first), map(itemgetter(b), self.rows))
            self.rows = tuple(compress(self.rows, keep))
            return False

        self.op = op
        if op == "==" or op == "!=":
            self.targets = targets
            self.key = b
            return True

        # Each ordered comparison picks a prefix, reversing the row order
        # for suffixes. A leaf needed only for multiplicity needs just keys.
        field = itemgetter(b)
        if counts_only:
            keys = sorted(map(field, self.rows))
        else:
            self.rows = sorted(self.rows, key=field)
            keys = tuple(map(field, self.rows))
        seek = bisect_right if op in (">=", "<") else bisect_left
        cuts = tuple(map(seek, repeat(keys), targets))
        if op in ("<", "<="):
            cuts = tuple(map(sub, repeat(len(keys)), cuts))
            if not counts_only:
                self.rows.reverse()
        if cuts[0] == cuts[-1] and cuts.count(cuts[0]) == len(cuts):
            # Only the length matters when the leaf carries no fields.
            self.rows = self.rows[:cuts[0]]
            return False
        if not counts_only:
            del self.rows[max(cuts):]
        self.cuts = cuts
        return True

    def plan(self, codes):
        # A cached projection is evaluated once, so its children see
        # one request per distinct projection, not one per global term.
        if len(codes) != 2 or not ((codes[0] ^ codes[1]) & self.mask):
            uses = {}
            for code in codes:
                key = code & self.mask
                uses[key] = uses.get(key, 0) + 1
            if len(uses) != len(codes):
                self.uses = uses
                self.cache = {}
                if len(uses) == 1:
                    return
                codes = tuple(uses)
        # Only multiple distinct messages need repeated scans of the key.
        if self.op in ("==", "!="):
            self.column(self.key)
        for child in self.children:
            child.plan(codes)

    def weights(self, code):
        # An int stands for the all-ones stream, None for all zeroes.
        values = None
        for child in self.children:
            part = child.message(code & child.mask)
            if part is None:
                return None
            values = part if values is None else map(mul, values, part)
        local = (code >> self.shift) & _LOCAL
        while local:
            field = ((local & -local).bit_length() - 1) // 6
            shift = 6 * field
            power = (local >> shift) & 63
            local -= power << shift
            part = self.columns.get(field)
            if part is None:
                part = map(itemgetter(field), self.rows)
            if power != 1:
                part = map(pow, part, repeat(power))
            values = part if values is None else map(mul, values, part)
        return 1 if values is None else values

    def scalar(self, code):
        values = self.weights(code)
        if values is None:
            return 0
        return len(self.rows) if type(values) is int else sum(values)

    def summarize(self, code):
        values = self.weights(code)
        if values is None:
            return None
        if self.op != "==" and self.op != "!=":
            if type(values) is int:
                return self.cuts
            prefix = list(accumulate(values, initial=0))
            return map(prefix.__getitem__, self.cuts)

        keys = self.columns.get(self.key)
        if keys is None:
            keys = map(itemgetter(self.key), self.rows)
        if type(values) is int:
            sums = Counter(keys)
        else:
            sums = {}
            get = sums.get
            for key, value in zip(keys, values):
                sums[key] = get(key, 0) + value
            if not any(sums.values()):
                return None
        if self.op == "==" and sums.keys().isdisjoint(self.targets):
            return None
        matching = map(sums.get, self.targets, repeat(0))
        if self.op == "!=":
            return map(sub, repeat(sum(sums.values())), matching)
        return matching

    def message(self, code):
        if self.uses is None:
            return self.summarize(code)
        remaining = self.uses[code] - 1
        self.uses[code] = remaining
        if code in self.cache:
            return self.cache[code] if remaining else self.cache.pop(code)
        values = self.summarize(code)
        if remaining:
            if values is not None:
                values = tuple(values)
                if not any(values):
                    values = None
            self.cache[code] = values
        return values


def _fold(root, terms):
    # Sum an independent component away. Distinct monomials can now
    # coincide on every remaining table, even cancelling completely.
    mask = root.mask
    projected = dict.fromkeys(code & mask for code in terms)
    if len(projected) > 1 and root.children:
        codes = tuple(projected)
        for child in root.children:
            child.plan(codes)
    for key in projected:
        projected[key] = root.scalar(key)

    result = {}
    for code, coefficient in terms.items():
        key = code & mask
        value = coefficient * projected[key]
        if value:
            rest = code ^ key
            value += result.get(rest, 0)
            if value:
                result[rest] = value
            else:
                del result[rest]
    return result


def _components(tables, edges):
    # No sorting or key extraction from later components is needed if an
    # earlier component cancels the polynomial. Keep the indices topological.
    first = [0]
    owners = [first]
    components = [first]
    for i, (p, _, op, _) in enumerate(edges, 1):
        if op == "*" or len(tables[i]) == 1:
            part = [i]
            components.append(part)
        else:
            part = owners[p]
            part.append(i)
        owners.append(part)
    if len(components) > 1:
        components.sort(key=lambda part: sum(len(tables[i]) for i in part))
    return components


def _connect(tables, edges, part, fields):
    first = part[0]
    root = _Node(tables[first], first)
    if len(part) == 1:
        return [root]
    nodes = {first: root}
    roots = [root]
    rest = part[1:]
    parents = {edges[i - 1][0] for i in rest}
    for i in rest:
        p, a, op, b = edges[i - 1]
        node = nodes[i] = _Node(tables[i], i)
        counts_only = i not in parents and not fields & node.mask
        if node.connect(nodes[p], a, op, b, counts_only):
            nodes[p].children.append(node)
        elif not node.rows:
            return []
        else:
            roots.append(node)

    for node in reversed(nodes.values()):
        node.work = len(node.rows)
        for child in node.children:
            node.mask |= child.mask
            node.work += child.work
    if len(roots) > 1:
        roots.sort(key=attrgetter("work"))
    return roots


def _finish(root, terms):
    if len(terms) > 1 and root.children:
        codes = tuple(terms)
        for child in root.children:
            child.plan(codes)
    total = 0
    for code, coefficient in terms.items():
        total += coefficient * root.scalar(code)
    return total


def solve(tables, edges, expr):
    """Return the exact integer sum over all matching physical selections."""
    if not all(tables) or expr == 0:
        return 0
    if not edges:
        if type(expr) is int:
            return len(tables[0]) * expr
        if expr[0] == "col":
            return sum(map(itemgetter(expr[2]), tables[0]))
    if any(len(t) == 1 for t in tables[1:]):
        tables = _fix_children(tables, edges)
        if tables is None:
            return 0
    terms = _expand(expr, tables, edges)
    if not terms:
        return 0

    scale = 1
    components = _components(tables, edges)
    for part in components:
        fields = 0
        for code in terms:
            fields |= code
        if len(part) == 1 and not fields & (_LOCAL << (24 * part[0])):
            scale *= len(tables[part[0]])
            continue
        roots = _connect(tables, edges, part, fields)
        if not roots:
            return 0
        for root in roots:
            if part is components[-1] and root is roots[-1]:
                return scale * _finish(root, terms)
            if len(terms) == 1 or not fields & root.mask:
                scale *= root.scalar(next(iter(terms)) & root.mask)
                if not scale:
                    return 0
            else:
                terms = _fold(root, terms)
                if not terms:
                    return 0
    # Only unused, independent tables remained after the final reduction.
    return scale * sum(terms.values())
