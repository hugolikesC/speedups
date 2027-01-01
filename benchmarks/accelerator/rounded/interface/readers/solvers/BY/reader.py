"""Fast path for prechecked parameter names and a single rounded line."""

# Keys store total degree in the tens place and the power of y in the
# units place. Products add keys. Even a rejected product has at most six
# factors, so the units digit cannot carry into the degree.
_KEYS = (0, 10, 11, 20, 21, 22, 30, 31, 32, 33)
_BOUND = 10**15
_LIMIT = 10**60


def _add(poly, key, amount):
    value = poly.get(key, 0) + amount
    # Conservatively bound partial sums within a product as well.
    if abs(value) > _LIMIT:
        raise ValueError
    if value:
        poly[key] = value
    else:
        poly.pop(key, None)


def _multiply(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            if i + j >= 40:
                raise ValueError
            _add(out, i + j, a * b)
    return out


def _record(line, numerator, denominator):
    if any(k not in (0, 10) for k in numerator) or len(denominator) != 1:
        raise ValueError
    a = numerator.get(10, 0)
    b = numerator.get(0, 0)
    d = denominator.get(0, 0)
    if not 0 < d <= _BOUND or abs(a) > _BOUND or abs(b) > _BOUND:
        raise ValueError
    if not line:
        line.extend((a, b, d))
    else:
        p, q, r = line
        if a * r != p * d or b * r != q * d:
            raise ValueError


def _parse(words, pos, minimum, params, used, line):
    # Return the first unconsumed position, polynomial, tree height and
    # presence of a floor. Even a cancelled floor forbids nesting.
    token = words[pos]
    pos += 1
    depth = 1
    floor = False
    if token == "(":
        pos, left, depth, floor = _parse(words, pos, 1, params, used, line)
        if words[pos] != ")":
            raise ValueError
        pos += 1
    elif token in ("+", "-"):
        pos, left, depth, floor = _parse(words, pos, 3, params, used, line)
        if token == "-":
            left = {k: -v for k, v in left.items()}
        depth += 1
    elif token == "x":
        left = {10: 1}
    else:
        if token.isdecimal():
            if len(token) > 16 or len(token) > 1 and token[0] == "0":
                raise ValueError
            value = int(token)
        else:
            # The caller has excluded keywords and reserved parameter names.
            if token == "n" or not token[0].isalpha() or not token.isidentifier():
                raise ValueError
            value = params[token]
            used.add(token)
        if type(value) is not int or abs(value) > _BOUND:
            raise ValueError
        left = {0: value} if value else {}

    # A power binds tighter than a preceding sign. Its exponent must
    # still be a single literal after removing any enclosing parentheses.
    if words[pos] == "^":
        pos += 1
        start = pos
        while words[pos] == "(":
            pos += 1
        exponent = words[pos]
        if exponent not in ("0", "1", "2", "3"):
            raise ValueError
        wraps = pos - start
        pos += 1
        for _ in range(wraps):
            if words[pos] != ")":
                raise ValueError
            pos += 1
        if words[pos] == "^":  # Chaining would make the exponent a power.
            raise ValueError
        depth += 1
        if exponent == "0":
            left = {0: 1}
        elif exponent != "1":
            square = _multiply(left, left)
            left = square if exponent == "2" else _multiply(square, left)

    while True:
        op = words[pos]
        if op in ("+", "-"):
            rank = 1
        elif op in ("*", "@"):
            rank = 2
        else:
            break
        if rank < minimum:
            break
        pos, right, height, nested = _parse(words, pos + 1, rank + 1, params, used, line)
        depth = max(depth, height) + 1
        floor = floor or nested
        if op == "@":
            if floor:
                raise ValueError
            _record(line, left, right)
            left = {11: 1}
            floor = True
        elif op == "*":
            left = _multiply(left, right)
        else:
            sign = 1 if op == "+" else -1
            for key, value in right.items():
                _add(left, key, sign * value)
    return pos, left, depth, floor


def read(source, params):
    """Return the exact arguments or defer to the full reader."""
    try:
        if type(source) is not str or not 1 <= len(source) <= 1024:
            return None
        if type(params) is not dict or not 1 <= len(params) <= 64:
            return None
        n = params["n"]
        if type(n) is not int or not 0 <= n <= _BOUND:
            return None
        if not source.isascii() or not source.isprintable() or "@" in source or "^" in source:
            return None
        # Mark contiguous operators before splitting. Spaces can never
        # turn two separate slashes or stars into a single operator.
        text = source.replace("//", " @ ").replace("**", " ^ ")
        words = (text.replace("(", " ( ").replace(")", " ) ")
                 .replace("*", " * ").replace("+", " + ").replace("-", " - ").split())
        # Ten wrapper tokens. Counting parentheses against the body
        # budget is stricter than the reference and also caps nesting.
        if len(words) > 201 or words[:2] != ["sum", "("]:
            return None
        if words[-8:] != ["for", "x", "in", "range", "(", "n", ")", ")"]:
            return None
        used = {"n"}
        line = []
        pos, poly, depth, _ = _parse(words, 2, 1, params, used, line)
        if pos != len(words) - 8 or depth > 24 or not line or len(used) != len(params):
            return None
        if any(abs(v) > 10**6 for v in poly.values()):
            return None
        return (n, *line, tuple(poly.get(k, 0) for k in _KEYS))
    except (KeyError, ValueError, IndexError, TypeError, RecursionError):
        return None
