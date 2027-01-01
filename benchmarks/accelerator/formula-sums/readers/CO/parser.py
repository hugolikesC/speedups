"""A one-pass polynomial reducer for ordinary bounded sum formulas.

The caller has validated the source alphabet and parameter dictionary.
Only arithmetic and generator syntax are recognized. A rejection hands
the entire expression back to the full reader. There is no result cache.
"""

_LIMIT = 10**15
_CAP = 10**60
_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_ZERO = (0,) * 10


# Each reduction owns a sparse coefficient map. The key for x^i y^j is
# 4*(i+j)+j, so multiplication adds keys and degree four starts at 16.
def _add(left, right, sign):
    for key, value in right.items():
        coeff = left.get(key, 0)+sign*value
        if abs(coeff) > _CAP:
            raise ValueError
        if coeff:
            left[key] = coeff
        else:
            left.pop(key, None)
    return left


def _mul(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            k = i+j
            if k >= 16:
                raise ValueError
            v = out.get(k, 0)+a*b
            if abs(v) > _CAP:
                raise ValueError
            if v:
                out[k] = v
            else:
                out.pop(k, None)
    return out


def _power(p, exponent):
    # A nonzero square or cube can fit the degree limit only when its
    # base is affine. Share the three squares across all cross terms.
    if not p:
        return p
    if max(p) > 5:
        raise ValueError
    if len(p) == 1:
        key = next(iter(p))
        degree = 2 if exponent == "2" else 3
        value = p[key]**degree
        if abs(value) > _CAP:
            raise ValueError
        return {key*degree: value}
    a, b, c = p.get(0, 0), p.get(4, 0), p.get(5, 0)
    aa, bb, cc = a*a, b*b, c*c
    if exponent == "2":
        terms = (aa, 2*a*b, 2*a*c, bb, 2*b*c, cc)
    else:
        # If each pure cube fits, each base coefficient is at most
        # 10**20 in magnitude, so every intermediate square fits too.
        terms = (aa*a, 3*aa*b, 3*aa*c, 3*a*bb, 6*a*b*c, 3*a*cc,
                 bb*b, 3*bb*c, 3*b*cc, cc*c)
    if max(terms) > _CAP or min(terms) < -_CAP:
        raise ValueError
    return {k: v for k, v in zip(_ORDER, terms) if v}


def _horner(c):
    value = c[6]
    for term in (c[3], c[1], c[0]):
        if value:
            value = ("*", value, "x")
            if term:
                value = ("+", value, term)
        else:
            value = term
    return value


def read(source, params):
    """Return an exact request or decline syntax outside the fast path."""
    try:
        return _read(source, params)
    except (ValueError, LookupError, TypeError, RecursionError, ArithmeticError):
        return None


def _read(source, params):
    # Mark adjacent operator pairs before separating punctuation. These
    # markers are all outside the validated source alphabet. A stray
    # slash, exclamation mark or equals sign is never a legal operand.
    s = source.replace("**", " ^ ").replace("//", " % ")
    s = s.replace("==", " : ").replace("!=", " ~ ")
    s = s.replace("<=", " [ ").replace(">=", " ] ")
    s = s.replace("(", " ( ").replace(")", " ) ").replace("*", " * ")
    s = s.replace("+", " + ").replace("-", " - ")
    tokens = s.replace("<", " < ").replace(">", " > ").split()

    # Every arithmetic node consumes a distinct token. This cap also
    # keeps parenthesis nesting below Python's syntax limit.
    if len(tokens) > 320 or params["n"] < 0:
        return None
    stack, close = [], {}
    for pos, word in enumerate(tokens):
        if word == "(":
            stack.append(pos)
        elif word == ")":
            close[stack.pop()] = pos
    if stack:
        return None

    def trim(i, end):
        while i < end and tokens[i] == "(" and close[i] == end-1:
            i += 1
            end -= 1
        if i >= end:
            raise ValueError
        return i, end

    i, end = trim(0, len(tokens))
    if tokens[i] != "sum" or tokens[i+1] != "(" or close[i+1] != end-1:
        return None
    begin, end = trim(i+2, end-1)
    loop = tokens.index("for", begin, end)
    if tokens[loop:loop+7] != ["for", "x", "in", "range", "(", "n", ")"]:
        return None
    pos = loop+7
    used = {"n"}
    grid = tokens[pos] == "for"
    if grid:
        if (tokens[pos:pos+7] != ["for", "y", "in", "range", "(", "h", ")"]
                or params["h"] < 0):
            return None
        pos += 7
        used.add("h")
    lo, hi = trim(begin, loop)
    left = other = test = None
    if pos != end:
        if pos > end or tokens[pos] != "if":
            return None
        test = pos+1, end
    elif not grid and "if" in tokens:
        split = tokens.index("if", lo, hi)
        alt = tokens.index("else", split+1, hi)
        test, other, hi = (split+1, alt), (alt+1, hi), split

    def number(word):
        if word in params:
            used.add(word)
            return params[word]
        if len(word) <= 16 and word.isdecimal() and (word == "0" or word[0] != "0"):
            v = int(word)
            if v <= _LIMIT:
                return v
        raise ValueError

    # All rounded terms in an expression share one normalized second
    # variable. The occurrence counter catches nested floors even when
    # the offending coefficient would cancel out of the numerator.
    line, seen = None, 0

    # Precedence levels 1 and 2 are additive and multiplicative. A sign
    # reads at level 3, which leaves powers inside it and floors outside.
    # Return the reduced map, next token, tree depth and whether the
    # outermost operation is a floor division (needed for paired tests).
    def poly(i, minimum):
        nonlocal line, seen
        before = seen
        tok = tokens[i]
        i += 1
        depth, root = 1, False
        if tok == "(":
            p, i, depth, root = poly(i, 1)
            if tokens[i] != ")":
                raise ValueError
            i += 1
        elif tok == "+" or tok == "-":
            p, i, level, _ = poly(i, 3)
            depth = level+1
            if tok == "-":
                for k in p:
                    p[k] = -p[k]
        elif tok == "x":
            p = {4: 1}
        elif grid and tok == "y":
            p = {5: 1}
        else:
            v = number(tok)
            p = {0: v} if v else {}

        while True:
            if depth > 32:
                raise ValueError
            op = tokens[i]
            if op == "^" or (op == "%" and minimum <= 2):
                # Both operators require a single number on the right.
                # A following power would bind to it before this operator.
                a = i+1
                i += 2
                if tokens[a] == "(":
                    i = close[a]+1
                    a, b = trim(a, i)
                    if a+1 != b:
                        raise ValueError
                if tokens[i] == "^":
                    raise ValueError
                depth += 1
                if op == "^":
                    exponent = tokens[a]
                    if exponent not in ("2", "3"):
                        raise ValueError
                    p = _power(p, exponent)
                    root = False
                else:
                    d = number(tokens[a])
                    if grid or d < 1 or seen != before:
                        raise ValueError
                    for k, v in p.items():
                        if k > 4 or abs(v) > _LIMIT:
                            raise ValueError
                    exact = p.get(4, 0), p.get(0, 0), d
                    if line is not None and line != exact:
                        raise ValueError
                    line, p, root = exact, {5: 1}, True
                    seen += 1
            elif op == "*" and minimum <= 2:
                q, i, right, _ = poly(i+1, 3)
                p = _mul(p, q)
                depth, root = 1+max(depth, right), False
            elif minimum == 1 and op in ("+", "-"):
                q, i, right, _ = poly(i+1, 2)
                p = _add(p, q, 1 if op == "+" else -1)
                depth, root = 1+max(depth, right), False
            else:
                return p, i, depth, root

    def field(start, stop):
        nonlocal line
        line = None
        p, i, _, root = poly(start, 1)
        if i != stop:
            raise ValueError
        return p, line, root

    def comparison(start, stop):
        start, stop = trim(start, stop)
        ops = ("<", ">", "[", "]", ":", "~")
        j = start
        while j < stop and tokens[j] not in ops:
            j = close[j]+1 if tokens[j] == "(" else j+1
        if j >= stop:
            raise ValueError
        op = ("<", ">", "<=", ">=", "==", "!=")[ops.index(tokens[j])]
        p, left, pl = field(start, j)
        q, right, qr = field(j+1, stop)
        if left or right:
            if not (pl and qr):
                raise ValueError
            return op, left, right, None
        return op, None, None, _add(p, q, -1)

    def bounds(start, stop, level=0):
        if level > 24:
            raise ValueError
        start, stop = trim(start, stop)
        i = mark = start
        while i < stop:
            if tokens[i] == "and":
                bounds(mark, i, level+1)
                mark = i+1
            i = close[i]+1 if tokens[i] == "(" else i+1
        if mark != start:
            bounds(mark, stop, level+1)
            return
        op, _, _, p = comparison(start, stop)
        if op == "!=" or any(key > 5 for key in p):
            raise ValueError
        a, b, c = p.get(4, 0), p.get(5, 0), -p.get(0, 0)
        if op in ("<", "<=", "=="):
            rules.append((a, b, c-(op == "<")))
        if op in (">", ">=", "=="):
            rules.append((-a, -b, -c-(op == ">")))
        if (len(rules) > 48 or abs(a) > _LIMIT or abs(b) > _LIMIT
                or abs(rules[-1][2]) > 10**30):
            raise ValueError

    def charge(begin, end):
        p, rounded, _ = field(begin, end)
        for value in p.values():
            if abs(value) > 10**6:
                raise ValueError
        if rounded and test and rounded != left:
            raise ValueError
        return tuple(map(p.get, _ORDER, _ZERO))

    n = params["n"]
    try:
        if grid:
            rules = []
            if test:
                bounds(*test)
            result = "grid", (n, params["h"], tuple(rules), charge(lo, hi))
        elif not test:
            c = charge(lo, hi)
            result = "rounded", (n, *(line or (0, 0, 1)), c)
        else:
            op, left, right, diff = comparison(*test)
            yes = charge(lo, hi)
            no = charge(*other) if other else _ZERO
            if left:
                result = "paired", (n, left, op, right, yes, no)
            else:
                if any(k > 8 or abs(v) > 10**30 for k, v in diff.items()):
                    return None
                tree = ("if", op, diff.get(8, 0), diff.get(4, 0), diff.get(0, 0),
                        _horner(yes), _horner(no))
                result = "rate", (n, tree)
        return result if len(used) == len(params) else None
    finally:
        # Release the recursive closures, including this input's token
        # table, on every exit without waiting for cyclic collection.
        del poly, bounds
