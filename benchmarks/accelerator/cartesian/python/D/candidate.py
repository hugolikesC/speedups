"""Sum a polynomial over independent row choices using local moments."""


def _add(poly, term, amount):
    coefficient = poly.get(term, 0) + amount
    if coefficient:
        poly[term] = coefficient
    else:
        poly.pop(term, None)


def _expand(expr, tables):
    if type(expr) is int:
        return {(): expr} if expr else {}
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            value = tables[a][0][b]
            return {(): value} if value else {}
        return {((a, b),): 1}

    left = _expand(a, tables)
    if op == "*" and not left:
        return left
    right = _expand(b, tables)
    if op != "*":
        for term, amount in right.items():
            _add(left, term, amount if op == "+" else -amount)
        return left

    result = {}
    for x, p in left.items():
        for y, q in right.items():
            # Sorting retains multiplicities, so repeated columns become powers.
            term = tuple(sorted(x + y)) if x and y else x or y
            _add(result, term, p * q)
    return result


def _moment(rows, columns):
    degree = len(columns)
    if degree == 1:
        from operator import itemgetter

        return sum(map(itemgetter(columns[0]), rows))
    if degree == 2:
        a, b = columns
        return sum(r[a] * r[b] for r in rows)
    if degree == 3:
        a, b, c = columns
        return sum(r[a] * r[b] * r[c] for r in rows)
    if columns[0] == columns[-1]:
        a = columns[0]
        return sum(r[a] ** degree for r in rows)
    if degree == 4:
        a, b, c, d = columns
        return sum(r[a] * r[b] * r[c] * r[d] for r in rows)
    # Four powers suffice for any degree. A missing field has exponent zero.
    i, j, k, m = (columns.count(a) for a in range(4))
    return sum(a**i * b**j * c**k * d**m for a, b, c, d in rows)


def solve(tables, expr):
    if not all(tables):
        return 0
    polynomial = _expand(expr, tables)
    if not polynomial:
        return 0
    if len(polynomial) == 1 and () in polynomial:
        constant = polynomial[()]
        for rows in tables:
            constant *= len(rows)
        return constant
    # The empty product contributes one for every physical row.
    cache = [{(): len(rows)} for rows in tables]
    answer = 0
    for term, value in polynomial.items():
        local = [[] for _ in tables]
        for source, column in term:
            local[source].append(column)
        for rows, moments, fields in zip(tables, cache, local):
            key = tuple(fields)
            subtotal = moments.get(key)
            if subtotal is None:
                subtotal = _moment(rows, key)
                moments[key] = subtotal
            value *= subtotal
            if not value:
                break
        answer += value
    return answer
