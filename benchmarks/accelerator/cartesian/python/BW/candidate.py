"""Exact integer sums over independent tables, without projecting row buffers."""

from math import prod
from operator import itemgetter


def _scope(expr):
    # Each table owns a 32-bit lane, with one byte per column exponent.
    if type(expr) is int:
        return 0
    op, a, b = expr
    if op == "col":
        return 0xffffffff << (32 * a)
    return _scope(a) | _scope(b)


def _expand(expr):
    # At most 64 leaves contribute to a product, so adding exponent codes
    # cannot carry from one byte into the next.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        return {1 << (32 * a + 8 * b): 1}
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
        return result
    sign = 1 if op == "+" else -1
    for key, value in right.items():
        weight = left.get(key, 0) + sign * value
        if weight:
            left[key] = weight
        else:
            left.pop(key, None)
    return left


def _moment(rows, powers):
    # Decode once per distinct local product. No projected columns or
    # per-row tuples are constructed.
    a = powers & 255
    b = powers >> 8 & 255
    c = powers >> 16 & 255
    d = powers >> 24
    degree = a + b + c + d
    if degree == 1:
        return sum(map(itemgetter((powers.bit_length() - 1) >> 3), rows))
    if degree <= 3:
        indices = (0,) * a + (1,) * b + (2,) * c + (3,) * d
        total = 0
        if degree == 2:
            i, j = indices
            for row in rows:
                total += row[i] * row[j]
        else:
            i, j, k = indices
            for row in rows:
                total += row[i] * row[j] * row[k]
        return total

    used = tuple((i, n) for i, n in enumerate((a, b, c, d)) if n)
    if len(used) == 1:
        (i, n), = used
        return sum(row[i] ** n for row in rows)
    if len(used) == 2:
        (i, m), (j, n) = used
        return sum(row[i] ** m * row[j] ** n for row in rows)
    if len(used) == 3:
        (i, m), (j, n), (k, p) = used
        return sum(row[i] ** m * row[j] ** n * row[k] ** p for row in rows)
    return sum(x ** a * y ** b * z ** c * w ** d for x, y, z, w in rows)


class _Batch:
    __slots__ = ("tables", "sizes", "moments")

    def __init__(self, tables):
        self.tables = tables
        self.sizes = {0: 1}
        self.moments = tuple({} for _ in tables)

    def copies(self, mask):
        value = self.sizes.get(mask)
        if value is None:
            i = (mask.bit_length() - 1) >> 5
            value = len(self.tables[i]) * self.copies(mask ^ (0xffffffff << (32 * i)))
            self.sizes[mask] = value
        return value

    def term(self, code, weight, scope):
        # Consume one occupied table at a time. Tables left in scope after
        # the last field contribute only the number of available rows.
        while code:
            i = (code.bit_length() - 1) >> 5
            shift = 32 * i
            powers = code >> shift
            cache = self.moments[i]
            subtotal = cache.get(powers)
            if subtotal is None:
                subtotal = _moment(self.tables[i], powers)
                cache[powers] = subtotal
            if not subtotal:
                return 0
            weight *= subtotal
            scope ^= 0xffffffff << shift
            code ^= powers << shift
        return weight * self.copies(scope)

    def evaluate(self, expr, scope):
        """Sum expr over exactly the tables marked in scope."""
        if type(expr) is int:
            return expr * self.copies(scope)
        op, a, b = expr
        if op == "col":
            return self.term(1 << (32 * a + 8 * b), 1, scope)
        if op == "+":
            return self.evaluate(a, scope) + self.evaluate(b, scope)
        if op == "-":
            return 0 if a == b else self.evaluate(a, scope) - self.evaluate(b, scope)

        # Flatten multiplication. Columns go straight into one monomial.
        # Group additive factors by overlap of the tables they read.
        stack = [a, b]
        groups = {}
        code = 0
        scalar = 1
        while stack:
            factor = stack.pop()
            if type(factor) is int:
                scalar *= factor
                if not scalar:
                    return 0
                continue
            kind, left, right = factor
            if kind == "*":
                stack.append(left)
                stack.append(right)
            elif kind == "col":
                code += 1 << (32 * left + 8 * right)
            else:
                mask = _scope(factor)
                if not mask:
                    scalar *= self.evaluate(factor, 0)
                    if not scalar:
                        return 0
                    continue
                # Existing groups are pairwise disjoint. One pass therefore
                # finds every group connected by this new factor.
                for seen in tuple(groups):
                    if mask & seen:
                        factor = ("*", groups.pop(seen), factor)
                        mask |= seen
                groups[mask] = factor

        for mask, factor in groups.items():
            local = code & mask
            scope ^= mask
            code ^= local
            if not local and factor[0] != "*":
                scalar *= self.evaluate(factor, mask)
            else:
                subtotal = 0
                for key, coefficient in _expand(factor).items():
                    if coefficient:
                        subtotal += self.term(key + local, coefficient, mask)
                scalar *= subtotal
            if not scalar:
                return 0
        return self.term(code, scalar, scope)


def _only_choice(tables, expr):
    # When there is only one possible choice no grouping or cache is needed.
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return tables[a][0][b]
    x = _only_choice(tables, a)
    y = _only_choice(tables, b)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def solve(tables, expr):
    if not all(tables):
        return 0
    if type(expr) is int:
        return expr * prod(map(len, tables))
    if len(tables[0]) == 1 and all(len(rows) == 1 for rows in tables):
        return _only_choice(tables, expr)
    if expr[0] == "col":
        _, i, k = expr
        copies = prod(map(len, tables)) // len(tables[i])
        return sum(map(itemgetter(k), tables[i])) * copies
    batch = _Batch(tables)
    return batch.evaluate(expr, (1 << (32 * len(tables))) - 1)
