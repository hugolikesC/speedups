"""Read a restricted sum directly into integer coefficients.

The caller checks the alphabet and parameter vocabulary. The arithmetic
parser consumes tokens in precedence order and reduces products of affine
factors without building a syntax tree. A tuple holds the coefficients
through its current degree, with lengths 1, 3, 6 and 10. Delay trimming
zero high terms until degree would otherwise overflow.
"""

_UNIT = 10**15
_BIG = 10**60
_ZERO = (0,) * 10
_X = (0, 1, 0)
_Y = (0, 0, 1)


def _add(a, b, sign):
    if len(b) == 1:
        return (a[0] + sign*b[0],) + a[1:]
    if len(a) < len(b):
        a += _ZERO[:len(b)-len(a)]
    elif len(b) < len(a):
        b += _ZERO[:len(a)-len(b)]
    if len(a) == 3:
        return a[0]+sign*b[0], a[1]+sign*b[1], a[2]+sign*b[2]
    return tuple(v + sign*w for v, w in zip(a, b))


def _trim(p):
    if len(p) == 10 and not any(p[6:]):
        p = p[:6]
    if len(p) == 6 and not any(p[3:]):
        p = p[:3]
    if len(p) == 3 and not (p[1] or p[2]):
        p = p[:1]
    return p


def _cube(p):
    # The three pure cubes bound each affine coefficient by 10**20
    # whenever the result is admissible. Its square therefore fits too.
    if len(p) > 3:
        p = _trim(p)
    if len(p) == 1:
        return (p[0]**3,)
    a, b, c = p
    aa, bb, cc = a*a, b*b, c*c
    return (a*aa, 3*b*aa, 3*c*aa, 3*a*bb, 6*a*b*c, 3*a*cc,
            b*bb, 3*c*bb, 3*b*cc, c*cc)


def _times(a, b):
    if len(a) > len(b):
        a, b = b, a
    if len(a) == 1:
        k = a[0]
        if len(b) == 1:
            return (k*b[0],)
        if len(b) == 3:
            return k*b[0], k*b[1], k*b[2]
        return tuple(k*v for v in b)
    if len(a) != 3 or len(b) > 6:
        u, v = _trim(a), _trim(b)
        if len(u) == len(a) and len(v) == len(b):
            raise ValueError
        return _times(u, v)
    r, s, t = a
    if a is b:
        return r*r, 2*r*s, 2*r*t, s*s, 2*s*t, t*t
    if len(b) == 3:
        u, v, w = b
        return r*u, r*v+s*u, r*w+t*u, s*v, s*w+t*v, t*w
    u, v, w, j, k, m = b
    return (r*u, r*v+s*u, r*w+t*u, r*j+s*v, r*k+s*w+t*v, r*m+t*w,
            s*j, s*k+t*j, s*m+t*k, t*m)


def _atom(t, i):
    # Accept harmless grouping around a single exponent or divisor.
    start = i
    while t[i] == "(":
        i += 1
    end = i + 1 + (i - start)
    if t[i+1:end] != [")"] * (i - start):
        raise ValueError
    return t[i], end


class _Reader:
    __slots__ = ("params", "grid", "used", "line", "floors")

    def __init__(self, params, grid):
        self.params = params
        self.grid = grid
        self.used = {"n", "h"} if grid else {"n"}
        self.line = False if grid else None
        self.floors = 0

    def number(self, word):
        if word in self.params:
            self.used.add(word)
            return self.params[word]
        if not word.isdecimal() or len(word) > 16 or (word[0] == "0" and len(word) > 1):
            raise ValueError
        v = int(word)
        if v > _UNIT:
            raise ValueError
        return v

    def expression(self, t, i, level):
        # The boolean result tracks a syntactic floor at the root. This
        # distinguishes a paired test from an expression using its value.
        before = self.floors
        word = t[i]
        i += 1
        root = False
        if word == "x":
            p = _X
        elif word == "y" and self.grid:
            p = _Y
        elif word == "(":
            p, i, root = self.expression(t, i, 1)
            if t[i] != ")":
                raise ValueError
            i += 1
        elif word in ("+", "-"):
            p, i, _ = self.expression(t, i, 3)
            if word == "-":
                p = tuple(-v for v in p)
        else:
            p = (self.number(word),)

        while True:
            op = t[i]
            if op == "^":
                exponent, i = t[i+1], i+2
                if exponent == "(":
                    exponent, i = _atom(t, i-1)
                if exponent not in ("2", "3") or t[i] == "^":
                    raise ValueError
                p = _times(p, p) if exponent == "2" else _cube(p)
            elif level <= 2 and op == "*":
                q, i, _ = self.expression(t, i+1, 3)
                p = _times(p, q)
            elif level <= 2 and op == "%":
                # A floor's numerator may not contain a previous floor.
                # Require a single denominator and no power on it.
                divisor, i = t[i+1], i+2
                if divisor == "(":
                    divisor, i = _atom(t, i-1)
                if (self.floors != before or self.line is False or
                        (len(p) > 3 and any(p[3:])) or t[i] == "^"):
                    raise ValueError
                d = self.number(divisor)
                a = p[1] if len(p) > 1 else 0
                if d <= 0 or abs(a) > _UNIT or abs(p[0]) > _UNIT:
                    raise ValueError
                line = a, p[0], d
                if self.line is not None and self.line != line:
                    raise ValueError
                self.line = line
                self.floors += 1
                p, root = _Y, True
                continue
            elif level == 1 and op in ("+", "-"):
                q, i, _ = self.expression(t, i+1, 2)
                p = _add(p, q, 1 if op == "+" else -1)
            else:
                return p, i, root
            root = False
            if max(p) > _BIG or min(p) < -_BIG:
                raise ValueError

    def poly(self, t, require_floor=False):
        # Each operator can increase depth by at most one.
        if len(t) > 32 and sum(v in ("+", "-", "*", "%", "^") for v in t) > 31:
            raise ValueError
        p, end, root = self.expression(t + [""], 0, 1)
        if end != len(t) or (require_floor and not root):
            raise ValueError
        return p

    def weights(self, t):
        if t is None:
            return _ZERO
        p = self.poly(t)
        if max(p) > 10**6 or min(p) < -10**6:
            raise ValueError
        return p + _ZERO[len(p):]


