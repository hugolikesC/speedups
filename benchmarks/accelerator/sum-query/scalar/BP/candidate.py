"""Scalar sum of an integer expression over a tree of comparisons."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import itemgetter, mul, sub


# A monomial has at most 48 factors. Six bits per exponent avoid carries.
_LOCAL = (1 << 24) - 1
_FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}
_ZERO = ()  # No row contributes. None instead means one per row.


def _add(terms, key, amount):
    amount += terms.get(key, 0)
    if amount:
        terms[key] = amount
    else:
        terms.pop(key, None)


def _polynomial(expr):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, x, y = expr
    if op == "col":
        return {1 << (24 * x + 6 * y): 1}
    left = _polynomial(x)
    if op == "*" and not left:
        return {}
    right = _polynomial(y)
    if op == "*":
        if len(left) == len(right) == 1:
            p, a = left.popitem()
            q, b = right.popitem()
            return {p + q: a * b}
        out = {}
        for p, a in left.items():
            for q, b in right.items():
                _add(out, p + q, a * b)
        return out
    for q, b in right.items():
        _add(left, q, b if op == "+" else -b)
    return left


def _fields(rows, powers):
    """One product per physical row. Preserve correlation across columns."""
    values = None
    while powers:
        j = ((powers & -powers).bit_length() - 1) // 6
        exponent = (powers >> (6 * j)) & 63
        powers -= exponent << (6 * j)
        field = map(itemgetter(j), rows)
        if exponent > 1:
            field = map(pow, field, repeat(exponent))
        values = field if values is None else map(mul, values, field)
    return values


def _once(parents, a, op, rows, b, values):
    """One projection needs no reusable slots or parent lookup vector."""
    if values is _ZERO:
        return _ZERO
    probes = map(itemgetter(a), parents)
    keys = map(itemgetter(b), rows)
    equality = op == "==" or op == "!="
    if values is None:
        if not equality:
            # Unit weights make the cut itself a count, including ties.
            cut = bisect_left if op in (">", "<=") else bisect_right
            ranks = map(cut, repeat(sorted(keys)), probes)
            if op in ("<", "<="):
                return map(sub, repeat(len(rows)), ranks)
            return ranks
        grouped = Counter(keys)
    else:
        grouped = {}
        get = grouped.get
        for key, value in zip(keys, values):
            grouped[key] = get(key, 0) + value
        if not any(grouped.values()):
            return _ZERO
    if equality:
        hits = map(grouped.get, probes, repeat(0))
        if op == "!=":
            return map(sub, repeat(sum(grouped.values())), hits)
        return hits
    ordered = sorted(grouped)
    cut = bisect_left if op in (">", "<=") else bisect_right
    if op in ("<", "<="):
        prefix = list(accumulate(map(grouped.__getitem__, reversed(ordered)), initial=0))
        prefix.reverse()
    else:
        prefix = list(accumulate(map(grouped.__getitem__, ordered), initial=0))
    return map(prefix.__getitem__, map(cut, repeat(ordered), probes))


def _one(tables, children, i, key):
    """Stream one local monomial and every required child sum."""
    rows = tables[i]
    values = _fields(rows, (key >> (24 * i)) & _LOCAL)
    for j, a, op, b in children[i]:
        part = _once(rows, a, op, tables[j], b, _one(tables, children, j, key))
        if part is _ZERO:
            return _ZERO
        values = part if values is None else map(mul, values, part)
    return values


def _uses(keys, mask):
    counts = {}
    for key in keys:
        part = key & mask
        counts[part] = counts.get(part, 0) + 1
    return counts


def _keep(cache, key, count, values):
    if count == 1:
        return values
    vector = tuple(values)
    if not any(vector):
        vector = _ZERO
    cache[key] = [count - 1, vector]
    return vector


def _again(cache, key, entry):
    entry[0] -= 1
    if not entry[0]:
        del cache[key]
    return entry[1]


class _Join:
    """An edge shared by at least two distinct subtree projections."""

    __slots__ = ("mask", "uses", "op", "bins", "size", "picks", "order",
                 "same", "empty", "full", "node")

    def __init__(self, parents, a, op, rows, b, mask, uses):
        self.mask, self.uses, self.op = mask, uses, op
        index = {}
        self.bins = [index.setdefault(row[b], len(index)) for row in rows]
        size = self.size = len(index)
        probes = map(itemgetter(a), parents)
        if op in ("==", "!="):
            picks = tuple(map(index.get, probes, repeat(size)))
            missing, complete = size, 0 if size == 1 else -1
            if op == "!=":
                missing, complete = complete, missing
        else:
            keys = sorted(index)
            cut = bisect_left if op in (">", "<=") else bisect_right
            picks = tuple(map(cut, repeat(keys), probes))
            missing, complete = 0, size
            if op in ("<", "<="):
                keys.reverse()
                missing, complete = size, 0
            self.order = tuple(map(index.__getitem__, keys))
        self.picks = picks
        self.same = picks[0] == picks[-1] and picks.count(picks[0]) == len(picks)
        self.empty = self.same and picks[0] == missing
        self.full = self.same and picks[0] == complete

    def _lookup(self, values):
        if values is _ZERO:
            return _ZERO
        bins, size = self.bins, self.size
        if self.full:
            total = len(bins) if values is None else sum(values)
            return repeat(total, len(self.picks)) if total else _ZERO
        if values is None:
            values = repeat(1, len(bins))
        if size == len(bins):
            grouped = list(values)
        elif size == 1:
            grouped = [sum(values)]
        else:
            grouped = [0] * size
            for slot, value in zip(bins, values):
                grouped[slot] += value
        if not any(grouped):
            return _ZERO
        if self.op == "==":
            grouped.append(0)
        elif self.op == "!=":
            total = sum(grouped)
            grouped = [total - value for value in grouped]
            grouped.append(total)
        else:
            grouped = list(accumulate(map(grouped.__getitem__, self.order), initial=0))
            if self.op in ("<", "<="):
                grouped.reverse()
        if self.same:
            value = grouped[self.picks[0]]
            return repeat(value, len(self.picks)) if value else _ZERO
        return map(grouped.__getitem__, self.picks)

    def message(self, key):
        key &= self.mask
        uses = self.uses[key]
        if type(uses) is not int:
            return _again(self.uses, key, uses)
        values = self._lookup(self.node.stream(key))
        return _keep(self.uses, key, uses, values)


class _Plan:
    """Factor out all row multipliers common to every requested monomial."""

    __slots__ = ("rows", "shift", "local", "fixed", "joins")

    def __init__(self, tables, children, masks, i, keys):
        self.rows = rows = tables[i]
        self.shift = shift = 24 * i
        self.local = _uses(keys, _LOCAL << shift)
        fixed = None
        if len(self.local) == 1:
            fixed = _fields(rows, next(iter(self.local)) >> shift)
            self.local = None
        self.joins = []
        pending = []
        for j, a, op, b in children[i]:
            needs = _uses(keys, masks[j])
            if len(needs) > 1:
                pending.append((j, a, op, b, needs))
                continue
            part = _one(tables, children, j, next(iter(needs)))
            part = _once(rows, a, op, tables[j], b, part)
            if part is _ZERO:
                self.fixed = _ZERO
                return
            fixed = part if fixed is None else map(mul, fixed, part)
        if fixed is not None:
            fixed = tuple(fixed)
            if not any(fixed):
                self.fixed = _ZERO
                return
        self.fixed = fixed
        for j, a, op, b, needs in pending:
            edge = _Join(rows, a, op, tables[j], b, masks[j], needs)
            if edge.empty:
                self.fixed = _ZERO
                return
            edge.node = _Plan(tables, children, masks, j, needs)
            if edge.node.fixed is _ZERO:
                self.fixed = _ZERO
                return
            self.joins.append(edge)

    def stream(self, key):
        values = self.fixed
        if values is _ZERO:
            return _ZERO
        if self.local is not None:
            local = key & (_LOCAL << self.shift)
            if local:
                uses = self.local[local]
                if type(uses) is int:
                    part = _fields(self.rows, local >> self.shift)
                    part = _keep(self.local, local, uses, part)
                else:
                    part = _again(self.local, local, uses)
                if part is _ZERO:
                    return _ZERO
                values = part if values is None else map(mul, values, part)
        for join in self.joins:
            part = join.message(key)
            if part is _ZERO:
                return _ZERO
            values = part if values is None else map(mul, values, part)
        return values


def _orient(children, masks, i, focus):
    """Put each edge above the varying fields on the constant side."""
    while focus and not (focus & (_LOCAL << (24 * i))):
        for pos, (j, a, op, b) in enumerate(children[i]):
            if focus & masks[j] == focus:
                # All variation is below j. In the other direction the entire
                # old root side now needs only one projected monomial.
                del children[i][pos]
                children[j].append((i, b, _FLIP[op], a))
                masks[i], masks[j] = masks[i] ^ masks[j], masks[i]
                i = j
                break
        else:
            break
    return i


def _totals(tables, children, masks, i, keys):
    """Sum each distinct projection once. A missing local factor is unity."""
    if not children[i]:
        rows = tables[i]
        shift = 24 * i
        for key in keys:
            yield key, sum(_fields(rows, key >> shift)) if key else len(rows)
        return
    first = next(iter(keys))
    if len(keys) == 1:
        i = _orient(children, masks, i, first)
        yield first, sum(_one(tables, children, i, first))
        return
    varying = 0
    for key in keys:
        varying |= first ^ key
    i = _orient(children, masks, i, varying)
    plan = _Plan(tables, children, masks, i, keys)
    for key in keys:
        yield key, sum(plan.stream(key))


def solve(tables, edges, expr):
    """Return the exact scalar sum over all matching choices of physical rows."""
    if not all(tables):
        return 0
    terms = _polynomial(expr)
    if not terms:
        return 0
    children = [[] for _ in tables]
    masks = [_LOCAL << (24 * i) for i in range(len(tables))]
    roots = [0]
    for i in range(len(tables) - 1, 0, -1):
        p, a, op, b = edges[i - 1]
        if op == "*":
            roots.append(i)
        else:
            masks[p] |= masks[i]
            children[p].append((i, a, op, b))

    # Eliminate smaller independent components first. Removing their powers
    # may leave fewer distinct terms for the more expensive components.
    if len(roots) > 1:
        roots.sort(key=lambda j: (masks[j].bit_count(), len(tables[j])), reverse=True)
    while roots:
        if len(terms) == 1:
            key, result = terms.popitem()
            for i in reversed(roots):
                if children[i]:
                    i = _orient(children, masks, i, key & masks[i])
                values = _one(tables, children, i, key)
                result *= len(tables[i]) if values is None else sum(values)
                if not result:
                    return 0
            return result
        i = roots.pop()
        if not roots:
            return sum(terms[k] * v for k, v in _totals(tables, children, masks, i, terms))
        mask = masks[i]
        needed = {key & mask for key in terms}
        totals = dict(_totals(tables, children, masks, i, needed))
        reduced = {}
        for key, coefficient in terms.items():
            part = key & mask
            value = totals[part]
            if value:
                _add(reduced, key ^ part, coefficient * value)
        if not reduced:
            return 0
        terms = reduced
