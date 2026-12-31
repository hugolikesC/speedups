"""Exact sums by factoring independent blocks of row expressions."""

from itertools import repeat
from operator import add, itemgetter, mul, sub


def _plan(expr, tables):
    """Fold constants and attach a table bit mask to each remaining node."""
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            return tables[a][0][b]
        return op, a, b, 1 << a
    left = _plan(a, tables)
    right = _plan(b, tables)
    lm = 0 if type(left) is int else left[3]
    rm = 0 if type(right) is int else right[3]
    if not (lm | rm):
        if op == "*":
            return left * right
        return left + right if op == "+" else left - right
    if op == "*":
        if left == 0 or right == 0:
            return 0
        if left == 1 or right == 1:
            return right if left == 1 else left
    elif right == 0:
        return left
    elif op == "-" and left == right:
        return 0
    elif op == "+" and left == 0:
        return right
    return op, left, right, lm | rm


def _values(rows, node):
    """Lazy streams over the same physical rows, aligned by position."""
    if type(node) is int:
        return repeat(node, len(rows))
    op, a, b, _ = node
    if op == "col":
        return map(itemgetter(b), rows)
    fn = mul if op == "*" else add if op == "+" else sub
    return map(fn, _values(rows, a), _values(rows, b))


def _column_pair(f):
    return (
        f[0] in ("+", "-")
        and type(f[1]) is tuple and type(f[2]) is tuple
        and f[1][0] == f[2][0] == "col"
    )


def _moment(rows, factors, columns_only):
    """Sum a product of local factors, with direct loops for small products."""
    count = len(factors)
    if count == 1:
        return sum(map(itemgetter(factors[0][2]), rows))
    if count <= 4 and columns_only:
        a, b = factors[0][2], factors[1][2]
        total = 0
        if count == 2:
            for row in rows:
                total += row[a] * row[b]
        elif count == 3:
            c = factors[2][2]
            for row in rows:
                total += row[a] * row[b] * row[c]
        else:
            c, d = factors[2][2], factors[3][2]
            for row in rows:
                total += (row[a] * row[b]) * (row[c] * row[d])
        return total

    if count == 2:
        # Fuse a linear combination with its multiplier. Both use the same row.
        x, y = factors
        if x[0] == "col":
            x, y = y, x
        if _column_pair(x):
            a, b = x[1][2], x[2][2]
            total = 0
            if y[0] == "col":
                c = y[2]
                if x[0] == "+":
                    for row in rows:
                        total += (row[a] + row[b]) * row[c]
                else:
                    for row in rows:
                        total += (row[a] - row[b]) * row[c]
                return total
            if x == y:
                if x[0] == "+":
                    for row in rows:
                        value = row[a] + row[b]
                        total += value * value
                else:
                    for row in rows:
                        value = row[a] - row[b]
                        total += value * value
                return total
            if _column_pair(y):
                c, d = y[1][2], y[2][2]
                if x[0] == y[0] == "+":
                    for row in rows:
                        total += (row[a] + row[b]) * (row[c] + row[d])
                elif x[0] == y[0] == "-":
                    for row in rows:
                        total += (row[a] - row[b]) * (row[c] - row[d])
                else:
                    if x[0] == "-":
                        a, b, c, d = c, d, a, b
                    for row in rows:
                        total += (row[a] + row[b]) * (row[c] - row[d])
                return total

    # Repeated whole factors need only one stream, even for large powers.
    powers = {}
    for f in factors:
        powers[f] = powers.get(f, 0) + 1
    product = None
    for f, exponent in powers.items():
        values = _values(rows, f)
        if exponent > 1:
            values = map(pow, values, repeat(exponent))
        product = values if product is None else map(mul, product, values)
    return sum(product)


