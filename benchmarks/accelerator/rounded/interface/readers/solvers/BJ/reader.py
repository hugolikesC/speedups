"""Parse a single rounded sum over prechecked integer parameters.

Use the plain generator wrapper, decimal literals and literal exponents.
Allow up to 80 grouping pairs in the body. Other forms go to the full reader.
"""

_LIMIT = 10**15
_INTERMEDIATE = 10**60
_LEVEL = {"+": 1, "-": 1, "*": 2, "//": 2}
# A monomial key is 4 * total_degree + exponent_of_y. Keys add under
# multiplication, and any sum above 15 necessarily exceeds degree three.
_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)


def _multiply(left, right):
    result = {}
    for i, a in left.items():
        for j, b in right.items():
            k = i + j
            if k >= 16:
                raise ValueError
            v = result.get(k, 0) + a * b
            # A stricter partial sum bound also limits temporary sizes.
            if abs(v) > _INTERMEDIATE:
                raise ValueError
            if v:
                result[k] = v
            else:
                result.pop(k, None)
    return result


def _floor(left, right, line):
    if len(right) != 1 or any(k not in (0, 4) for k in left):
        raise ValueError
    a, b, d = left.get(4, 0), left.get(0, 0), right.get(0, 0)
    if not 1 <= d <= _LIMIT or abs(a) > _LIMIT or abs(b) > _LIMIT:
        raise ValueError
    if not line:
        line.extend((a, b, d))
    else:
        p, q, r = line
        if p * d != a * r or q * d != b * r:
            raise ValueError
    return {5: 1}


def _expr(words, i, level, params, used, line):
    # Parse signs separately so that -x**2 negates the completed square.
    start = i
    negative = False
    while words[i] in ("+", "-"):
        negative ^= words[i] == "-"
        i += 1
    signs = i - start
    word = words[i]
    i += 1
    depth = 1
    rounded = False
    if word == "(":
        left, depth, rounded, i = _expr(words, i, 1, params, used, line)
        if words[i] != ")":
            raise ValueError
        i += 1
    elif word == "x":
        left = {4: 1}
    else:
        if word.isdecimal():
            if len(word) > 16 or (len(word) > 1 and word[0] == "0"):
                raise ValueError
            value = int(word)
        elif word != "n" and word in params:
            used.add(word)
            value = params[word]
        else:
            raise ValueError
        if type(value) is not int or abs(value) > _LIMIT:
            raise ValueError
        left = {0: value} if value else {}

    if words[i] == "^":
        # Redundant parentheses are fine but +2, 1+1 inside parentheses
        # and chained powers are not literal exponents.
        i += 1
        start = i
        while words[i] == "(":
            i += 1
        pairs = i - start
        exponent = words[i]
        i += 1
        while pairs:
            if words[i] != ")":
                raise ValueError
            pairs -= 1
            i += 1
        if exponent == "0":
            left = {0: 1}
        elif exponent == "2":
            left = _multiply(left, left)
        elif exponent == "3":
            left = _multiply(_multiply(left, left), left)
        elif exponent != "1":
            raise ValueError
        depth += 1
    depth += signs
    if depth > 24:
        raise ValueError
    if negative:
        for k in left:
            left[k] = -left[k]

    while (precedence := _LEVEL.get(words[i], 0)) >= level:
        op = words[i]
        right, height, nested, i = _expr(words, i + 1, precedence + 1,
                                         params, used, line)
        depth = max(depth, height) + 1
        if depth > 24:
            raise ValueError
        # Remember floor syntax even if algebra later cancels every y.
        rounded = rounded or nested
        if op == "//":
            if rounded:
                raise ValueError
            left = _floor(left, right, line)
            rounded = True
        elif op == "*":
            left = _multiply(left, right)
        else:
            sign = 1 if op == "+" else -1
            for k, v in right.items():
                value = left.get(k, 0) + sign * v
                if abs(value) > _INTERMEDIATE:
                    raise ValueError
                if value:
                    left[k] = value
                else:
                    left.pop(k, None)
    return left, depth, rounded, i


def read(source, params):
    """Return an exact argument tuple or None for the general reader."""
    if type(source) is not str or type(params) is not dict:
        return None
    if not 1 <= len(source) <= 1024 or not 1 <= len(params) <= 64:
        return None
    if not source.isascii() or not source.isprintable() or "^" in source:
        return None
    n = params.get("n")
    if type(n) is not int or not 0 <= n <= _LIMIT:
        return None
    # Protect adjacent stars before splitting individual operators. A lone
    # slash cannot become a valid token. The original spaces are preserved.
    words = (source.replace("**", " ^ ").replace("//", " // ")
             .replace("*", " * ").replace("+", " + ").replace("-", " - ")
             .replace("(", " ( ").replace(")", " ) ").split())
    if words[:2] != ["sum", "("] or words[-8:] != [
            "for", "x", "in", "range", "(", "n", ")", ")"]:
        return None
    # Every operand or operator accounts for exactly one expression node.
    pairs = words.count("(") - 2
    if pairs > 80 or len(words) - 10 - 2 * pairs > 191:
        return None
    line = []
    used = {"n"}
    try:
        poly, _, _, end = _expr(words, 2, 1, params, used, line)
    except (ValueError, IndexError, RecursionError):
        return None
    if end != len(words) - 8 or not line or len(used) != len(params):
        return None
    if any(abs(v) > 10**6 for v in poly.values()):
        return None
    return (n, *line, tuple(poly.get(k, 0) for k in _ORDER))
