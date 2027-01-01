"""Read a bounded rounded sum, returning None for the ordinary reader on a miss."""


_MAX_INTERMEDIATE = 10**60


def _literal(token):
    if (len(token) > 16 or not token.isdecimal()
            or len(token) > 1 and token[0] == "0"):
        raise ValueError
    value = int(token)
    if value > 10**15:
        raise ValueError
    return value


def _accumulate(poly, key, delta):
    # Discard exact zeros before checking the degree of the next product.
    # Require even partial sums within a product to meet the magnitude bound.
    value = poly.get(key, 0) + delta
    if not value:
        poly.pop(key, None)
    elif abs(value) <= _MAX_INTERMEDIATE:
        poly[key] = value
    else:
        raise ValueError


def _multiply(left, right):
    # The key of x**i * y**j is 4*(i+j)+j. Keys add under multiplication.
    # A fourth degree always has key >= 16, even for mixed terms.
    result = {}
    for i, a in left.items():
        for j, b in right.items():
            if i + j >= 16:
                raise ValueError
            _accumulate(result, i + j, a * b)
    return result


def _expr(words, params, used, lines, pos, minimum):
    # A floor may not contain another floor, even when it cancels.
    start = len(lines)
    begin = pos
    negative = False
    while words[pos] in ("+", "-"):
        negative ^= words[pos] == "-"
        pos += 1
    signs = pos - begin
    token = words[pos]
    pos += 1
    depth = 1
    if token == "(":
        left, depth, pos = _expr(words, params, used, lines, pos, 1)
        if words[pos] != ")":
            raise ValueError
        pos += 1
    elif token == "x":
        left = {4: 1}
    else:
        if token[0].isdigit():
            scalar = _literal(token)
        else:
            if token == "n":
                raise ValueError
            scalar = params[token]
            used.add(token)
        left = {0: scalar} if scalar else {}

    # Parentheses can surround an unsigned decimal exponent. A power
    # binds more tightly than the unary signs preceding its base.
    if words[pos] == "^":
        pos += 1
        opening = pos
        while words[pos] == "(":
            pos += 1
        pairs = pos - opening
        power = _literal(words[pos])
        if power > 3:
            raise ValueError
        pos += 1
        for _ in range(pairs):
            if words[pos] != ")":
                raise ValueError
            pos += 1
        depth += 1
        if power == 0:
            left = {0: 1}
        elif power >= 2:
            square = _multiply(left, left)
            left = square if power == 2 else _multiply(square, left)
    if negative:
        left = {k: -v for k, v in left.items()}
    depth += signs

    # Recurse only for tighter binding, so equal ranks associate left.
    while True:
        op = words[pos]
        if op in ("+", "-"):
            rank = 1
        elif op in ("*", "//"):
            rank = 2
        else:
            break
        if rank < minimum:
            break
        pos += 1
        right, other, pos = _expr(words, params, used, lines, pos, rank + 1)
        depth = max(depth, other) + 1
        if op == "//":
            if len(lines) != start or left.keys() - {0, 4} or right.keys() != {0}:
                raise ValueError
            a, b, d = left.get(4, 0), left.get(0, 0), right[0]
            if not 0 < d <= 10**15 or abs(a) > 10**15 or abs(b) > 10**15:
                raise ValueError
            if lines:
                p, q, r = lines[0]
                if a*r != p*d or b*r != q*d:
                    raise ValueError
            lines.append((a, b, d))
            left = {5: 1}
        elif op == "*":
            left = _multiply(left, right)
        else:
            for k, value in right.items():
                _accumulate(left, k, value if op == "+" else -value)
    return left, depth, pos


def _parse(source, params):
    # Spaces separate tokens. Protect powers before splitting single stars.
    # Counting parentheses against the node budget is conservative.
    source = source.replace("**", " ^ ").replace("//", " // ")
    for mark in "()+-*":
        source = source.replace(mark, " " + mark + " ")
    words = [w for w in source.split(" ") if w]
    stop = len(words) - 8
    if (not 2 < stop <= 193 or words[:2] != ["sum", "("]
            or words[stop:] != ["for", "x", "in", "range", "(", "n", ")", ")"]):
        return None

    used = {"n"}
    lines = []
    terms, height, pos = _expr(words, params, used, lines, 2, 1)
    if pos != stop or height > 24 or not lines or len(used) != len(params):
        return None
    if any(abs(v) > 10**6 for v in terms.values()):
        return None
    weights = tuple(terms.get(k, 0) for k in (0, 4, 5, 8, 9, 10, 12, 13, 14, 15))
    return (params["n"], *lines[0], weights)


def _bad_name(key):
    # In addition to caller checks, decline mixed-case names starting
    # with a capital, keywords and built-in names without library imports.
    if (type(key) is not str or not key.isascii() or not key.isidentifier()
            or not key[0].isalpha() or key[0].isupper() and not key.isupper()):
        return True
    return key in {
        "x", "and", "as", "assert", "async", "await", "break", "class",
        "continue", "def", "del", "elif", "else", "except", "finally",
        "for", "from", "global", "if", "import", "in", "is", "lambda",
        "nonlocal", "not", "or", "pass", "raise", "return", "try", "while",
        "with", "yield", "abs", "aiter", "all", "any", "anext", "ascii",
        "bin", "bool", "breakpoint", "bytearray", "bytes", "callable", "chr",
        "classmethod", "compile", "complex", "copyright", "credits", "delattr",
        "dict", "dir", "divmod", "enumerate", "eval", "exec", "exit", "filter",
        "float", "format", "frozenset", "getattr", "globals", "hasattr",
        "hash", "help", "hex", "id", "input", "int", "isinstance", "issubclass",
        "iter", "len", "license", "list", "locals", "map", "max", "memoryview",
        "min", "next", "object", "oct", "open", "ord", "pow", "print", "property",
        "quit", "range", "repr", "reversed", "round", "set", "setattr", "slice",
        "sorted", "staticmethod", "str", "sum", "super", "tuple", "type", "vars", "zip",
    }


def read(source, params):
    """Use prechecked parameter names. Leave unfamiliar syntax to the caller."""
    if type(source) is not str or type(params) is not dict:
        return None
    if not 1 <= len(source) <= 1024 or not source.isascii() or "^" in source:
        return None
    if "//" not in source or not 1 <= len(params) <= 64:
        return None
    try:
        for key, value in params.items():
            if type(value) is not int or abs(value) > 10**15 or _bad_name(key):
                return None
        if params["n"] < 0:
            return None
        return _parse(source, params)
    except (KeyError, IndexError, TypeError, ValueError, RecursionError):
        return None
