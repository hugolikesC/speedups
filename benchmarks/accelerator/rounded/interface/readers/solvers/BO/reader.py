"""Read one rounded sum without importing a general expression parser.

The caller supplies checked parameters. Parentheses count against our token
limit. The exponent must be one unparenthesized digit. Unrecognized syntax
and expressions outside the limits go back to the ordinary reader.
Names resembling builtins or exception classes also take that route.
"""

_BOUND = 10**15
_INTERMEDIATE = 10**60
_PRECEDENCE = {"+": 1, "-": 1, "*": 2, "//": 2}
# A monomial x**i * y**j is encoded as 4*(i+j) + j. Adding codes
# multiplies monomials. Codes >= 16 require degree four or higher.
_KEYS = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_SKIP = frozenset((
    "x False None True and as assert async await break class continue def del "
    "elif else except finally for from global if import in is lambda nonlocal "
    "not or pass raise return try while with yield abs aiter all any anext "
    "ascii bin bool breakpoint bytearray bytes callable chr classmethod "
    "compile complex copyright credits delattr dict dir divmod enumerate eval "
    "exec exit filter float format license quit "
    "frozenset getattr globals hasattr hash help hex id input int isinstance "
    "issubclass iter len list locals map max memoryview min next object oct "
    "open ord pow print property range repr reversed round set setattr slice "
    "sorted staticmethod str sum super tuple type vars zip Ellipsis GeneratorExit "
    "KeyboardInterrupt NotImplemented StopAsyncIteration StopIteration SystemExit"
).split())


def _mul(left, right):
    # Coefficient times variable is common in both the line and its weight.
    if len(left) == len(right) == 1:
        (i, a), = left.items()
        (j, b), = right.items()
        v = a * b
        if i + j >= 16 or abs(v) > _INTERMEDIATE:
            raise ValueError
        return {i + j: v}
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            k = i + j
            if k >= 16:
                raise ValueError
            out[k] = out.get(k, 0) + a * b
    for v in out.values():
        if abs(v) > _INTERMEDIATE:
            raise ValueError
    if len(left) > 1 and len(right) > 1:
        return {k: v for k, v in out.items() if v}
    return out


def _floor(num, den, lines):
    d = den.get(0, 0)
    if len(den) != 1 or not 0 < d <= _BOUND or not num.keys() <= {0, 4}:
        raise ValueError
    a, b = num.get(4, 0), num.get(0, 0)
    if abs(a) > _BOUND or abs(b) > _BOUND:
        raise ValueError
    coeffs = a, b, d
    if lines and lines[0] != coeffs:
        u, v, w = lines[0]
        if a * w != u * d or b * w != v * d:
            raise ValueError
    lines.append(coeffs)
    return {5: 1}


def _expr(state, i, priority=0):
    tokens, params, used, lines = state
    mark = len(lines)
    t = tokens[i]
    i += 1
    if t == "+" or t == "-":
        # Power binds more tightly than a leading sign.
        left, i, depth = _expr(state, i, 2)
        if t == "-":
            for k in left:
                left[k] = -left[k]
        depth += 1
    else:
        depth = 1
        if t == "(":
            left, i, depth = _expr(state, i)
            if tokens[i] != ")":
                raise ValueError
            i += 1
        elif t == "x":
            left = {4: 1}
        else:
            if t[0].isdigit():
                if len(t) > 16 or not t.isdecimal() or (len(t) > 1 and t[0] == "0"):
                    raise ValueError
                value = int(t)
                if value > _BOUND:
                    raise ValueError
            else:
                if t == "n" or t not in params:
                    raise ValueError
                used.add(t)
                value = params[t]
            left = {0: value} if value else {}
        if tokens[i] == "^":
            exponent = tokens[i + 1]
            if exponent == "0":
                left = {0: 1}
            elif exponent == "2":
                left = _mul(left, left)
            elif exponent == "3":
                left = _mul(_mul(left, left), left)
            elif exponent != "1":
                raise ValueError
            depth += 1
            i += 2

    while True:
        op = tokens[i]
        level = _PRECEDENCE.get(op, 0)
        if level <= priority:
            return left, i, depth
        right, i, h = _expr(state, i + 1, level)
        depth = max(depth, h) + 1
        if op == "*":
            left = _mul(left, right)
        elif op == "//":
            # A floor in either operand is invalid even after cancellation.
            if len(lines) != mark:
                raise ValueError
            left = _floor(left, right, lines)
        else:
            for k, v in right.items():
                z = left.get(k, 0) + (v if op == "+" else -v)
                if abs(z) > _INTERMEDIATE:
                    raise ValueError
                if z:
                    left[k] = z
                else:
                    del left[k]


def read(source, params):
    if type(source) is not str or type(params) is not dict:
        return None
    if not 1 <= len(source) <= 1024 or not source.isascii() or not source.isprintable():
        return None
    if "^" in source or not 1 <= len(params) <= 64 or "n" not in params:
        return None
    for name, v in params.items():
        if (type(name) is not str or not name or not name.isascii() or
                not name[0].isalpha() or not name.isidentifier() or name in _SKIP or
                name.endswith(("Error", "Warning", "Exception", "ExceptionGroup")) or
                type(v) is not int or abs(v) > _BOUND):
            return None
    if params["n"] < 0:
        return None

    # Mark double operators before splitting single ones. Spaces between
    # stars or slashes must never turn them into a single double operator.
    tokens = (source.replace("**", " ^ ").replace("//", " // ")
              .replace("*", " * ").replace("+", " + ").replace("-", " - ")
              .replace("(", " ( ").replace(")", " ) ").split())
    if len(tokens) > 201 or tokens[:2] != ["sum", "("]:
        return None
    if tokens[-8:] != ["for", "x", "in", "range", "(", "n", ")", ")"]:
        return None
    lines = []
    used = {"n"}
    try:
        terms, end, depth = _expr((tokens, params, used, lines), 2)
    except (ValueError, IndexError, RecursionError):
        return None
    if end != len(tokens) - 8 or depth > 24 or not lines or len(used) != len(params):
        return None
    if any(abs(v) > 10**6 for v in terms.values()):
        return None
    return params["n"], *lines[0], tuple(terms.get(k, 0) for k in _KEYS)
