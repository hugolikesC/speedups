"""Read a single sum over x in range(n) with prechecked legal parameter names.

The fast path requires the direct generator syntax and at most 128 pairs
of grouping parentheses in its body. Larger partial sums of products and
unrecognized forms go to the full reader.
"""

_LIMIT = 10**15
_INTERMEDIATE = 10**60
# A monomial has key 4 * total degree + exponent of y. Keys add on
# multiplication, and a sum of keys above 15 always exceeds degree three.
_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)


def _accumulate(poly, key, value):
    value += poly.get(key, 0)
    # Also bound partial sums of products before cancellation. A larger
    # intermediate can always go to the ordinary reader.
    if abs(value) > _INTERMEDIATE:
        raise ValueError
    if value:
        poly[key] = value
    else:
        poly.pop(key, None)


def _multiply(left, right):
    result = {}
    for i, a in left.items():
        for j, b in right.items():
            if i + j > 15:
                raise ValueError
            _accumulate(result, i + j, a * b)
    return result


def _line(top, bottom, previous):
    if top.keys() - {0, 4} or len(bottom) != 1:
        raise ValueError
    a, b, d = top.get(4, 0), top.get(0, 0), bottom.get(0, 0)
    if not 0 < d <= _LIMIT or abs(a) > _LIMIT or abs(b) > _LIMIT:
        raise ValueError
    if previous is None:
        return a, b, d
    p, q, r = previous
    if a * r != p * d or b * r != q * d:
        raise ValueError
    return previous


def read(source, params):
    """Return the exact rounded job, or None to defer to the full reader."""
    if type(source) is not str or type(params) is not dict:
        return None
    if not 1 <= len(source) <= 1024 or not 1 <= len(params) <= 64:
        return None
    n = params.get("n")
    if type(n) is not int or not 0 <= n <= _LIMIT:
        return None
    if "//" not in source or "^" in source or not source.isascii() or not source.isprintable():
        return None

    # Mark contiguous powers before separating single '*' tokens. Keeping
    # the original spaces prevents joining names, digits or spaced operators.
    tokens = (source.replace("**", " ^ ").replace("//", " // ")
              .replace("*", " * ").replace("+", " + ").replace("-", " - ")
              .replace("(", " ( ").replace(")", " ) ").split())
    if tokens[:2] != ["sum", "("]:
        return None
    if tokens[-8:] != ["for", "x", "in", "range", "(", "n", ")", ")"]:
        return None
    # Ten tokens surround the body. Only longer inputs need an exact
    # count. Each matched pair inside the body contributes no nodes.
    if len(tokens) > 201:
        groups = tokens.count("(") - 2
        if groups > 128 or len(tokens) - 2 * groups > 201:
            return None

    used = {"n"}
    line = None
    pos = 2

    def expression(minimum):
        nonlocal pos, line
        token = tokens[pos]
        pos += 1
        if token == "+" or token == "-":
            # Unary signs bind below powers and above products.
            poly, depth, rounded = expression(3)
            if token == "-":
                for k in poly:
                    poly[k] = -poly[k]
            depth += 1
        else:
            depth, rounded = 1, False
            if token == "(":
                poly, depth, rounded = expression(1)
                if tokens[pos] != ")":
                    raise ValueError
                pos += 1
            elif token == "x":
                poly = {4: 1}
            else:
                if token.isdecimal():
                    if len(token) > 16 or token[0] == "0" and len(token) != 1:
                        raise ValueError
                    value = int(token)
                else:
                    if token == "n" or not token[0].isalpha() or not token.isidentifier():
                        raise ValueError
                    value = params[token]
                    used.add(token)
                if type(value) is not int or abs(value) > _LIMIT:
                    raise ValueError
                poly = {0: value} if value else {}

            # Only one literal exponent per atom. Grouping is harmless.
            # A chained power leaves an extra caret and fails the parse.
            if tokens[pos] == "^":
                pos += 1
                groups = 0
                while tokens[pos] == "(":
                    groups += 1
                    pos += 1
                power = tokens[pos]
                if power not in ("0", "1", "2", "3"):
                    raise ValueError
                pos += 1
                while groups:
                    if tokens[pos] != ")":
                        raise ValueError
                    groups -= 1
                    pos += 1
                depth += 1
                if power == "0":
                    poly = {0: 1}
                elif power != "1":
                    square = _multiply(poly, poly)
                    poly = square if power == "2" else _multiply(square, poly)

        while True:
            op = tokens[pos]
            if op == "+" or op == "-":
                priority = 1
            elif op == "*" or op == "//":
                priority = 2
            else:
                break
            if priority < minimum:
                break
            pos += 1
            right, other, contains = expression(priority + 1)
            depth = max(depth, other) + 1
            # A floor inside a cancelled term still counts as nested.
            rounded = rounded or contains
            if op == "//":
                if rounded:
                    raise ValueError
                line = _line(poly, right, line)
                poly = {5: 1}
                rounded = True
            elif op == "*":
                poly = _multiply(poly, right)
            else:
                sign = 1 if op == "+" else -1
                for key, value in right.items():
                    _accumulate(poly, key, sign * value)
        return poly, depth, rounded

    try:
        poly, depth, _ = expression(1)
    except (ValueError, KeyError, IndexError, RecursionError):
        return None
    finally:
        # Break the recursive closure's reference to itself after this call.
        del expression
    if pos != len(tokens) - 8 or depth > 24 or line is None or len(used) != len(params):
        return None
    if any(abs(v) > 10**6 for v in poly.values()):
        return None
    return n, *line, tuple(poly.get(k, 0) for k in _ORDER)
