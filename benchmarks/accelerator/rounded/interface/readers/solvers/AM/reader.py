"""Import-free reader for sums with one rounded affine quantity."""

_BOUND = 10**15
_MAXIMUM = 10**60
_PRECEDENCE = {"+": 1, "-": 1, "*": 2, "//": 2}
# Encode x**i * y**j by i + 8*j. Even a degree-six product cannot carry.
_TERMS = (0, 1, 8, 2, 9, 16, 3, 10, 17, 24)


def _multiply(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            k = i + j
            if (k & 7) + (k >> 3) > 3:
                raise ValueError
            value = out.get(k, 0) + a*b
            # Reject even a transient excess rather than reason about cancellation.
            if abs(value) > _MAXIMUM:
                raise ValueError
            if value:
                out[k] = value
            else:
                out.pop(k, None)
    return out


def _parse(tokens, params):
    # The caller already checked parameter names against reserved words.
    used = {"n"}
    line = None
    floors = 0
    pos = 2

    def expression(minimum=1):
        nonlocal pos, floors, line
        before = floors
        token = tokens[pos]
        pos += 1
        height = 1
        if token == "(":
            left, height = expression()
            if tokens[pos] != ")":
                raise ValueError
            pos += 1
        elif token == "+" or token == "-":
            # Unary signs bind less tightly than powers, above products.
            left, height = expression(3)
            height += 1
            if token == "-":
                for k in left:
                    left[k] = -left[k]
        elif token == "x":
            left = {1: 1}
        else:
            if token.isdecimal():
                if len(token) > 16 or (token[0] == "0" and len(token) != 1):
                    raise ValueError
                value = int(token)
            else:
                if token == "n" or not token[0].isalpha() or not token.isidentifier():
                    raise ValueError
                value = params[token]
                used.add(token)
            if type(value) is not int or abs(value) > _BOUND:
                raise ValueError
            left = {0: value} if value else {}

        # Accept a single bare exponent digit. Consecutive powers, signed
        # exponents and grouped exponents are left to the ordinary reader.
        if tokens[pos] == "^" and token not in ("+", "-"):
            exponent = tokens[pos + 1]
            pos += 2
            height += 1
            if exponent == "0":
                left = {0: 1}
            elif exponent == "2":
                left = _multiply(left, left)
            elif exponent == "3":
                left = _multiply(_multiply(left, left), left)
            elif exponent != "1":
                raise ValueError

        while True:
            op = tokens[pos]
            precedence = _PRECEDENCE.get(op, 0)
            if precedence < minimum:
                return left, height
            pos += 1
            right, other = expression(precedence + 1)
            height = 1 + max(height, other)
            if op == "*":
                left = _multiply(left, right)
            elif op == "//":
                # Account for syntactic nesting even if a term became zero.
                if floors != before or left.keys() - {0, 1} or right.keys() != {0}:
                    raise ValueError
                a, b, d = left.get(1, 0), left.get(0, 0), right[0]
                if abs(a) > _BOUND or abs(b) > _BOUND or not 1 <= d <= _BOUND:
                    raise ValueError
                if line is None:
                    line = a, b, d
                else:
                    u, v, w = line
                    if u*d != a*w or v*d != b*w:
                        raise ValueError
                floors += 1
                left = {8: 1}
            else:
                sign = 1 if op == "+" else -1
                for k, v in right.items():
                    value = left.get(k, 0) + sign*v
                    if abs(value) > _MAXIMUM:
                        raise ValueError
                    if value:
                        left[k] = value
                    else:
                        left.pop(k, None)

    poly, depth = expression()
    if pos != len(tokens) - 8 or depth > 24 or line is None or used != params.keys():
        return None
    if any(abs(v) > 10**6 for v in poly.values()):
        return None
    return params["n"], *line, tuple(poly.get(k, 0) for k in _TERMS)


def read(source, params):
    """Read a prechecked name dictionary, falling back on unsupported syntax."""
    if (type(source) is not str or type(params) is not dict
            or not 1 <= len(source) <= 1024 or not 1 <= len(params) <= 64
            or not source.isascii() or not source.isprintable() or "^" in source):
        return None
    n = params.get("n")
    if type(n) is not int or not 0 <= n <= _BOUND:
        return None
    # Preserve adjacent operator pairs before separating single characters.
    # A literal caret is excluded above, so it can stand in for ** here.
    tokens = (source.replace("**", " ^ ").replace("//", " // ")
              .replace("*", " * ").replace("+", " + ").replace("-", " - ")
              .replace("(", " ( ").replace(")", " ) ").split())
    # Counting grouping parentheses as nodes only narrows the fast path.
    if (len(tokens) > 191 + 10 or tokens[:2] != ["sum", "("]
            or tokens[-8:] != ["for", "x", "in", "range", "(", "n", ")", ")"]):
        return None
    try:
        return _parse(tokens, params)
    except (ValueError, KeyError, IndexError, RecursionError):
        return None
