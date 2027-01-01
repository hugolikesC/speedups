"""Read an arithmetic generator over prechecked parameter names, without imports."""

_INTERMEDIATE_LIMIT = 10**60
_PRECEDENCE = {"+": 1, "-": 1, "*": 2, "//": 2}


# Encode x**i * y**j by 4*(i+j)+j. Products add the codes, and a
# result >= 16 always has degree at least four. Only store nonzero terms.
def _put(out, key, value):
    # We also decline large partial sums during a product.
    if abs(value) > _INTERMEDIATE_LIMIT:
        raise ValueError
    if value:
        out[key] = value
    else:
        out.pop(key, None)


def _mul(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            key = i + j
            if key >= 16:
                raise ValueError
            _put(out, key, out.get(key, 0) + a*b)
    return out


def _parse(tokens, params, n):
    pos = 2
    used = {"n"}
    line = None

    def expr(minimum):
        nonlocal pos, line
        atom = tokens[pos]
        pos += 1
        height = 1
        rounded = False
        if atom == "(":
            left, height, rounded = expr(1)
            if tokens[pos] != ")":
                raise ValueError
            pos += 1
        elif atom == "+" or atom == "-":
            # A power binds more tightly than a leading sign.
            left, height, rounded = expr(3)
            height += 1
            if atom == "-":
                left = {k: -v for k, v in left.items()}
        elif atom == "x":
            left = {4: 1}
        else:
            if atom.isdecimal():
                if len(atom) > 16 or (atom[0] == "0" and len(atom) > 1):
                    raise ValueError
                value = int(atom)
            else:
                if (atom not in params or not atom[0].isalpha() or not atom.isidentifier()
                        or atom in {"n", "sum", "range", "abs", "min", "max",
                                    "False", "None", "True", "and", "as", "assert", "async",
                                    "await", "break", "class", "continue", "def", "del", "elif",
                                    "else", "except", "finally", "for", "from", "global", "if",
                                    "import", "in", "is", "lambda", "nonlocal", "not", "or",
                                    "pass", "raise", "return", "try", "while", "with", "yield"}):
                    raise ValueError
                used.add(atom)
                value = params[atom]
            if type(value) is not int or abs(value) > 10**15:
                raise ValueError
            left = {0: value} if value else {}

        # Take only bare decimal exponents. Defer chained powers and
        # parenthesized exponents, including seemingly harmless variants.
        if tokens[pos] == "^":
            exponent = tokens[pos + 1]
            pos += 2
            if exponent not in ("0", "1", "2", "3") or tokens[pos] == "^":
                raise ValueError
            height += 1
            if exponent == "0":
                left = {0: 1}
            elif exponent == "2":
                left = _mul(left, left)
            elif exponent == "3":
                left = _mul(_mul(left, left), left)

        while (level := _PRECEDENCE.get(tokens[pos], 0)) >= minimum:
            op = tokens[pos]
            pos += 1
            right, rhs_height, rhs_rounded = expr(level + 1)
            height = max(height, rhs_height) + 1
            # Track syntax separately. Even a cancelled floor cannot
            # appear in the numerator or denominator of another floor.
            rounded = rounded or rhs_rounded
            if op == "//":
                if rounded or left.keys() - {0, 4} or len(right) != 1:
                    raise ValueError
                a, b, d = left.get(4, 0), left.get(0, 0), right.get(0, 0)
                if d <= 0 or max(abs(a), abs(b), d) > 10**15:
                    raise ValueError
                if line is None:
                    line = (a, b, d)
                elif a*line[2] != line[0]*d or b*line[2] != line[1]*d:
                    raise ValueError
                left = {5: 1}
                rounded = True
            elif op == "*":
                left = _mul(left, right)
            else:
                sign = 1 if op == "+" else -1
                for key, v in right.items():
                    _put(left, key, left.get(key, 0) + sign*v)
        if height > 24:
            raise ValueError
        return left, height, rounded

    try:
        terms, _, _ = expr(1)
    finally:
        # Break the recursive closure so each call releases its input.
        del expr
    if pos != len(tokens) - 8 or line is None or len(used) != len(params):
        return None
    if any(abs(v) > 10**6 for v in terms.values()):
        return None
    return n, *line, tuple(terms.get(k, 0) for k in (0, 4, 5, 8, 9, 10, 12, 13, 14, 15))


def read(source, params):
    """Return None outside the supported subset of sum(body for x in range(n))."""
    if (type(source) is not str or type(params) is not dict or not 1 <= len(params) <= 64
            or not 1 <= len(source) <= 1024 or not source.isascii()
            or not source.isprintable() or "^" in source):
        return None
    n = params.get("n")
    if type(n) is not int or not 0 <= n <= 10**15:
        return None
    # Replace adjacent stars before splitting single operators. The private
    # marker cannot occur in the input. Whitespace never joins two tokens.
    tokens = (source.replace("**", " ^ ").replace("//", " // ").replace("*", " * ")
              .replace("+", " + ").replace("-", " - ").replace("(", " ( ")
              .replace(")", " ) ").split())
    if (tokens[:2] != ["sum", "("] or
            tokens[-8:] != ["for", "x", "in", "range", "(", "n", ")", ")"]):
        return None
    # Every body token except a grouping parenthesis counts as one node.
    groups = tokens.count("(") - 2
    # Limit redundant grouping as well as the reference tree size.
    if groups > 128 or len(tokens) - 10 - 2*groups > 191:
        return None
    try:
        return _parse(tokens, params, n)
    except (IndexError, ValueError, RecursionError):
        return None
