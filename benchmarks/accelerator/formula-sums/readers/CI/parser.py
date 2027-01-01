"""Import-free reader for a bounded subset of the four sum forms.

Group parentheses before splitting generators, conditions or arithmetic.
A polynomial is a fresh sparse mapping from i + 8*j to the coefficient
of x**i y**j. Two valid keys add without carry even if their product must
be rejected. There are no imports or retained expression plans.
"""

_ORDER = (0, 1, 8, 2, 9, 16, 3, 10, 17, 24)
_LIM = 10**15
_BIG = 10**60


def _groups(source):
    # These six placeholders are outside the caller's character set.
    # Protect compound tokens before isolating single punctuation marks.
    words = (source.replace("**", " ^ ").replace("//", " % ")
             .replace("<=", " [ ").replace(">=", " ] ")
             .replace("==", " ~ ").replace("!=", " # ")
             .replace("(", " ( ").replace(")", " ) ")
             .replace("+", " + ").replace("-", " - ").replace("*", " * ")
             .replace("<", " < ").replace(">", " > ").split())
    # Every counted arithmetic node consumes at least one token.
    if len(words) > 320:
        # Large conjunctions may contain more punctuation than arithmetic.
        # Stay safely below the Python parser's parenthesis nesting limit.
        syntax = ("(", ")", "and", "for", "in", "range", "sum", "if", "else",
                  "<", ">", "[", "]", "~", "#")
        if words.count("(") > 190 or sum(w not in syntax for w in words) > 320:
            raise ValueError
    outer = []
    row = []
    for word in words:
        if word == "(":
            outer.append(row)
            row = []
        elif word == ")":
            if not row:
                raise ValueError
            outer[-1].append(row)
            row = outer.pop()
        else:
            row.append(word)
    if outer:
        raise ValueError
    return row


def _strip(row):
    while len(row) == 1 and type(row[0]) is list:
        row = row[0]
    return row


def _atom(word):
    if type(word) is list:
        word, = _strip(word)
    return word


def _add(p, q, sign):
    for k, b in q.items():
        v = p.get(k, 0) + sign * b
        if abs(v) > _BIG:
            raise ValueError
        if v:
            p[k] = v
        else:
            p.pop(k, None)
    return p


def _mul(p, q):
    out = {}
    for i, a in p.items():
        for j, b in q.items():
            k = i + j
            if k not in _ORDER:
                raise ValueError
            v = out.get(k, 0) + a * b
            if abs(v) > _BIG:
                raise ValueError
            if v:
                out[k] = v
            else:
                out.pop(k, None)
    return out


def _tree(c):
    node = c[6]
    for k in (3, 1, 0):
        if not node:
            node = c[k]
        else:
            node = ("*", node, "x")
            if c[k]:
                node = ("+", node, c[k])
    return node