def _unwrap(t):
    # Strip only matching parentheses enclosing the entire condition.
    while t[0] == "(" and t[-1] == ")":
        depth = 0
        for v in t[:-1]:
            if v == "(":
                depth += 1
            elif v == ")":
                depth -= 1
                if not depth:
                    return t
        if depth != 1:
            raise ValueError
        t = t[1:-1]
    return t


def _comparison(t):
    t = _unwrap(t)
    for i, v in enumerate(t):
        if v in ("<", ">", "[", "]", "==", "!="):
            op = "<=" if v == "[" else ">=" if v == "]" else v
            return op, t[:i], t[i+1:]
    raise ValueError


def _rules(reader, condition, depth=0):
    if condition is None:
        return ()
    t = _unwrap(condition) + ["and"]
    rules = []
    start = level = 0
    for i, word in enumerate(t):
        level += (word == "(") - (word == ")")
        if word != "and" or level:
            continue
        test, start = t[start:i], i+1
        if "and" in test:
            if depth >= 23:
                raise ValueError
            rules.extend(_rules(reader, test, depth+1))
            continue
        op, left, right = _comparison(test)
        p = _add(reader.poly(left), reader.poly(right), -1)
        if op == "!=" or any(p[3:]):
            raise ValueError
        k, u, v = p[:3] if len(p) >= 3 else (p[0], 0, 0)
        if op in ("<", "<=", "=="):
            rules.append((u, v, -k - (op == "<")))
        if op in (">", ">=", "=="):
            rules.append((-u, -v, k - (op == ">")))
        if abs(u) > _UNIT or abs(v) > _UNIT or abs(rules[-1][2]) > 10**30:
            raise ValueError
    if level or len(rules) > 48:
        raise ValueError
    return tuple(rules)


def _horner(c):
    value = c[6]
    for term in (c[3], c[1], c[0]):
        if value:
            prod = ("*", value, "x")
            value = ("+", prod, term) if term else prod
        else:
            value = term
    return value


def _read(source, params):
    # The markers ^ % [ ] are outside the input alphabet. Replace double
    # operators before splitting, preserving the difference between **
    # and two separated stars. Adjacent letters and digits stay together.
    t = (source.replace("**", " ^ ").replace("//", " % ")
         .replace("<=", " [ ").replace(">=", " ] ")
         .replace("==", " == ").replace("!=", " != ")
         .replace("<", " < ").replace(">", " > ")
         .replace("(", " ( ").replace(")", " ) ").replace("*", " * ")
         .replace("+", " + ").replace("-", " - ").split())
    # Every arithmetic node owns a token. This also limits nesting.
    if len(t) > 320 or t[:2] != ["sum", "("] or t[-1] != ")":
        raise ValueError
    t.pop()
    cut = t.index("for", 2)
    n = params["n"]
    if n < 0 or t[cut:cut+7] != ["for", "x", "in", "range", "(", "n", ")"]:
        raise ValueError
    body = t[2:cut]
    tail = t[cut+7:]
    grid = tail[:7] == ["for", "y", "in", "range", "(", "h", ")"]
    if grid:
        if params["h"] < 0:
            raise ValueError
        tail = tail[7:]
    other = cond = None
    if tail:
        if tail[0] != "if":
            raise ValueError
        cond = tail[1:]
    elif not grid and "if" in body:
        body = _unwrap(body)
        i = body.index("if")
        j = body.index("else", i+1)
        body, cond, other = body[:i], body[i+1:j], body[j+1:]

    r = _Reader(params, grid)
    if grid:
        result = "grid", (n, params["h"], _rules(r, cond), r.weights(body))
    elif cond is None:
        coeff = r.weights(body)
        result = "rounded", (n, *(r.line or (0, 0, 1)), coeff)
    else:
        op, left, right = _comparison(cond)
        if "%" in cond:
            r.poly(left, True)
            first, r.line = r.line, None
            r.poly(right, True)
            second, r.line = r.line, first
            result = "paired", (n, first, op, second, r.weights(body), r.weights(other))
        else:
            r.line = False
            p = _add(r.poly(left), r.poly(right), -1)
            if any(p[4:]) or max(p) > 10**30 or min(p) < -10**30:
                raise ValueError
            k, b, _, a = (p + _ZERO)[:4]
            yes, no = _horner(r.weights(body)), _horner(r.weights(other))
            result = "rate", (n, ("if", op, a, b, k, yes, no))
    return result if len(r.used) == len(params) else None


def read(source, params):
    try:
        return _read(source, params)
    except (IndexError, KeyError, ValueError, TypeError, OverflowError, RecursionError):
        return None
