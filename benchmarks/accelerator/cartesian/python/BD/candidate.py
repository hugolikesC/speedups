"""Exact sums of polynomial expressions over independent row choices."""


# At most 64 leaves. Seven bits per exponent prevent carries when two
# monomials multiply. One table occupies four consecutive exponents.
_BLOCK = 28
_MASK = (1 << _BLOCK) - 1


def _expand(node, tables):
    if type(node) is int:
        return {0: node} if node else {}
    op, a, b = node
    if op == "col":
        if len(tables[a]) == 1:
            value = tables[a][0][b]
            return {0: value} if value else {}
        return {1 << (_BLOCK * a + 7 * b): 1}

    left = _expand(a, tables)
    if op == "*":
        if not left:
            return {}
        right = _expand(b, tables)
        terms = {}
        for x, u in left.items():
            for y, v in right.items():
                key = x + y
                terms[key] = terms.get(key, 0) + u * v
        return {k: v for k, v in terms.items() if v}

    sign = 1 if op == "+" else -1
    for key, value in _expand(b, tables).items():
        updated = left.get(key, 0) + sign * value
        if updated:
            left[key] = updated
        else:
            left.pop(key, None)
    return left


def _slot(code, slots, products):
    """Give each local product one slot after the slots of its two factors."""
    known = slots.get(code)
    if known is not None:
        return known
    column = (code.bit_length() - 1) // 7
    exponent = code >> (7 * column)
    power = exponent << (7 * column)
    if code != power:
        # Peel the highest field, sharing prefixes of the other fields.
        x = _slot(code - power, slots, products)
        y = _slot(power, slots, products)
    elif exponent & 1:
        x = _slot(code - (1 << (7 * column)), slots, products)
        y = column
    else:
        x = y = _slot(code >> 1, slots, products)
    index = 4 + len(products)
    slots[code] = index
    products.append((index, x, y))
    return index


def _single(rows, code):
    """One moment needs neither a shared product plan nor a scratch buffer."""
    if not code:
        return len(rows)
    factors = [(i, p) for i in range(4) if (p := (code >> (7 * i)) & 127)]
    a, p = factors[0]
    if len(factors) == 1:
        if p == 1:
            return sum(row[a] for row in rows)
        if p == 2:
            return sum(row[a] * row[a] for row in rows)
        return sum(row[a] ** p for row in rows)
    b, q = factors[1]
    if len(factors) == 2:
        if p == q == 1:
            return sum(row[a] * row[b] for row in rows)
        return sum(row[a] ** p * row[b] ** q for row in rows)
    c, r = factors[2]
    if len(factors) == 3:
        return sum(row[a] ** p * row[b] ** q * row[c] ** r for row in rows)
    d, s = factors[3]
    return sum(row[a] ** p * row[b] ** q * row[c] ** r * row[d] ** s for row in rows)


def _moments(rows, codes):
    """Sum requested local monomials in one pass over this table."""
    answer = {0: len(rows)}
    codes.discard(0)
    if not codes:
        return answer
    if len(codes) == 1:
        code = next(iter(codes))
        answer[code] = _single(rows, code)
        return answer

    slots = {1: 0, 1 << 7: 1, 1 << 14: 2, 1 << 21: 3}
    products = []
    targets = tuple(_slot(code, slots, products) for code in codes)
    used = {x for _, a, b in products for x in (a, b)}
    shared = tuple(step for step in products if step[0] in used)
    leaves = tuple(step for step in products if step[0] not in used)
    direct = tuple(i for i in targets if i < 4 or i in used)
    sums = [0] * len(slots)

    if shared:
        values = [0] * len(slots)
        for row in rows:
            values[:4] = row
            for i, a, b in shared:
                values[i] = values[a] * values[b]
            for i in direct:
                sums[i] += values[i]
            for i, a, b in leaves:
                sums[i] += values[a] * values[b]
    else:
        # Linear and quadratic terms need no intermediate row buffer.
        for row in rows:
            for i in direct:
                sums[i] += row[i]
            for i, a, b in leaves:
                sums[i] += row[a] * row[b]

    for code in codes:
        answer[code] = sums[slots[code]]
    return answer


def solve(tables, expr):
    """Sum expr over one physical row choice per table, using exact integers."""
    if not all(tables):
        return 0
    terms = _expand(expr, tables)
    for i, rows in enumerate(tables):
        if not terms:
            return 0
        if len(terms) == 1:
            code, result = next(iter(terms.items()))
            for source in tables[i:]:
                result *= _single(source, code & _MASK)
                if not result:
                    return 0
                code >>= _BLOCK
            return result
        moments = _moments(rows, {k & _MASK for k in terms})
        # Remove this table's low block. Different local monomials may
        # now leave the same expression in the remaining tables.
        remaining = {}
        for code, coefficient in terms.items():
            key = code >> _BLOCK
            value = coefficient * moments[code & _MASK] + remaining.get(key, 0)
            if value:
                remaining[key] = value
            else:
                remaining.pop(key, None)
        terms = remaining
    return terms.get(0, 0)