def _read(source, params):
    root = _strip(_groups(source))
    if len(root) != 2 or root[0] != "sum" or type(root[1]) is not list:
        return None
    gen = _strip(root[1])
    start = gen.index("for")
    if gen[start:start+4] != ["for", "x", "in", "range"]:
        return None
    if type(gen[start+4]) is not list or _atom(gen[start+4]) != "n":
        return None
    n = params["n"]
    if n < 0:
        return None
    used = {"n"}
    tail = start + 5
    grid = tail < len(gen) and gen[tail] == "for"
    if grid:
        if gen[tail:tail+4] != ["for", "y", "in", "range"]:
            return None
        if type(gen[tail+4]) is not list or _atom(gen[tail+4]) != "h":
            return None
        tail += 5
        height = params["h"]
        if height < 0:
            return None
        used.add("h")

    body = _strip(gen[:start])
    test = other = None
    if tail < len(gen):
        if gen[tail] != "if":
            return None
        test = gen[tail+1:]
    if "if" in body:
        if grid or test is not None:
            return None
        split, end = body.index("if"), body.index("else")
        if end <= split:
            return None
        body, test, other = body[:split], body[split+1:end], body[end+1:]

    line = None

    def number(word):
        if word in params:
            used.add(word)
            return params[word]
        if len(word) > 16 or not word.isdecimal() or (word[0] == "0" and len(word) > 1):
            raise ValueError
        v = int(word)
        if v > _LIM:
            raise ValueError
        return v

    def poly(row, lo, hi, mode, depth):
        # Mode 0 forbids floors, 1 admits the charge's shared line,
        # 2 admits a single floor as the whole side of a comparison.
        nonlocal line
        if depth > 32 or lo >= hi:
            raise ValueError
        while hi == lo + 1:
            word = row[lo]
            if type(word) is list:
                row = word
                lo, hi = 0, len(row)
                continue
            if word == "x":
                return {1: 1}
            if word == "y" and grid:
                return {8: 1}
            v = number(word)
            return {0: v} if v else {}

        # Split at the last weakest binary operator. Leading signs
        # bind below ** and above * and //. Power exponents are literals.
        product = -1
        for j in range(hi - 2, lo, -1):
            tok = row[j]
            if tok == "+" or tok == "-":
                if row[j-1] not in ("+", "-", "*", "%", "^"):
                    a = poly(row, lo, j, mode, depth+1)
                    b = poly(row, j+1, hi, mode, depth+1)
                    return _add(a, b, 1 if tok == "+" else -1)
            elif product < 0 and (tok == "*" or tok == "%"):
                product = j
        if product >= 0:
            if row[product] == "*":
                return _mul(poly(row, lo, product, mode, depth+1),
                            poly(row, product+1, hi, mode, depth+1))
            if grid or not mode or hi != product+2 or (mode == 2 and depth != 1):
                raise ValueError
            numer = poly(row, lo, product, 0, depth+1)
            d = number(_atom(row[product+1]))
            if d <= 0:
                raise ValueError
            for k, v in numer.items():
                if k > 1 or abs(v) > _LIM:
                    raise ValueError
            spec = numer.get(1, 0), numer.get(0, 0), d
            if mode == 2:
                return spec
            if line is not None and line != spec:
                raise ValueError
            line = spec
            return {8: 1}

        sign = row[lo]
        if sign == "+" or sign == "-":
            p = poly(row, lo+1, hi, mode, depth+1)
            return p if sign == "+" else {k: -v for k, v in p.items()}
        if hi == lo+3 and row[lo+1] == "^":
            exponent = _atom(row[lo+2])
            if exponent not in ("2", "3"):
                raise ValueError
            p = poly(row, lo, lo+1, mode, depth+1)
            sq = _mul(p, p)
            return sq if exponent == "2" else _mul(sq, p)
        raise ValueError

    def weights(row):
        if row is None:
            return (0,) * 10
        p = poly(row, 0, len(row), 1, 1)
        for v in p.values():
            if abs(v) > 10**6:
                raise ValueError
        g = p.get
        return (g(0, 0), g(1, 0), g(8, 0), g(2, 0), g(9, 0),
                g(16, 0), g(3, 0), g(10, 0), g(17, 0), g(24, 0))

    def compare(row):
        row = _strip(row)
        mode = 0 if grid else 2
        for j, tok in enumerate(row):
            if tok in ("<", ">", "[", "]", "~", "#"):
                op = ("<", ">", "<=", ">=", "==", "!=")[
                    ("<", ">", "[", "]", "~", "#").index(tok)]
                a = poly(row, 0, j, mode, 1)
                b = poly(row, j+1, len(row), mode, 1)
                return op, a, b
        raise ValueError

    try:
        if grid:
            bounds = []

            def collect(row, level):
                if level > 24:
                    raise ValueError
                row = _strip(row)
                if "and" in row:
                    start = 0
                    for j, tok in enumerate(row):
                        if tok == "and":
                            collect(row[start:j], level+1)
                            start = j + 1
                    collect(row[start:], level+1)
                    return
                op, a, b = compare(row)
                p = _add(a, b, -1)
                if op == "!=":
                    raise ValueError
                for k in p:
                    if k not in (0, 1, 8):
                        raise ValueError
                u, v, w = p.get(1, 0), p.get(8, 0), -p.get(0, 0)
                if op in ("<", "<=", "=="):
                    bounds.append((u, v, w - (op == "<")))
                if op in (">", ">=", "=="):
                    bounds.append((-u, -v, -w - (op == ">")))
                if (len(bounds) > 48 or abs(u) > _LIM or abs(v) > _LIM
                        or abs(bounds[-1][2]) > 10**30):
                    raise ValueError

            if test is not None:
                collect(test, 0)
            result = "grid", (n, height, tuple(bounds), weights(body))
        elif test is None:
            coefficients = weights(body)
            result = "rounded", (n, *(line or (0, 0, 1)), coefficients)
        else:
            op, a, b = compare(test)
            if type(a) is tuple and type(b) is tuple:
                line = a
                result = "paired", (n, a, op, b, weights(body), weights(other))
            elif type(a) is dict and type(b) is dict:
                p = _add(a, b, -1)
                for k, v in p.items():
                    if k > 2 or abs(v) > 10**30:
                        return None
                yes, no = _tree(weights(body)), _tree(weights(other))
                if line is not None:
                    return None
                result = "rate", (n, ("if", op, p.get(2, 0), p.get(1, 0), p.get(0, 0), yes, no))
            else:
                return None
        return result if len(used) == len(params) else None
    finally:
        # Break self-references of the two local recursive functions so
        # even a declined request releases its parameter table immediately.
        poly = collect = None


def read(source, params):
    """Decline a formula outside the supported grammar or numeric limits."""
    try:
        return _read(source, params)
    except (ValueError, KeyError, IndexError, TypeError, RecursionError, OverflowError):
        return None
