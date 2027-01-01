"""Translate ordinary prechecked sum strings directly to arithmetic requests.

Tokenize punctuation with string operations, then reduce arithmetic while
reading it. No syntax tree or prior job is needed. The key of x^i y^j is
4*(i+j)+j. Valid keys add when multiplying, and a sum above 15 always
means excessive degree. Empty dictionaries represent zero after cancellation.
"""

_LIMIT = 10**15
_MAX = 10**60
_ZERO = (0,) * 10


def _add(p, q, sign):
    # Each parsed operand has a single owner, so reuse the left one.
    for i, a in q.items():
        v = p.get(i, 0) + sign*a
        if abs(v) > _MAX:
            raise ValueError
        if v:
            p[i] = v
        else:
            p.pop(i, None)
    return p


def _mul(p, q):
    out = {}
    for i, a in p.items():
        for j, b in q.items():
            k = i+j
            if k > 15:
                raise ValueError
            v = out.get(k, 0) + a*b
            if abs(v) > _MAX:
                raise ValueError
            if v:
                out[k] = v
            else:
                out.pop(k, None)
    return out


def _horner(p):
    value = p.get(12, 0)
    for key in (8, 4, 0):
        a = p.get(key, 0)
        if not value:
            value = a
        else:
            product = ("*", value, "x")
            value = ("+", product, a) if a else product
    return value


def _unwrap(t):
    # Remove only parentheses that cover the entire conditional or test.
    while t and t[0] == "(" and t[-1] == ")":
        depth = 0
        for i, token in enumerate(t):
            if token == "(":
                depth += 1
            elif token == ")":
                depth -= 1
                if not depth:
                    break
        if depth or i+1 != len(t):
            break
        t = t[1:-1]
    return t


def _parts(t, depth=0):
    """Only split a conjunction between complete parenthesized groups."""
    if depth > 24:
        raise ValueError
    if "and" not in t:
        yield t
        return
    t = _unwrap(t)
    level = start = 0
    for i, token in enumerate(t):
        if token == "(":
            level += 1
        elif token == ")":
            level -= 1
        elif token == "and" and not level:
            yield from _parts(t[start:i], depth+1)
            start = i+1
    if not start:
        raise ValueError
    yield from _parts(t[start:], depth+1)


class _Reader:
    __slots__ = ("params", "used", "grid", "line", "floors", "t", "i")

    def __init__(self, params, grid):
        self.params = params
        self.grid = grid
        self.used = {"n", "h"} if grid else {"n"}
        self.line = None
        self.floors = 0

    def number(self, token):
        if token.isdecimal():
            if len(token) > 16 or (len(token) > 1 and token[0] == "0"):
                raise ValueError
            v = int(token)
            if v > _LIMIT:
                raise ValueError
            return v
        v = self.params[token]
        self.used.add(token)
        return v

    def atom_after(self):
        # A divisor or exponent may have redundant parentheses, but no
        # sign, operation, or power to its right binding more tightly.
        t = self.t
        i = self.i+1
        if t[i] != "(" and t[i+1] != "^":
            self.i = i+1
            return t[i]
        while t[i] == "(":
            i += 1
        token = t[i]
        end = i+1
        for _ in range(i-self.i-1):
            if t[end] != ")":
                raise ValueError
            end += 1
        if t[end] == "^":
            raise ValueError
        self.i = end
        return token

    def arithmetic(self, level=1):
        """Binding levels are sum, product, unary sign, then literal power."""
        t = self.t
        token = t[self.i]
        self.i += 1
        before = self.floors
        exact = False
        if token == "(":
            p, exact = self.arithmetic()
            if t[self.i] != ")":
                raise ValueError
            self.i += 1
        elif token == "-" or token == "+":
            p, _ = self.arithmetic(3)
            if token == "-":
                for key in p:
                    p[key] = -p[key]
        elif token == "x":
            p = {4: 1}
        elif token == "y" and self.grid:
            p = {5: 1}
        else:
            v = self.number(token)
            p = {0: v} if v else {}

        while True:
            op = t[self.i]
            if op == "^":
                power = self.atom_after()
                if power not in ("2", "3"):
                    raise ValueError
                sq = _mul(p, p)
                p = sq if power == "2" else _mul(sq, p)
            elif level <= 2 and op == "*":
                self.i += 1
                q, _ = self.arithmetic(3)
                p = _mul(p, q)
            elif level <= 2 and op == "//":
                # A floor in the numerator is invalid even if it cancelled.
                if self.grid or self.floors != before:
                    raise ValueError
                d = self.number(self.atom_after())
                if d < 1 or any(k not in (0, 4) or abs(v) > _LIMIT for k, v in p.items()):
                    raise ValueError
                line = (p.get(4, 0), p.get(0, 0), d)
                if self.line is not None and self.line != line:
                    raise ValueError
                self.line = line
                self.floors += 1
                p = {5: 1}
                exact = True
                continue
            elif level == 1 and op in ("+", "-"):
                self.i += 1
                q, _ = self.arithmetic(2)
                p = _add(p, q, 1 if op == "+" else -1)
            else:
                return p, exact
            exact = False

    def poly(self, t):
        # Operator count plus one bounds arithmetic depth. The input-wide
        # token budget also bounds the total number of arithmetic nodes.
        if len(t) > 32 and sum(t.count(op) for op in ("+", "-", "*", "//", "^")) > 31:
            raise ValueError
        self.t = t + [""]
        self.i = 0
        p, exact = self.arithmetic()
        if self.i != len(t):
            raise ValueError
        return p, exact

    def weights(self, t, rate=False):
        if t is None:
            return 0 if rate else _ZERO
        p, _ = self.poly(t)
        if any(abs(a) > 10**6 for a in p.values()):
            raise ValueError
        if rate:
            return _horner(p)
        get = p.get
        return (get(0, 0), get(4, 0), get(5, 0), get(8, 0), get(9, 0),
                get(10, 0), get(12, 0), get(13, 0), get(14, 0), get(15, 0))

    def test(self, t):
        t = _unwrap(t)
        for i, op in enumerate(t):
            if op in ("<", ">", "{", "}", "==", "!="):
                break
        else:
            raise ValueError
        if op == "{":
            op = "<="
        elif op == "}":
            op = ">="
        left, lfloor = self.poly(t[:i])
        first = self.line
        self.line = None
        right, rfloor = self.poly(t[i+1:])
        if first is not None or self.line is not None:
            if not (lfloor and rfloor):
                raise ValueError
            # Only the first line can subsequently occur in the charge.
            other, self.line = self.line, first
            return op, None, other
        return op, _add(left, right, -1), None

    def rules(self, tests):
        if tests is None:
            return ()
        out = []
        for part in _parts(tests):
            op, p, _ = self.test(part)
            if op == "!=" or any(k > 5 for k in p):
                raise ValueError
            a, b, c = p.get(4, 0), p.get(5, 0), -p.get(0, 0)
            if op in ("<", "<=", "=="):
                out.append((a, b, c - (op == "<")))
            if op in (">", ">=", "=="):
                out.append((-a, -b, -c - (op == ">")))
            if len(out) > 48 or abs(a) > _LIMIT or abs(b) > _LIMIT or abs(out[-1][2]) > 10**30:
                raise ValueError
        return tuple(out)


