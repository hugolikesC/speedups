"""Read one bounded generator sum with a single lookahead token.

Each precedence level folds arithmetic as it reads. A monomial is keyed
by four times its total degree plus its y exponent, so multiplication
adds keys and a key of 16 or more signals excessive degree. Each new
operand owns its dictionary. No token list, syntax tree or saved plan
is needed. Unsupported syntax and conservative size limits yield None.
"""

_LIMIT = 10**15
_MAX = 10**60
_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_ZERO = (0,) * 10
_OPS = ("<", ">", "<=", ">=", "==", "!=")


def _combine(p, q, subtract):
    for k, v in q.items():
        a = p.get(k, 0)
        a = a - v if subtract else a + v
        if abs(a) > _MAX:
            raise ValueError
        if a:
            p[k] = a
        else:
            del p[k]
    return p


def _product(p, q):
    out = {}
    for i, a in p.items():
        for j, b in q.items():
            k = i + j
            if k >= 16:
                raise ValueError
            v = out.get(k, 0) + a*b
            if abs(v) > _MAX:
                raise ValueError
            if v:
                out[k] = v
            else:
                out.pop(k, None)
    return out


def _weights(p):
    if not p:
        return _ZERO
    if max(map(abs, p.values())) > 10**6:
        raise ValueError
    return tuple(map(p.get, _ORDER, _ZERO))


def _horner(c):
    v = c[6]
    for b in (c[3], c[1], c[0]):
        if v:
            v = ("*", v, "x")
            if b:
                v = ("+", v, b)
        else:
            v = b
    return v


def _grid(tests):
    rules = []
    for op, a, b in tests:
        if op == "!=" or type(a) is not dict or type(b) is not dict:
            raise ValueError
        p = _combine(a, b, True)
        u, v, w = p.pop(4, 0), p.pop(5, 0), -p.pop(0, 0)
        if p or abs(u) > _LIMIT or abs(v) > _LIMIT:
            raise ValueError
        if op in ("<", "<=", "=="):
            rules.append((u, v, w - (op == "<")))
        if op in (">", ">=", "=="):
            rules.append((-u, -v, -w - (op == ">")))
        if len(rules) > 48 or abs(rules[-1][2]) > 10**30:
            raise ValueError
    return tuple(rules)


def read(source, params):
    """Caller has already checked the source alphabet and parameter types."""
    try:
        return _read(source, params)
    except Exception:
        return None


