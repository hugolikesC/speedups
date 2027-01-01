"""A small, import-free reader for sums with one rounded affine quantity."""


# Encode x^i*y^j as 4*(i+j)+j. Multiplication adds codes. Every product
# of degree four or higher has code >= 16, even before like terms combine.
_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_RANK = {"+": 1, "-": 1, "*": 2, "//": 2}
_LIMIT = 10**15
_INTERMEDIATE = 10**60


def _product(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            k = i + j
            if k >= 16:
                raise ValueError
            # Apply the magnitude bound even to partial products that
            # might cancel later. Those rare inputs can use the full reader.
            value = out.get(k, 0) + a*b
            if abs(value) > _INTERMEDIATE:
                raise ValueError
            if value:
                out[k] = value
            else:
                out.pop(k, None)
    return out


def _add(left, right, sign):
    # Each operand has its own dictionary. Drop zeros before checking
    # the degree of a later product or the shape of a numerator.
    for k, v in right.items():
        value = left.get(k, 0) + sign*v
        if abs(value) > _INTERMEDIATE:
            raise ValueError
        if value:
            left[k] = value
        else:
            left.pop(k, None)


def _round(numerator, divisor, lines):
    if len(divisor) != 1 or any(k not in (0, 4) for k in numerator):
        raise ValueError
    a, b, d = numerator.get(4, 0), numerator.get(0, 0), divisor.get(0, 0)
    if not 0 < d <= _LIMIT or abs(a) > _LIMIT or abs(b) > _LIMIT:
        raise ValueError
    if lines:
        p, q, r = lines[0]
        if a*r != p*d or b*r != q*d:
            raise ValueError
    lines.append((a, b, d))
    return {5: 1}


def _parameter(word):
    # Parameters arrive prechecked. Restrict this path to ordinary names
    # starting in lowercase or written in capitals, avoiding keywords,
    # builtins and the loop length without loading any support modules.
    return (word[0].isalpha() and word.isidentifier()
            and (word[0].islower() or word.isupper())
            and word not in {
                "n", "and", "as", "assert", "async", "await", "break", "class",
                "continue", "def", "del", "elif", "else", "except", "finally",
                "for", "from", "global", "if", "import", "in", "is", "lambda",
                "nonlocal", "not", "or", "pass", "raise", "return", "try",
                "while", "with", "yield", "abs", "aiter", "all", "any", "anext",
                "ascii", "bin", "bool", "breakpoint", "bytearray", "bytes",
                "callable", "chr", "classmethod", "compile", "complex", "delattr",
                "dict", "dir", "divmod", "enumerate", "eval", "exec", "filter",
                "float", "format", "frozenset", "getattr", "globals", "hasattr",
                "hash", "help", "hex", "id", "input", "int", "isinstance",
                "issubclass", "iter", "len", "list", "locals", "map", "max",
                "memoryview", "min", "next", "object", "oct", "open", "ord",
                "pow", "print", "property", "range", "repr", "reversed", "round",
                "set", "setattr", "slice", "sorted", "staticmethod", "str",
                "sum", "super", "tuple", "type", "vars", "zip", "exit", "quit",
                "copyright", "credits", "license",
            })


def _expression(tokens, i, rank, params, used, lines):
    # Parse one operand followed by operators stronger than the caller's.
    # Keep a syntactic record of floors even when a power or a zero
    # multiplier removes them from the resulting polynomial.
    before = len(lines)
    start = i
    negative = False
    while tokens[i] in ("+", "-"):
        negative ^= tokens[i] == "-"
        i += 1
    signs = i - start
    word = tokens[i]
    i += 1
    depth = 1
    if word == "(":
        left, depth, i = _expression(tokens, i, 0, params, used, lines)
        if tokens[i] != ")":
            raise ValueError
        i += 1
    elif word == "x":
        left = {4: 1}
    else:
        if word.isdecimal():
            if len(word) > 16 or (len(word) > 1 and word[0] == "0"):
                raise ValueError
            value = int(word)
        else:
            value = params[word]
            if word not in used:
                if not _parameter(word):
                    raise ValueError
                used.add(word)
        if type(value) is not int or abs(value) > _LIMIT:
            raise ValueError
        left = {0: value} if value else {}

    # Python applies the power before any leading signs. Accept just
    # one bare exponent digit. Grouping the base can introduce a new power.
    if tokens[i] == "^":
        power = tokens[i+1]
        if power == "0":
            left = {0: 1}
        elif power == "2":
            left = _product(left, left)
        elif power == "3":
            left = _product(_product(left, left), left)
        elif power != "1":
            raise ValueError
        depth += 1
        i += 2
    depth += signs
    if depth > 24:
        raise ValueError
    if negative:
        for k in left:
            left[k] = -left[k]

    while True:
        op = tokens[i]
        strength = _RANK.get(op, 0)
        if strength <= rank:
            return left, depth, i
        right, other, i = _expression(tokens, i+1, strength, params, used, lines)
        depth = max(depth, other) + 1
        if depth > 24:
            raise ValueError
        if op == "*":
            left = _product(left, right)
        elif op == "//":
            if len(lines) != before:
                raise ValueError
            left = _round(left, right, lines)
        else:
            _add(left, right, 1 if op == "+" else -1)


def read(source, params):
    """Return the exact five inputs, or None for the full reader to handle."""
    if (type(source) is not str or not 1 <= len(source) <= 1024
            or not source.isascii() or not source.isprintable() or "^" in source
            or type(params) is not dict or not 1 <= len(params) <= 64):
        return None
    n = params.get("n")
    if type(n) is not int or not 0 <= n <= _LIMIT:
        return None
    # Split operators before splitting spaces. A reserved marker shields
    # adjacent stars from the single-star pass. Spaces never fuse tokens.
    tokens = (source.replace("**", " ^ ").replace("//", " // ")
              .replace("*", " * ").replace("+", " + ").replace("-", " - ")
              .replace("(", " ( ").replace(")", " ) ").split())
    if (len(tokens) < 13 or tokens[:2] != ["sum", "("]
            or tokens[-8:] != ["for", "x", "in", "range", "(", "n", ")", ")"]):
        return None
    # Beyond the ten wrapper tokens, each operator and operand counts
    # once. Limit grouping pairs separately to bound parser recursion.
    if len(tokens) > 201:
        groups = tokens.count("(") - 2
        if groups > 120 or len(tokens) - 10 - 2*groups > 191:
            return None
    used = set()
    lines = []
    try:
        terms, _, end = _expression(tokens, 2, 0, params, used, lines)
    except (ValueError, KeyError, IndexError, RecursionError):
        return None
    if not lines or end != len(tokens)-8 or len(used)+1 != len(params):
        return None
    if any(abs(v) > 10**6 for v in terms.values()):
        return None
    return n, *lines[0], tuple(terms.get(k, 0) for k in _ORDER)