class _Batch:
    __slots__ = ("tables", "moments", "volumes")

    def __init__(self, tables):
        self.tables = tables
        self.moments = {}
        self.volumes = {0: 1}

    def volume(self, mask):
        if mask not in self.volumes:
            bit = mask & -mask
            size = len(self.tables[bit.bit_length() - 1])
            self.volumes[mask] = size * self.volume(mask ^ bit)
        return self.volumes[mask]

    def moment(self, mask, factors):
        # Column tuples have a common layout, so sorting is unambiguous.
        columns_only = len(factors) == 1 or all(f[0] == "col" for f in factors)
        if columns_only and len(factors) > 1:
            factors = tuple(sorted(factors))
        cached = self.moments.get(factors)
        if cached is None:
            cached = _moment(self.tables[mask.bit_length() - 1], factors, columns_only)
            self.moments[factors] = cached
        return cached

    def total(self, node, scope):
        # Handle sums and disjoint products without constructing any blocks.
        if type(node) is int:
            return node * self.volume(scope)
        op, a, b, mask = node
        if op == "col":
            return self.moment(mask, (node,)) * self.volume(scope ^ mask)
        if op == "+":
            return self.total(a, scope) + self.total(b, scope)
        if op == "-":
            return self.total(a, scope) - self.total(b, scope)
        if type(a) is int:
            return a * self.total(b, scope)
        if type(b) is int:
            return b * self.total(a, scope)
        if not (a[3] & b[3]):
            first = self.total(a, a[3])
            return first * self.total(b, scope ^ a[3]) if first else 0
        if mask.bit_count() == 1 and a[0] != "*" and b[0] != "*":
            return self.moment(mask, (a, b)) * self.volume(scope ^ mask)
        return self.fold([b, a], scope)

    def fold(self, stack, scope):
        # Sum the product on the stack over exactly the tables in scope.
        # Collect factors sharing a table into disjoint dependency blocks.
        blocks = {}
        result = 1
        while stack:
            node = stack.pop()
            if type(node) is int:
                result *= node
                if not result:
                    return 0
            elif node[0] == "*":
                stack.append(node[2])
                stack.append(node[1])
            else:
                mask = node[3]
                if mask not in blocks:
                    part = []
                    for other in tuple(blocks):
                        if mask & other:
                            part.extend(blocks.pop(other))
                            mask |= other
                    blocks[mask] = part
                blocks[mask].append(node)

        for mask, part in blocks.items():
            scope ^= mask
            if len(part) == 1:
                result *= self.total(part[0], mask)
            elif mask.bit_count() > 1:
                result *= self.split(part, mask)
            else:
                result *= self.moment(mask, tuple(part))
            if not result:
                return 0
        return result * self.volume(scope)

    def split(self, part, mask):
        # A connected block spanning multiple tables contains a mixed sum.
        pivot = next(f for f in part if f[3].bit_count() > 1)
        op, a, b, _ = pivot
        copies = part.count(pivot)
        if copies == 1:
            part.remove(pivot)
            left = self.fold(part + [a], mask)
            right = self.fold(part + [b], mask)
            return left + right if op == "+" else left - right

        # Equal factors give k+1 distinct choices instead of 2**k paths.
        rest = [f for f in part if f != pivot]
        coefficient = 1
        total = 0
        for i in range(copies + 1):
            term = rest + [a] * (copies - i) + [b] * i
            total += coefficient * self.fold(term, mask)
            coefficient = coefficient * (copies - i) // (i + 1)
            if op == "-":
                coefficient = -coefficient
        return total


def solve(tables, expr):
    """Sum an integer expression over all physical row combinations."""
    for rows in tables:
        if not rows:
            return 0
    plan = _plan(expr, tables)
    if type(plan) is int:
        used, result = -1, plan
    elif plan[0] == "col":
        used = plan[1]
        result = sum(map(itemgetter(plan[2]), tables[used]))
    else:
        return _Batch(tables).total(plan, (1 << len(tables)) - 1)
    for i, rows in enumerate(tables):
        if i != used:
            result *= len(rows)
    return result
