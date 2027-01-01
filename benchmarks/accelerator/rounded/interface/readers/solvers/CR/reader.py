"""Read a single rounded generator sum, falling back on unsupported syntax."""


_MAX_TERM = 10**60


def _product(left, right):
    # Encode x**i * y**j as 4*(i+j)+j. Products add codes and any
    # product of degree four or higher has code at least 16.
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            key = i + j
            if key >= 16:
                raise ValueError
            out[key] = out.get(key, 0) + a*b
    # Apply the bound after combining contributions to each power.
    for value in out.values():
        if abs(value) > _MAX_TERM:
            raise ValueError
    if 0 in out.values():
        return {k: v for k, v in out.items() if v}
    return out


def _read(source, params):
    if (type(source) is not str or type(params) is not dict or
            not 1 <= len(source) <= 1024 or not 1 <= len(params) <= 64 or
            not source.isascii() or not source.isprintable() or "^" in source):
        return None
    # Accept names starting with a lowercase letter or all-capital
    # constants. Exclude keywords and builtins from parameter binding.
    for name, value in params.items():
        if (type(name) is not str or not name.isascii() or not name.isidentifier()
                or not name[0].isalpha() or not (name[0].islower() or name.isupper())
                or name in {
                    "x", "and", "as", "assert", "async",
                    "await", "break", "class", "continue", "def", "del", "elif",
                    "else", "except", "finally", "for", "from", "global", "if",
                    "import", "in", "is", "lambda", "nonlocal", "not", "or",
                    "pass", "raise", "return", "try", "while", "with", "yield",
                    "abs", "aiter", "all", "any", "anext", "ascii", "bin",
                    "bool", "breakpoint", "bytearray", "bytes", "callable",
                    "chr", "classmethod", "compile", "complex", "copyright",
                    "credits", "delattr", "dict", "dir", "divmod", "enumerate",
                    "eval", "exec", "exit", "filter", "float", "format",
                    "frozenset", "getattr", "globals", "hasattr", "hash",
                    "help", "hex", "id", "input", "int", "isinstance",
                    "issubclass", "iter", "len", "license", "list", "locals",
                    "map", "max", "memoryview", "min", "next", "object", "oct",
                    "open", "ord", "pow", "print", "property", "quit", "range",
                    "repr", "reversed", "round", "set", "setattr", "slice",
                    "sorted", "staticmethod", "str", "sum", "super", "tuple",
                    "type", "vars", "zip"
                } or type(value) is not int or abs(value) > 10**15):
            return None
    if not 0 <= params["n"] <= 10**15:
        return None

    # Mark adjacent stars first. Splitting only after the replacements
    # keeps separated stars, slashes, names and digits distinct.
    tokens = (source.replace("**", " ^ ").replace("//", " // ")
              .replace("(", " ( ").replace(")", " ) ").replace("*", " * ")
              .replace("+", " + ").replace("-", " - ").split())
    if (tokens[:2] != ["sum", "("] or
            tokens[-8:] != ["for", "x", "in", "range", "(", "n", ")", ")"]):
        return None
    end = len(tokens) - 8
    # Every non-parenthesis body token represents one expression node.
    # Conservatively limit redundant grouping as well.
    pairs = tokens.count("(") - 2
    if pairs > 96 or end - 2 - 2*pairs > 191:
        return None

    used = {"n"}
    pos = 2
    line = None

    def parse(minimum):
        nonlocal pos, line
        token = tokens[pos]
        pos += 1
        depth, rounded = 1, False
        if token in ("+", "-"):
            left, depth, rounded = parse(3)
            depth += 1
            if token == "-":
                left = {k: -v for k, v in left.items()}
        else:
            if token == "(":
                left, depth, rounded = parse(1)
                if tokens[pos] != ")":
                    raise ValueError
                pos += 1
            elif token == "x":
                left = {4: 1}
            else:
                if token.isdecimal():
                    if len(token) > 16 or (len(token) > 1 and token[0] == "0"):
                        raise ValueError
                    value = int(token)
                    if value > 10**15:
                        raise ValueError
                else:
                    if token == "n":
                        raise ValueError
                    value = params[token]
                    used.add(token)
                left = {0: value} if value else {}

            # Power binds before unary signs. Parentheses can surround
            # the exponent, but its only operand must be a literal.
            if tokens[pos] == "^":
                pos += 1
                start = pos
                while tokens[pos] == "(":
                    pos += 1
                groups = pos - start
                exponent = tokens[pos]
                pos += 1
                for _ in range(groups):
                    if tokens[pos] != ")":
                        raise ValueError
                    pos += 1
                depth += 1
                if exponent == "0":
                    left = {0: 1}
                elif exponent in ("2", "3"):
                    square = _product(left, left)
                    left = square if exponent == "2" else _product(square, left)
                elif exponent != "1":
                    raise ValueError

        while True:
            op = tokens[pos]
            if op in ("+", "-"):
                rank = 1
            elif op in ("*", "//"):
                rank = 2
            else:
                break
            if rank < minimum:
                break
            pos += 1
            right, other, has_floor = parse(rank + 1)
            depth = 1 + max(depth, other)
            rounded = rounded or has_floor
            if op == "//":
                # The flag survives cancellation and zero powers.
                if rounded or left.keys() - {0, 4} or right.keys() != {0}:
                    raise ValueError
                a, b, d = left.get(4, 0), left.get(0, 0), right[0]
                if d <= 0 or max(abs(a), abs(b), d) > 10**15:
                    raise ValueError
                if line is None:
                    line = a, b, d
                elif line[0]*d != a*line[2] or line[1]*d != b*line[2]:
                    raise ValueError
                left, rounded = {5: 1}, True
            elif op == "*":
                left = _product(left, right)
            else:
                sign = 1 if op == "+" else -1
                for key, value in right.items():
                    total = left.get(key, 0) + sign*value
                    if abs(total) > _MAX_TERM:
                        raise ValueError
                    if total:
                        left[key] = total
                    else:
                        del left[key]
        return left, depth, rounded

    try:
        poly, depth, _ = parse(1)
    finally:
        # Release the recursive closure and its input without waiting for GC.
        del parse
    if pos != end or depth > 24 or line is None or len(used) != len(params):
        return None
    if any(abs(value) > 10**6 for value in poly.values()):
        return None
    weights = tuple(poly.get(k, 0) for k in (0, 4, 5, 8, 9, 10, 12, 13, 14, 15))
    return params["n"], *line, weights


def read(source, params):
    """Return the exact rounded coefficients or None for the full reader."""
    try:
        return _read(source, params)
    except (ValueError, TypeError, KeyError, IndexError, RecursionError):
        return None
