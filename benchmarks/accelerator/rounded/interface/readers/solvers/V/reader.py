"""Read a compact rounded sum, leaving other spellings to the full reader."""

_INTERMEDIATE = 10**60


# A monomial's key is 4 * total degree + power of y. Keys add under
# multiplication. Any product of degree four or higher has key >= 16.
def _put(out, key, amount):
    value = out.get(key, 0) + amount
    if abs(value) > _INTERMEDIATE:
        raise ValueError
    if value:
        out[key] = value
    else:
        out.pop(key, None)


def _multiply(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            if i + j >= 16:
                raise ValueError
            _put(out, i + j, a * b)
    return out


def _floor(left, right, lines, previous):
    # Track syntax even when a nested floor's coefficient canceled to zero.
    if len(lines) != previous or any(k not in (0, 4) for k in left):
        raise ValueError
    a, b, d = left.get(4, 0), left.get(0, 0), right.get(0, 0)
    if len(right) != 1 or d <= 0 or max(abs(a), abs(b), d) > 10**15:
        raise ValueError
    if lines:
        p, q, r = lines[0]
        if a * r != p * d or b * r != q * d:
            raise ValueError
    lines.append((a, b, d))
    return {5: 1}


def _atom(word, params, used):
    if word == "x":
        return {4: 1}
    if word.isdecimal():
        if len(word) > 16 or len(word) > 1 and word[0] == "0":
            raise ValueError
        value = int(word)
    else:
        # Use lowercase names only. Exclude the bound, language keywords
        # and builtin names even if the caller omitted its parameter check.
        if (not word[0].isalpha() or not word.islower()
                or not word.isidentifier() or word not in params):
            raise ValueError
        if word in {
            "n", "and", "as", "assert", "async", "await", "break", "class",
            "continue", "def", "del", "elif", "else", "except", "finally",
            "for", "from", "global", "if", "import", "in", "is", "lambda",
            "nonlocal", "not", "or", "pass", "raise", "return", "try",
            "while", "with", "yield", "abs", "aiter", "all", "any", "anext",
            "ascii", "bin", "bool", "breakpoint", "bytearray", "bytes",
            "callable", "chr", "classmethod", "compile", "complex", "copyright",
            "credits", "delattr", "dict", "dir", "divmod", "enumerate", "eval",
            "exec", "exit", "filter", "float", "format", "frozenset", "getattr",
            "globals", "hasattr", "hash", "help", "hex", "id", "input", "int",
            "isinstance", "issubclass", "iter", "len", "license", "list",
            "locals", "map", "max", "memoryview", "min", "next", "object",
            "oct", "open", "ord", "pow", "print", "property", "quit", "range",
            "repr", "reversed", "round", "set", "setattr", "slice", "sorted",
            "staticmethod", "str", "sum", "super", "tuple", "type", "vars", "zip",
        }:
            raise ValueError
        used.add(word)
        value = params[word]
    if type(value) is not int or abs(value) > 10**15:
        raise ValueError
    return {0: value} if value else {}


def _parse(tokens, pos, minimum, params, used, lines):
    """Return the polynomial, expression height and next token index."""
    previous = len(lines)
    word = tokens[pos]
    pos += 1
    if word in ("+", "-"):
        # Unary signs bind less tightly than powers, more than products.
        left, height, pos = _parse(tokens, pos, 3, params, used, lines)
        if word == "-":
            left = {key: -value for key, value in left.items()}
        height += 1
    else:
        if word == "(":
            left, height, pos = _parse(tokens, pos, 1, params, used, lines)
            if tokens[pos] != ")":
                raise ValueError
            pos += 1
        else:
            left, height = _atom(word, params, used), 1
        if tokens[pos] == "^":
            power = tokens[pos + 1]
            if power not in ("0", "1", "2", "3"):
                raise ValueError
            if power == "0":
                left = {0: 1}
            elif power in ("2", "3"):
                square = _multiply(left, left)
                left = square if power == "2" else _multiply(square, left)
            pos += 2
            height += 1

    while height <= 24:
        op = tokens[pos]
        if op in ("+", "-"):
            rank = 1
        elif op in ("*", "//"):
            rank = 2
        else:
            break
        if rank < minimum:
            break
        right, depth, pos = _parse(tokens, pos + 1, rank + 1, params, used, lines)
        height = max(height, depth) + 1
        if op == "*":
            left = _multiply(left, right)
        elif op == "//":
            left = _floor(left, right, lines, previous)
        else:
            for key, value in right.items():
                _put(left, key, value if op == "+" else -value)
    if height > 24:
        raise ValueError
    return left, height, pos


def read(source, params):
    """Return a checked coefficient tuple or None to request normal parsing."""
    if (type(source) is not str or type(params) is not dict
            or not 1 <= len(source) <= 1024 or not 1 <= len(params) <= 64
            or not source.isascii() or not source.isprintable()
            or "^" in source or "//" not in source):
        return None
    n = params.get("n")
    if type(n) is not int or not 0 <= n <= 10**15:
        return None
    # Protect ** before separating single stars. Whitespace cannot join
    # two operators, two numbers or two pieces of an identifier.
    tokens = (source.replace("**", " ^ ").replace("//", " // ")
              .replace("*", " * ").replace("(", " ( ").replace(")", " ) ")
              .replace("+", " + ").replace("-", " - ").split())
    # Counting parentheses too is a conservative bound on body nodes.
    if (len(tokens) > 191 + 10 or tokens[:2] != ["sum", "("]
            or tokens[-8:] != ["for", "x", "in", "range", "(", "n", ")", ")"]):
        return None
    used = {"n"}
    lines = []
    try:
        poly, _, end = _parse(tokens, 2, 1, params, used, lines)
    except (ValueError, IndexError, RecursionError):
        return None
    if end != len(tokens) - 8 or not lines or len(used) != len(params):
        return None
    weights = tuple(poly.get(k, 0) for k in (0, 4, 5, 8, 9, 10, 12, 13, 14, 15))
    if any(abs(v) > 10**6 for v in weights):
        return None
    return n, *lines[0], weights