def _read(source, params):
    n = params["n"]
    if n < 0 or not source.startswith("sum") or source[-1] != ")":
        return None
    # Each arithmetic root contributes <= 1 + twice its operator count.
    # A range call never nests inside arithmetic or a comparison.
    if len(source) > 320:
        if source.count("(") > 201 or sum(source.count(c) for c in "+-*/") > 135:
            return None
    s = source + "\0\0"
    pos = 0
    token = ""
    used = {"n"}
    tests = []
    testing = seen_y = False
    line = None
    floors = ops = 0

    def shift():
        nonlocal pos, token
        old = token
        i = pos
        while s[i] == " ":
            i += 1
        j = i + 1
        c = s[i]
        if c.isalnum() or c == "_":
            while s[j].isalnum() or s[j] == "_":
                j += 1
        elif (c in "*/" and s[j] == c) or (c in "<>!=" and s[j] == "="):
            j += 1
        token = c if j == i + 1 else s[i:j]
        pos = j
        return old

    def loop(axis, size, tail):
        nonlocal pos
        if token != "for":
            raise ValueError
        if s.startswith(tail, pos):
            pos += len(tail)
            shift()
        else:
            shift()
            for expected in (axis, "in", "range", "(", size, ")"):
                if shift() != expected:
                    raise ValueError

    def number(t):
        if t in params:
            used.add(t)
            return params[t]
        if not t.isdecimal() or len(t) > 16 or (len(t) > 1 and t[0] == "0"):
            raise ValueError
        v = int(t)
        if v > _LIMIT:
            raise ValueError
        return v

    def grouped_atom():
        # Parentheses may enclose a literal exponent or a divisor name,
        # but arithmetic producing that same value is not interchangeable.
        depth = 0
        while token == "(":
            shift()
            depth += 1
        t = shift()
        for _ in range(depth):
            if shift() != ")":
                raise ValueError
        return t

    def condition():
        nonlocal testing, ops
        testing = True
        ops = 0
        shift()
        if expr(0) is not None:
            raise ValueError
        testing = False
        ops = 0

    def expr(level):
        nonlocal floors, line, ops, seen_y
        mark = floors
        t = shift()
        if t == "(":
            p = expr(0)
            if shift() != ")":
                raise ValueError
        elif t == "x":
            p = {4: 1}
        elif t == "y":
            seen_y = True
            p = {5: 1}
        elif t in ("+", "-"):
            ops += 1
            p = expr(5)
            if type(p) is not dict:
                raise ValueError
            if t == "-":
                for k in p:
                    p[k] = -p[k]
        else:
            v = number(t)
            p = {0: v} if v else {}

        if token == "**":
            ops += 1
            shift()
            degree = grouped_atom() if token == "(" else shift()
            if degree not in ("2", "3") or token == "**" or type(p) is not dict:
                raise ValueError
            square = _product(p, p)
            p = square if degree == "2" else _product(square, p)
        # At most 31 arithmetic operators per side guarantees depth <= 32.
        if ops > 31:
            raise ValueError
        while True:
            op = token
            if op in ("+", "-"):
                prec = 3
            elif op in ("*", "//"):
                prec = 4
            elif testing and op in _OPS:
                prec = 2
            elif testing and op == "and":
                prec = 1
            else:
                break
            if prec < level:
                break
            shift()
            if prec <= 2:
                ops = 0
                q = expr(prec + 1)
                if prec == 1:
                    if p is not None or q is not None:
                        raise ValueError
                else:
                    if p is None or q is None or len(tests) >= 48:
                        raise ValueError
                    tests.append((op, p, q))
                    p = None
                continue
            ops += 1
            if ops > 31 or type(p) is not dict:
                raise ValueError
            if op == "//":
                # A test floor stays an indivisible tuple. In the charge it
                # stands for y, with exactly one shared defining line.
                d = number(grouped_atom() if token == "(" else shift())
                a, b = p.pop(4, 0), p.pop(0, 0)
                if p or floors != mark or d <= 0 or abs(a) > _LIMIT or abs(b) > _LIMIT:
                    raise ValueError
                floors += 1
                rounded = (a, b, d)
                if testing:
                    p = rounded
                else:
                    if line is not None and line != rounded:
                        raise ValueError
                    line = rounded
                    p = {5: 1}
            else:
                q = expr(prec + 1)
                if type(q) is not dict:
                    raise ValueError
                p = _product(p, q) if op == "*" else _combine(p, q, op == "-")
        if level == 0 and token == "if" and not testing and not tests:
            condition()
            if shift() != "else":
                raise ValueError
            return p, expr(0)
        return p

    try:
        if s.startswith("sum("):
            pos = 4
            shift()
        else:
            shift()
            if shift() != "sum" or shift() != "(":
                return None
        charge = expr(0)
        other = {}
        if type(charge) is tuple:
            charge, other = charge
        loop("x", "n", " x in range(n)")
        grid = token == "for"
        if grid:
            if tests or params["h"] < 0:
                return None
            loop("y", "h", " y in range(h)")
            used.add("h")
        if token == "if" and not tests:
            condition()
    finally:
        # Break the recursive closure cycle on both success and failure.
        del expr
    if token != ")" or pos != len(source) or used != params.keys():
        return None
    if grid:
        if floors:
            return None
        # Beyond 24 tests, bound conjunction depth by the outer 'and'
        # plus grouping pairs (exclude sum and two ranges). Reserve space
        # for up to 98 arithmetic roots instead of the usual 50.
        if len(tests) > 24 and (source.count("(") > 26 or
                sum(source.count(c) for c in "+-*/") > 111):
            return None
        return "grid", (n, params["h"], _grid(tests), _weights(charge))
    if seen_y or len(tests) > 1:
        return None
    yes = _weights(charge)
    if not tests:
        return "rounded", (n, *(line or (0, 0, 1)), yes)
    op, a, b = tests[0]
    no = _weights(other)
    if type(a) is tuple:
        if type(b) is not tuple or (line is not None and line != a):
            return None
        return "paired", (n, a, op, b, yes, no)
    if line is not None or type(b) is not dict:
        return None
    p = _combine(a, b, True)
    u, v, w = p.pop(8, 0), p.pop(4, 0), p.pop(0, 0)
    if p or max(abs(u), abs(v), abs(w)) > 10**30:
        return None
    return "rate", (n, ("if", op, u, v, w, _horner(yes), _horner(no)))