def read(source, params):
    """Return None if a formula needs the full reader."""
    try:
        # The caller's alphabet excludes the three marker characters.
        # Separate compound operators before handling single characters.
        if "^" in source or "{" in source or "}" in source:
            return None
        t = (source.replace("**", " ^ ").replace("//", " // ")
             .replace("<=", " { ").replace(">=", " } ")
             .replace("==", " == ").replace("!=", " != ")
             .replace("<", " < ").replace(">", " > ")
             .replace("(", " ( ").replace(")", " ) ")
             .replace("+", " + ").replace("-", " - ").replace("*", " * ").split())
        if len(t) > 320:
            return None
        if t[0] == "(":
            t = _unwrap(t)
        if t[:2] != ["sum", "("] or t[-1] != ")":
            return None
        if t[2] == "(" and t[-2] == ")" and t[-3] == ")":
            t = t[:2] + _unwrap(t[2:-1]) + [")"]
        i = t.index("for")
        n = params["n"]
        if n < 0 or t[i:i+7] != ["for", "x", "in", "range", "(", "n", ")"]:
            return None
        charge = t[2:i]
        i += 7
        grid = t[i] == "for"
        if grid:
            if params["h"] < 0 or t[i:i+7] != ["for", "y", "in", "range", "(", "h", ")"]:
                return None
            i += 7
        cond = other = None
        if i != len(t)-1:
            if t[i] != "if":
                return None
            cond = t[i+1:-1]
        elif not grid and "if" in charge:
            charge = _unwrap(charge)
            a, b = charge.index("if"), charge.index("else")
            if a >= b:
                return None
            charge, cond, other = charge[:a], charge[a+1:b], charge[b+1:]

        parser = _Reader(params, grid)
        if grid:
            result = "grid", (n, params["h"], parser.rules(cond), parser.weights(charge))
        elif cond is None:
            weights = parser.weights(charge)
            result = "rounded", (n, *(parser.line or (0, 0, 1)), weights)
        else:
            op, test, second = parser.test(cond)
            yes = parser.weights(charge, second is None)
            no = parser.weights(other, second is None)
            if second is not None:
                result = "paired", (n, parser.line, op, second, yes, no)
            else:
                if parser.line is not None or any(k not in (0, 4, 8) or abs(v) > 10**30
                                                  for k, v in test.items()):
                    return None
                result = "rate", (n, ("if", op, test.get(8, 0), test.get(4, 0),
                                      test.get(0, 0), yes, no))
        return result if len(parser.used) == len(params) else None
    except (IndexError, KeyError, ValueError, RecursionError):
        return None
