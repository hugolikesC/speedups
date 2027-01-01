"""Small import-free reader for sums of polynomials in x and one floor."""

# A monomial uses key 4*total_degree + exponent_of_y. Keys add under
# multiplication, and any product of degree four or higher starts at 16.
_KEYS = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_LIMIT = 10**15
_INTERMEDIATE = 10**60


def _parameter(name):
    # The caller checks names. Also fail closed on stray syntax, keywords
    # and builtins in stand-alone use. Leave title-case names to the full
    # reader to avoid maintaining the set of builtin exception classes.
    if not name.isidentifier() or not name[0].isalpha():
        return False
    if not name[0].islower() and not name.isupper():
        return False
    return name not in {
        "n", "and", "as", "assert", "async", "await", "break", "class", "continue",
        "def", "del", "elif", "else", "except", "finally", "for", "from", "global",
        "if", "import", "in", "is", "lambda", "nonlocal", "not", "or", "pass",
        "raise", "return", "try", "while", "with", "yield", "abs", "aiter", "all",
        "anext", "any", "ascii", "bin", "bool", "breakpoint", "bytearray", "bytes",
        "callable", "chr", "classmethod", "compile", "complex", "delattr", "dict",
        "dir", "divmod", "enumerate", "eval", "exec", "filter", "float", "format",
        "frozenset", "getattr", "globals", "hasattr", "hash", "help", "hex", "id",
        "input", "int", "isinstance", "issubclass", "iter", "len", "list", "locals",
        "map", "max", "memoryview", "min", "next", "object", "oct", "open", "ord",
        "pow", "print", "property", "range", "repr", "reversed", "round", "set",
        "setattr", "slice", "sorted", "staticmethod", "str", "sum", "super", "tuple",
        "type", "vars", "zip", "exit", "quit", "copyright", "credits", "license",
    }


def _add(poly, key, term):
    # Bound each partial coefficient too. Extreme cancellation can fall back.
    value = poly.get(key, 0) + term
    if not value:
        poly.pop(key, None)
    elif abs(value) > _INTERMEDIATE:
        raise ValueError
    else:
        poly[key] = value


def _times(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            if i + j >= 16:
                raise ValueError
            _add(out, i + j, a * b)
    return out


def _line(numerator, divisor, first):
    d = divisor.get(0, 0)
    if len(divisor) != 1 or not 0 < d <= _LIMIT or numerator.keys() - {0, 4}:
        raise ValueError
    a, b = numerator.get(4, 0), numerator.get(0, 0)
    if abs(a) > _LIMIT or abs(b) > _LIMIT:
        raise ValueError
    if first is None:
        return a, b, d
    p, q, r = first
    if a * r != p * d or b * r != q * d:
        raise ValueError
    return first


def _parse(tokens, params):
    # Counting parentheses as nodes is conservative. The wrapper uses ten
    # tokens. A literal exponent is counted even when the exponent is zero.
    end = len(tokens) - 8
    if not 1 <= end - 2 <= 191 or tokens[:2] != ["sum", "("]:
        return None
    if tokens[end:] != ["for", "x", "in", "range", "(", "n", ")", ")"]:
        return None

    i = 2
    used = set()
    line = None
    floors = 0

    def expression(minimum):
        nonlocal i, line, floors
        before = floors
        token = tokens[i]
        i += 1
        depth = 1
        if token == "(":
            poly, depth = expression(0)
            if tokens[i] != ")":
                raise ValueError
            i += 1
        elif token in ("+", "-"):
            # Power binds more tightly than unary signs.
            poly, height = expression(2)
            depth = height + 1
            if token == "-":
                poly = {k: -v for k, v in poly.items()}
        elif token == "x":
            poly = {4: 1}
        else:
            if token.isdecimal():
                if len(token) > 16 or (len(token) > 1 and token[0] == "0"):
                    raise ValueError
                value = int(token)
            else:
                if token not in used:
                    if not _parameter(token):
                        raise ValueError
                    used.add(token)
                value = params.get(token)
            if type(value) is not int or abs(value) > _LIMIT:
                raise ValueError
            poly = {0: value} if value else {}

        if tokens[i] == "^":
            exponent = tokens[i + 1]
            i += 2
            # Only single, bare exponents. Never reassociate a power chain.
            if exponent not in ("0", "1", "2", "3") or tokens[i] == "^":
                raise ValueError
            depth += 1
            if exponent == "0":
                poly = {0: 1}
            elif exponent != "1":
                square = _times(poly, poly)
                poly = square if exponent == "2" else _times(square, poly)

        while True:
            op = tokens[i]
            if op in ("+", "-"):
                precedence = 1
            elif op in ("*", "~"):
                precedence = 2
            else:
                break
            if precedence <= minimum:
                break
            i += 1
            right, height = expression(precedence)
            depth = max(depth, height) + 1
            if op == "~":
                # Neither child may contain a floor, even if its coefficient
                # vanished in a cancellation or a zeroth power.
                if floors != before:
                    raise ValueError
                line = _line(poly, right, line)
                floors += 1
                poly = {5: 1}
            elif op == "*":
                poly = _times(poly, right)
            else:
                for key, value in right.items():
                    _add(poly, key, value if op == "+" else -value)
        return poly, depth

    try:
        terms, depth = expression(0)
    finally:
        # Break the self-reference so the token list is released immediately.
        del expression
    if i != end or depth > 24 or line is None or len(used) + 1 != len(params):
        return None
    if any(abs(value) > 10**6 for value in terms.values()):
        return None
    return params["n"], *line, tuple(terms.get(k, 0) for k in _KEYS)


def read(source, params):
    """Return the exact arguments or leave the expression to the full reader."""
    if type(source) is not str or type(params) is not dict or not 1 <= len(params) <= 64:
        return None
    n = params.get("n")
    if type(n) is not int or not 0 <= n <= _LIMIT:
        return None
    if not 1 <= len(source) <= 1024 or not source.isascii() or not source.isprintable():
        return None
    # Reserve two single-character markers before splitting. Spaces can
    # separate tokens but can never join two stars or slashes.
    if "//" not in source or "^" in source or "~" in source:
        return None
    text = source.replace("**", " ^ ").replace("//", " ~ ")
    text = text.replace("(", " ( ").replace(")", " ) ").replace("*", " * ")
    text = text.replace("+", " + ").replace("-", " - ")
    try:
        return _parse(text.split(), params)
    except (ValueError, IndexError, RecursionError):
        return None
