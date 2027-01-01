"""Import-free fast path for a sum of a cubic in x and one rounded line."""

# A monomial x**i * y**j has code 4*(i+j)+j. Codes add under products.
# Any product above degree three has code at least 16.
_CODES = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_MAX = 10**15
_INTERMEDIATE = 10**60
_PRECEDENCE = {"+": 1, "-": 1, "*": 2, "//": 2}


def _literal(word):
    if (len(word) > 16 or not word.isdecimal()
            or (len(word) > 1 and word[0] == "0")):
        raise ValueError
    value = int(word)
    if value > _MAX:
        raise ValueError
    return value


def _accumulate(poly, key, value):
    value += poly.get(key, 0)
    if abs(value) > _INTERMEDIATE:
        raise ValueError
    if value:
        poly[key] = value
    else:
        poly.pop(key, None)


def _product(left, right):
    out = {}
    for i, u in left.items():
        for j, v in right.items():
            if i + j >= 16:
                raise ValueError
            # Conservatively bound partial sums even before cancellation.
            _accumulate(out, i + j, u * v)
    return out


def _parse(source, params):
    n = params["n"]
    if type(n) is not int or not 0 <= n <= _MAX:
        return None

    # A caret, disallowed in the source, protects adjacent stars during
    # tokenization. Never remove spaces between parts of a token.
    words = (source.replace("**", " ^ ").replace("//", " // ")
             .replace("*", " * ").replace("+", " + ").replace("-", " - ")
             .replace("(", " ( ").replace(")", " ) ").split())
    # Charge parentheses too. Each node uses at least one body token.
    if (len(words) > 191 + 10 or words[:2] != ["sum", "("]
            or words[-8:] != ["for", "x", "in", "range", "(", "n", ")", ")"]):
        return None

    used = {"n"}
    line = None
    floors = 0
    pos = 2

    def expression(minimum):
        nonlocal pos, line, floors
        before = floors
        word = words[pos]
        pos += 1
        height = 1
        if word in ("+", "-"):
            # Unary signs bind less tightly than powers, more than products.
            left, height = expression(3)
            height += 1
            if word == "-":
                left = {k: -v for k, v in left.items()}
        else:
            if word == "(":
                left, height = expression(1)
                if words[pos] != ")":
                    raise ValueError
                pos += 1
            elif word == "x":
                left = {4: 1}
            elif word[0].isdigit():
                value = _literal(word)
                left = {0: value} if value else {}
            else:
                # Parameter names are prechecked. Also decline keywords and
                # common builtins here so they cannot double as operands.
                if not word[0].isalpha() or not word.isidentifier() or word in {
                    "n", "True", "False", "None", "and", "as", "assert", "async",
                    "await", "break", "class", "continue", "def", "del", "elif",
                    "else", "except", "finally", "for", "from", "global", "if",
                    "import", "in", "is", "lambda", "nonlocal", "not", "or",
                    "pass", "raise", "return", "try", "while", "with", "yield",
                    "sum", "range", "abs", "min", "max", "pow", "len", "round",
                    "int", "float", "divmod", "all", "any", "bool", "complex",
                }:
                    raise ValueError
                value = params[word]
                if type(value) is not int or abs(value) > _MAX:
                    raise ValueError
                used.add(word)
                left = {0: value} if value else {}

            # Only a single unparenthesized decimal exponent per atom.
            if words[pos] == "^":
                exponent = _literal(words[pos + 1])
                if exponent > 3:
                    raise ValueError
                pos += 2
                height += 1
                if exponent == 0:
                    left = {0: 1}
                elif exponent >= 2:
                    square = _product(left, left)
                    left = square if exponent == 2 else _product(square, left)

        while True:
            op = words[pos]
            rank = _PRECEDENCE.get(op, 0)
            if rank < minimum:
                return left, height
            pos += 1
            right, depth = expression(rank + 1)
            height = max(height, depth) + 1
            if op == "*":
                left = _product(left, right)
            elif op == "//":
                # A prior floor in either operand is forbidden even if its
                # polynomial contribution vanished through cancellation.
                if floors != before or left.keys() - {0, 4} or right.keys() != {0}:
                    raise ValueError
                a, b, d = left.get(4, 0), left.get(0, 0), right[0]
                if not (0 < d <= _MAX and abs(a) <= _MAX and abs(b) <= _MAX):
                    raise ValueError
                if line is None:
                    line = a, b, d
                else:
                    slope, intercept, divisor = line
                    if a * divisor != slope * d or b * divisor != intercept * d:
                        raise ValueError
                floors += 1
                left = {5: 1}
            else:
                for k, v in right.items():
                    _accumulate(left, k, v if op == "+" else -v)

    try:
        terms, height = expression(1)
    finally:
        # Release the recursive closure and its input on either path.
        del expression
    if pos != len(words) - 8 or height > 24 or line is None or len(used) != len(params):
        return None
    if any(abs(value) > 10**6 for value in terms.values()):
        return None
    return n, *line, tuple(terms.get(k, 0) for k in _CODES)


def read(source, params):
    """Return exact arguments or None for the regular reader to handle."""
    if (type(source) is not str or type(params) is not dict
            or not 1 <= len(source) <= 1024 or not 1 <= len(params) <= 64
            or not source.isascii() or not source.isprintable() or "^" in source):
        return None
    try:
        return _parse(source, params)
    except (IndexError, KeyError, ValueError, RecursionError):
        return None
