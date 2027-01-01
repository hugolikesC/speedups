"""Read a compact rounded sum. Return None to defer anything uncertain."""

_BOUND = 10**15
_INTERMEDIATE = 10**60
# Encode x**i * y**j as i + 8*j. Even before checking degree, adding
# two exponents of x cannot carry into the exponent of y.
_ORDER = (0, 1, 8, 2, 9, 16, 3, 10, 17, 24)
_PRECEDENCE = {"+": 1, "-": 1, "*": 2, "%": 2, "^": 4}
# Parameters are prechecked. Restrict this path to lower-case initials
# or all-capital names, excluding keywords and ordinary built-in names.
_RESERVED = {
    "and", "as", "assert", "async", "await", "break", "class", "continue", "def",
    "del", "elif", "else", "except", "finally", "for", "from", "global", "if",
    "import", "in", "is", "lambda", "nonlocal", "not", "or", "pass", "raise",
    "return", "try", "while", "with", "yield", "x", "abs", "aiter", "all", "any",
    "anext", "ascii", "bin", "bool", "breakpoint", "bytearray", "bytes", "callable",
    "chr", "classmethod", "compile", "complex", "delattr", "dict", "dir", "divmod",
    "enumerate", "eval", "exec", "filter", "float", "format", "frozenset", "getattr",
    "globals", "hasattr", "hash", "help", "hex", "id", "input", "int", "isinstance",
    "issubclass", "iter", "len", "list", "locals", "map", "max", "memoryview", "min",
    "next", "object", "oct", "open", "ord", "pow", "print", "property", "range",
    "repr", "reversed", "round", "set", "setattr", "slice", "sorted", "staticmethod",
    "str", "sum", "super", "tuple", "type", "vars", "zip", "copyright", "credits",
    "exit", "license", "quit",
}


def _merge(p, key, amount):
    v = p.get(key, 0) + amount
    # Conservatively check partial products even before all cancellations.
    if abs(v) > _INTERMEDIATE:
        raise ValueError
    if v:
        p[key] = v
    else:
        p.pop(key, None)


def _product(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            k = i + j
            if (k & 7) + (k >> 3) > 3:
                raise ValueError
            _merge(out, k, a * b)
    return out


class _Reader:
    def __init__(self, tokens, params):
        self.t = tokens
        self.i = 2
        self.params = params
        self.used = {"n"}
        self.line = None

    def floor(self, top, bottom):
        d = bottom.get(0, 0)
        if len(bottom) != 1 or not 1 <= d <= _BOUND or top.keys() - {0, 1}:
            raise ValueError
        a, b = top.get(1, 0), top.get(0, 0)
        if abs(a) > _BOUND or abs(b) > _BOUND:
            raise ValueError
        if self.line is None:
            self.line = a, b, d
        else:
            u, v, w = self.line
            if u*d != a*w or v*d != b*w:
                raise ValueError
        return {8: 1}

    def parse(self, minimum=1):
        t = self.t
        word = t[self.i]
        self.i += 1
        height, rounded = 1, False
        if word == "(":
            p, height, rounded = self.parse()
            if t[self.i] != ")":
                raise ValueError
            self.i += 1
        elif word == "-" or word == "+":
            # Python binds powers more tightly than a sign.
            p, height, rounded = self.parse(3)
            height += 1
            if word == "-":
                p = {k: -v for k, v in p.items()}
        elif word == "x":
            p = {1: 1}
        else:
            if word.isdecimal():
                if len(word) > 16 or len(word) > 1 and word[0] == "0":
                    raise ValueError
                value = int(word)
                if value > _BOUND:
                    raise ValueError
            else:
                if word == "n" or word not in self.params:
                    raise ValueError
                self.used.add(word)
                value = self.params[word]
            p = {0: value} if value else {}

        while True:
            op = t[self.i]
            prec = _PRECEDENCE.get(op, 0)
            if prec < minimum:
                return p, height, rounded
            self.i += 1
            if op == "^":
                # Parentheses can enclose a literal. A second power here
                # would make the exponent a Python expression instead.
                begin = self.i
                while t[self.i] == "(":
                    self.i += 1
                pairs = self.i - begin
                exponent = t[self.i]
                self.i += 1
                for _ in range(pairs):
                    if t[self.i] != ")":
                        raise ValueError
                    self.i += 1
                if exponent not in ("0", "1", "2", "3") or t[self.i] == "^":
                    raise ValueError
                height += 1
                if exponent == "0":
                    p = {0: 1}
                elif exponent == "2":
                    p = _product(p, p)
                elif exponent == "3":
                    p = _product(_product(p, p), p)
                continue

            q, depth, other = self.parse(prec+1)
            height = 1 + max(height, depth)
            rounded = rounded or other
            if op == "%":
                # Track occurrence separately from coefficients so even
                # a cancelled or zeroth-power floor cannot nest.
                if rounded:
                    raise ValueError
                p = self.floor(p, q)
                rounded = True
            elif op == "*":
                p = _product(p, q)
            else:
                for k, v in q.items():
                    _merge(p, k, v if op == "+" else -v)


def read(source, params):
    """Accept the single range(n) wrapper and ordinary arithmetic inside."""
    if type(source) is not str or type(params) is not dict:
        return None
    if not 1 <= len(source) <= 1024 or not 1 <= len(params) <= 64:
        return None
    if not source.isascii() or not source.isprintable() or "%" in source or "^" in source:
        return None
    for name, value in params.items():
        if (type(name) is not str or not 1 <= len(name) <= 1024 or not name.isascii()
                or not name[0].isalpha() or not name.isidentifier() or name in _RESERVED
                or not (name[0].islower() or name.isupper())
                or type(value) is not int or abs(value) > _BOUND):
            return None
    if "n" not in params or params["n"] < 0:
        return None
    # Replace adjacent pairs before separating punctuation. Spaces never
    # splice names, numerals or the two halves of a compound operator.
    text = source.replace("//", " % ").replace("**", " ^ ")
    t = (text.replace("(", " ( ").replace(")", " ) ").replace("*", " * ")
         .replace("+", " + ").replace("-", " - ").split())
    if t[:2] != ["sum", "("] or t[-8:] != ["for", "x", "in", "range", "(", "n", ")", ")"]:
        return None
    # In a balanced body every non-parenthesis token is one syntax node.
    opens = t.count("(") - 2
    if opens > 96 or len(t) - 10 - 2*opens > 191:
        return None
    try:
        reader = _Reader(t, params)
        poly, depth, rounded = reader.parse()
        if reader.i != len(t)-8 or depth > 24 or not rounded or len(reader.used) != len(params):
            return None
        if any(abs(v) > 10**6 for v in poly.values()):
            return None
        return params["n"], *reader.line, tuple(poly.get(k, 0) for k in _ORDER)
    except (ValueError, IndexError, RecursionError):
        return None
