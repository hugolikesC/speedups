"""Scalar polynomial sums on a tree of integer comparisons."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, compress, repeat
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


# A 95-node expression has at most 48 leaves. Addition of packed
# exponent vectors cannot carry from one six-bit field into the next.
_BLOCK = (1 << 24) - 1
_TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}


def _point(expr, tables):
    """Evaluate the single possible selection without allocating a plan."""
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return tables[a][0][b]
    x, y = _point(a, tables), _point(b, tables)
    if op == "*":
        return x * y
    return x + y if op == "+" else x - y


def _expand(expr, tables):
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
    left = _expand(a, tables)
    if not left and op == "*":
        return {}
    if a == b:
        if op == "+":
            return {i: 2 * v for i, v in left.items()}
        right = left
    else:
        right = _expand(b, tables)
    if op == "*":
        if not right:
            return {}
        if len(left) > len(right):
            left, right = right, left
        if len(left) == 1:
            i, x = next(iter(left.items()))
            return {i + j: x * y for j, y in right.items()}
        terms = {}
        for i, x in left.items():
            for j, y in right.items():
                key = i + j
                terms[key] = terms.get(key, 0) + x * y
    else:
        terms = left
        sign = 1 if op == "+" else -1
        for j, y in right.items():
            terms[j] = terms.get(j, 0) + sign * y
    return {k: v for k, v in terms.items() if v}


def _uniform(values):
    return (values[0] == values[-1] == values[len(values) // 2]
            and values.count(values[0]) == len(values))


class _Node:
    def __init__(self, index, rows):
        self.rows = rows
        self.shift = 24 * index
        self.mask = _BLOCK << self.shift
        self.columns = [None] * 4
        self.children = []
        self.read = self.write = None
        self.cache = {}
        self.reused = 0

    def column(self, field):
        data = self.columns[field]
        if data is None:
            data = tuple(map(itemgetter(field), self.rows))
            if _uniform(data):
                data = data[0]
            self.columns[field] = data
        return data

    def restrict(self, keep):
        if not any(keep):
            return False
        if not all(keep):
            self.rows = tuple(compress(self.rows, keep))
            self.columns = [None] * 4
            for child in self.children:
                child.read = tuple(compress(child.read, keep))
        return True

    def prune(self, slots, missing):
        if 2 * slots.count(missing) < len(slots):
            return slots
        keep = slots if missing == 0 else tuple(map(ne, slots, repeat(missing)))
        return tuple(compress(slots, keep)) if self.restrict(keep) else ()

    def plan(self, codes):
        if len(codes) > 1:
            # Count one use per local field per distinct projection, even
            # if the same field occurs to a high power within that product.
            seen = 0
            for code in codes:
                local = (code >> self.shift) & _BLOCK
                while local:
                    j = (local.bit_length() - 1) // 6
                    self.reused |= seen & (1 << j)
                    seen |= 1 << j
                    local &= (1 << (6 * j)) - 1
            for child in self.children:
                child.plan_inputs(codes)

    def plan_inputs(self, codes):
        uses = {}
        for code in codes:
            subcode = code & self.mask
            uses[subcode] = uses.get(subcode, 0) + 1
        # Retain compact slot vectors, never their expansion to parent rows.
        shared = [k for k, n in uses.items() if n > 1]
        limit = 65536 // self.size
        if len(shared) > limit:
            shared = sorted(shared, key=uses.get, reverse=True)[:limit]
        self.cache = dict.fromkeys(shared)
        self.plan(uses)

    def factors(self, code):
        scale, values = 1, None
        for child in self.children:
            weight, vector = child.message(code & child.mask)
            if not weight:
                return 0, None
            scale *= weight
            if vector is not None:
                branch = map(vector.__getitem__, child.read)
                values = branch if values is None else map(mul, values, branch)

        local = (code >> self.shift) & _BLOCK
        while local:
            field = (local.bit_length() - 1) // 6
            offset = 6 * field
            power = local >> offset
            local ^= power << offset
            # Stream a field seen only once unless a join has already read it.
            if not self.reused & (1 << field) and self.columns[field] is None:
                data = map(itemgetter(field), self.rows)
                if power != 1:
                    data = map(pow, data, repeat(power))
            else:
                data = self.column(field)
                if type(data) is int:
                    if not data:
                        return 0, None
                    scale *= data ** power
                    continue
                if power == 2:
                    data = map(mul, data, data)
                elif power != 1:
                    data = map(pow, data, repeat(power))
            values = data if values is None else map(mul, values, data)
        return scale, values

    def message(self, code):
        result = self.cache.get(code)
        if result is not None:
            return result
        scale, values = self.factors(code)
        if not scale:
            result = (0, None)
        elif self.write is None and values is None and self.size == len(self.rows):
            # Distinct child equality keys, all parents in the key domain.
            result = (scale if self.mode == "==" else scale * (self.size - 1), None)
        else:
            slots = self.aggregate(values)
            if _uniform(slots):
                result = (scale * slots[0], None)
            else:
                result = (scale, slots)
        if code in self.cache:
            self.cache[code] = result
        return result

    def aggregate(self, values):
        if self.write is None:
            # Child keys are already in rank order, one physical row each.
            if type(values) is tuple and self.mode == "==" and self.size == len(values):
                return values
            sums = [1] * len(self.rows) if values is None else list(values)
            if self.size > len(sums):
                sums.append(0)
        else:
            sums = [0] * self.size
            if values is None:
                for j in self.write:
                    sums[j] += 1
            else:
                for j, value in zip(self.write, values):
                    sums[j] += value
        if self.mode == "prefix":
            return list(accumulate(sums))
        if self.mode == "!=":
            total = sum(sums)
            return [total - x for x in sums]
        return sums

    def scalar(self, code, vector=None, read=None):
        scale, values = self.factors(code)
        if not scale:
            return 0
        if vector is not None:
            branch = map(vector.__getitem__, read)
            values = branch if values is None else map(mul, values, branch)
        return scale * (len(self.rows) if values is None else sum(values))


def _ordered(child, parent, xs, ys, op):
    child_keys, parent_keys = dict.fromkeys(xs), dict.fromkeys(ys)
    ascending = op[0] == ">"
    low, high = (child_keys, parent_keys) if ascending else (parent_keys, child_keys)
    compare = lt if len(op) == 1 else le
    if compare(max(low), min(high)):
        return True
    if not compare(min(low), max(high)):
        return False

    # Rank the smaller domain. Children either write their own rank or
    # the first accepting parent rank, so every answer is one prefix.
    rank_child = len(child_keys) <= len(parent_keys)
    small, large = (child_keys, parent_keys) if rank_child else (parent_keys, child_keys)
    keys = sorted(small)
    size = len(keys)
    ordered = keys if ascending else reversed(keys)
    for j, key in enumerate(ordered, int(rank_child)):
        small[key] = j
    cut = bisect_left if (op in (">", "<=")) == rank_child else bisect_right
    if ascending:
        for key in large:
            large[key] = cut(keys, key)
    else:
        for key in large:
            large[key] = size - cut(keys, key)
    write = tuple(map(child_keys.__getitem__, xs))
    read = tuple(map(parent_keys.__getitem__, ys))
    if rank_child:
        read = parent.prune(read, 0)
    else:
        write = child.prune(write, size)
    child.write, child.read = write, read
    child.mode, child.size = "prefix", size + 1
    return bool(write and read)


def _link(child, parent, a, op, b):
    xs, ys = child.column(b), parent.column(a)
    if type(xs) is int:
        if type(ys) is int:
            return _TEST[op](ys, xs)
        return parent.restrict(tuple(map(_TEST[op], ys, repeat(xs))))
    if type(ys) is int:
        return child.restrict(tuple(map(_TEST[op], repeat(ys), xs)))
    if op not in ("==", "!="):
        return _ordered(child, parent, xs, ys, op)

    rank_child = len(xs) <= len(ys)
    small, large = (xs, ys) if rank_child else (ys, xs)
    ranks = {k: i for i, k in enumerate(dict.fromkeys(small))}
    size = len(ranks)
    other = tuple(map(ranks.get, large, repeat(size)))
    missing = other.count(size)
    if missing:
        if missing == len(other):
            return op == "!="
        if op == "==" and missing * 2 >= len(other):
            other = (parent if rank_child else child).prune(other, size)
        else:
            size += 1
    if rank_child and len(ranks) == len(xs):
        child.read = other
    else:
        own = tuple(map(ranks.__getitem__, small))
        child.write, child.read = (own, other) if rank_child else (other, own)
    child.mode, child.size = op, size
    return True


def _remove(node, terms):
    """Eliminate an independent component with only the requested moments."""
    mask = node.mask
    keys = {code & mask for code in terms}
    if len(keys) == 1:
        key = next(iter(keys))
        weight = node.scalar(key)
        if key and weight:
            terms = {code ^ key: value for code, value in terms.items()}
        return weight, terms
    node.plan(keys)
    values = {key: node.scalar(key) for key in keys}
    reduced = {}
    for code, coeff in terms.items():
        key = code & mask
        value = values[key]
        if value:
            rest = code ^ key
            reduced[rest] = reduced.get(rest, 0) + coeff * value
    return 1, {key: value for key, value in reduced.items() if value}


def _blend(branch, terms):
    """Combine a linear combination at join slots before reading parent rows."""
    if len(terms) == 1:
        code, coeff = terms[0]
        scale, slots = branch.message(code)
        return coeff * scale, slots
    offset, result = 0, None
    for code, coeff in terms:
        scale, slots = branch.message(code)
        m = coeff * scale
        if not m:
            continue
        if slots is None:
            offset += m
        elif result is None:
            result = slots if m == 1 else [m * v for v in slots]
        elif m == 1:
            result = list(map(add, result, slots))
        elif m == -1:
            result = list(map(sub, result, slots))
        else:
            result = [x + m * y for x, y in zip(result, slots)]
    if result is None:
        return offset, None
    if _uniform(result):
        return offset + result[0], None
    return 1, [x + offset for x in result] if offset else result


def _finish(root, terms):
    if len(terms) == 1:
        code, coeff = next(iter(terms.items()))
        return coeff * root.scalar(code)
    # Select one branch where several full scans can be replaced by
    # arithmetic on substantially shorter vectors of join slots.
    best, chosen = 0, None
    n = len(root.rows)
    for child in root.children:
        if 2 * child.size <= n:
            keep = root.mask ^ child.mask
            groups = {code & keep for code in terms}
            saved = (len(terms) - len(groups)) * (n - child.size)
            if saved > best:
                best, chosen = saved, child
    if chosen is None:
        root.plan(terms)
        return sum(coeff * root.scalar(code) for code, coeff in terms.items())

    root.children.remove(chosen)
    chosen.plan_inputs(terms)
    groups = {}
    for code, coeff in terms.items():
        key = code & chosen.mask
        groups.setdefault(code ^ key, []).append((key, coeff))
    root.plan(groups)
    total = 0
    for rest, part in groups.items():
        scale, vector = _blend(chosen, part)
        if scale:
            total += scale * root.scalar(rest, vector, chosen.read)
    return total


def solve(tables, edges, expr):
    if not all(tables):
        return 0
    if len(tables[0]) == 1 and all(len(t) == 1 for t in tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not _TEST[op](tables[p][0][a], tables[i][0][b]):
                return 0
        return _point(expr, tables)
    if not edges:
        if type(expr) is int:
            return expr * len(tables[0])
        if expr[0] == "col":
            return sum(map(itemgetter(expr[2]), tables[0]))
    terms = _expand(expr, tables)
    if not terms:
        return 0
    nodes = [_Node(i, table) for i, table in enumerate(tables)]
    factor = 1
    for i in range(len(nodes) - 1, 0, -1):
        p, a, op, b = edges[i - 1]
        child = nodes.pop()
        parent = nodes[p]
        if op != "*" and not _link(child, parent, a, op, b):
            return 0
        if child.read is None:
            weight, terms = _remove(child, terms)
            if not weight or not terms:
                return 0
            factor *= weight
        else:
            parent.children.append(child)
            parent.mask |= child.mask
    return factor * _finish(nodes[0], terms)
