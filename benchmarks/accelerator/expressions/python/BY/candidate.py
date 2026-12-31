"""Tree aggregation with shared threshold orders and subtree projections."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, repeat
from operator import add, eq, ge, itemgetter, lt, mul, ne, neg, sub


# Six bits per field suffice for a formula with at most 48 leaves.
_MASK = (1 << 24) - 1


def _polynomial(expr, fields):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        source, column = fields[a][b]
        signature, coefficient = source.symbol(column)
        return {signature: coefficient} if coefficient else {}
    left = _polynomial(a, fields)
    if op == "*" and not left:
        return {}
    right = _polynomial(b, fields)
    if op == "*":
        out = {}
        for x, v in left.items():
            for y, w in right.items():
                key = x + y
                out[key] = out.get(key, 0) + v * w
        return {key: c for key, c in out.items() if c}
    sign = 1 if op == "+" else -1
    for key, c in right.items():
        total = left.get(key, 0) + sign * c
        if total:
            left[key] = total
        else:
            left.pop(key, None)
    return left


# A scalar represents one identical value at every row of the current table.
def _scale(v, k):
    if not k:
        return 0
    if k == 1:
        return v
    if type(v) is int:
        return k * v
    if k == -1:
        return tuple(map(neg, v))
    return tuple(map(mul, v, repeat(k)))


def _times(a, b):
    if type(a) is int:
        return _scale(b, a)
    if type(b) is int:
        return _scale(a, b)
    return tuple(map(mul, a, b))


def _plus(a, b, coefficient):
    if type(a) is int:
        if not a:
            return _scale(b, coefficient)
        if type(b) is int:
            return a + coefficient * b
        a = repeat(a)
    if type(b) is int:
        if not b:
            return a
        b = repeat(b)
    if coefficient == 1:
        return tuple(map(add, a, b))
    if coefficient == -1:
        return tuple(map(sub, a, b))
    return tuple(map(add, a, map(mul, b, repeat(coefficient))))


def _total(values, n):
    return n * values if type(values) is int else sum(values)


class _Order:
    """One rank per distinct parent key, shared by sibling comparisons."""

    def __init__(self, column, ordered):
        keys = sorted(set(column)) if ordered else tuple(dict.fromkeys(column))
        self.keys = keys
        self.positions = dict(zip(keys, range(len(keys))))
        self.ranks = tuple(map(self.positions.__getitem__, column))
        self.forward = None
        self.backward = None

    def gather(self, reverse):
        if len(self.keys) == 1:
            return itemgetter(0)
        if reverse:
            if self.backward is None:
                last = len(self.keys) - 1
                self.backward = itemgetter(*(last - r for r in self.ranks))
            return self.backward
        if self.forward is None:
            self.forward = itemgetter(*self.ranks)
        return self.forward


def _transfer(op, order, keys):
    # Each child is scattered once into the slot where its contribution
    # starts. Slot m is outside the ranks returned to the parent.
    m = len(order.keys)
    ordered = op != "==" and op != "!="
    reverse = op == "<" or op == "<="
    if ordered:
        search = bisect_left if op in (">=", "<") else bisect_right
        bins = tuple(map(search, repeat(order.keys), keys))
    else:
        bins = tuple(map(order.positions.get, keys, repeat(m)))
    # With one effective cut every child passes the same parent filter.
    # A mixed filter can simply gather from (zero, total) on every call.
    if bins[0] == bins[-1] and bins.count(bins[0]) == len(bins):
        k = bins[0]
        if ordered and k in (0, m):
            full = k == m if reverse else k == 0
        elif not ordered and (k == m or m == 1):
            full = k == m if op == "!=" else k != m
        else:
            full = None
        if full is not None:
            if not full:
                return lambda values: 0
            return lambda values, n=len(keys): _total(values, n)
        if ordered:
            keep = lt if reverse else ge
        else:
            keep = eq if op == "==" else ne
        choose = itemgetter(*map(keep, order.ranks, repeat(k)))
        return lambda values, n=len(keys): choose((0, _total(values, n)))
    gather = order.gather(reverse)

    def project(values):
        sums = [0] * (m + 1)
        if type(values) is int:
            for idx in bins:
                sums[idx] += values
        else:
            for idx, value in zip(bins, values):
                sums[idx] += value
        if ordered:
            if reverse:
                sums.reverse()
            return gather(tuple(accumulate(sums)))
        if op == "!=":
            return gather(tuple(map(sub, repeat(sum(sums)), sums)))
        return gather(sums)

    return project


class _Source:
    def __init__(self, index, rows):
        self.rows = rows
        self.shift = index * 24
        self.scope = _MASK << self.shift
        self.children = []
        self.columns = {}
        self.symbols = {}
        self.orders = {}
        self.ordered = set()
        self.transfer = None
        self.count = 1
        self.reuse = {}
        self.saved = {}
        self.count_factors = {}
        self.last_key = 0
        self.last_value = 1

    def column(self, k):
        column = self.columns.get(k)
        if column is None:
            column = tuple(map(itemgetter(k), self.rows))
            self.columns[k] = column
        return column

    def symbol(self, k):
        result = self.symbols.get(k)
        if result is None:
            first = self.rows[0][k]
            n = len(self.rows)
            # A sample can reject constancy. Only full equality accepts it.
            if n == 1 or (first == self.rows[-1][k] == self.rows[n // 2][k]
                          and self.column(k).count(first) == n):
                result = (0, first)
            else:
                result = (1 << (self.shift + 6 * k), 1)
            self.symbols[k] = result
        return result

    def order(self, k):
        result = self.orders.get(k)
        if result is None:
            result = _Order(self.column(k), k in self.ordered)
            self.orders[k] = result
        return result

    def local(self, code):
        if not code:
            return 1
        if code == self.last_key:
            return self.last_value
        remaining = code
        value = 1
        while remaining:
            k = ((remaining & -remaining).bit_length() - 1) // 6
            power = (remaining >> (6 * k)) & 63
            column = self.column(k)
            if power == 2:
                column = tuple(map(mul, column, column))
            elif power > 2:
                column = tuple(map(pow, column, repeat(power)))
            value = _times(value, column)
            remaining -= power << (6 * k)
        self.last_key, self.last_value = code, value
        return value

    def combine(self, code):
        value = self.local((code >> self.shift) & _MASK)
        missing = 0
        for i, child in enumerate(self.children):
            part = code & child.scope
            if part:
                value = _times(value, child.message(part))
            else:
                missing |= 1 << i
        if missing:
            # A term that omits a branch still has one contribution per
            # matching choice there. Share products of the same omissions.
            factor = self.count_factors.get(missing)
            if factor is None:
                factor = 1
                for i, child in enumerate(self.children):
                    if (missing >> i) & 1:
                        factor = _times(factor, child.count)
                self.count_factors[missing] = factor
            value = _times(value, factor)
        return value

    def message(self, code):
        if code in self.saved:
            self.reuse[code] -= 1
            if not self.reuse[code]:
                return self.saved.pop(code)
            return self.saved[code]
        value = self.transfer(self.combine(code))
        if code in self.reuse:
            self.saved[code] = value
        return value


def _plan_reuse(nodes, edges, terms):
    # A parent evaluates each distinct restriction once. Only its distinct
    # restrictions generate calls to a child, even when root terms repeat.
    active = [terms]
    for i, (p, _, _, _) in enumerate(edges, 1):
        node = nodes[i]
        uses = {}
        for term in active[p]:
            part = term & node.scope
            if part:
                uses[part] = uses.get(part, 0) + 1
        active.append(uses)
        node.reuse = {key: n - 1 for key, n in uses.items() if n > 1}


def _report(root, group, totals):
    counts = root.count
    keys = root.column(group)
    n = len(keys)
    if keys[0] == keys[-1] and keys.count(keys[0]) == n:
        return ((keys[0], _total(counts, n), _total(totals, n)),)
    if type(counts) is int:
        counts = repeat(counts)
    if type(totals) is int:
        totals = repeat(totals)
    if group in root.ordered:
        order = root.orders[group]
        numbers = [0] * len(order.keys)
        sums = [0] * len(order.keys)
        for rank, count, value in zip(order.ranks, counts, totals):
            if count:
                numbers[rank] += count
                sums[rank] += value
        return tuple((k, c, v) for k, c, v in zip(order.keys, numbers, sums) if c)
    groups = {}
    get = groups.get
    for key, count, value in zip(keys, counts, totals):
        if count:
            entry = get(key)
            if entry is None:
                groups[key] = [count, value]
            else:
                entry[0] += count
                entry[1] += value
    return tuple((k, v[0], v[1]) for k, v in sorted(groups.items()))


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    nodes = [_Source(i, rows) for i, rows in enumerate(tables)]
    fields = [[(node, k) for k in range(4)] for node in nodes]
    for i, (p, a, op, b) in enumerate(edges, 1):
        nodes[p].children.append(nodes[i])
        if op == "==" and len(tables[i]) != 1:
            # Every successful choice has identical values at the two ends.
            fields[i][b] = fields[p][a]
        if op in ("<", "<=", ">", ">="):
            nodes[p].ordered.add(a)

    # Build the comparison plans bottom up and run the counting term first.
    for i in range(len(nodes) - 1, -1, -1):
        node = nodes[i]
        count = node.combine(0)
        if i:
            p, a, op, b = edges[i - 1]
            if op == "*":
                n = len(node.rows)
                node.transfer = lambda v, size=n: _total(v, size)
            else:
                node.transfer = _transfer(op, nodes[p].order(a), node.column(b))
            count = node.transfer(count)
            nodes[p].scope |= node.scope
        if type(count) is not int:
            if count[0] == count[-1] and count.count(count[0]) == len(count):
                count = count[0]
        if type(count) is int and not count:
            return ()
        node.count = count

    terms = _polynomial(expr, fields)
    root = nodes[0]
    total = _scale(root.count, terms.pop(0, 0))
    if len(terms) > 1:
        _plan_reuse(nodes, edges, terms)
    for term, coefficient in terms.items():
        total = _plus(total, root.combine(term), coefficient)
    return _report(root, group, total)
