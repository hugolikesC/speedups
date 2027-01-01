"""Read bounded sums directly into polynomial coefficients.

Tokenize the caller's restricted ASCII alphabet, then use precedence
climbing without building a syntax tree. Each operand owns its sparse
coefficient dictionary. A monomial key is 4*total_degree + y_degree,
so multiplication adds keys and any sum >=16 exceeds degree three.
Comparison operands may also be whole rounded lines. A finished test
has a separate marker and can only participate in a grid conjunction.
Unsupported syntax falls through to the caller's full reader.
"""

_LIMIT = 10**15
_BIG = 10**60
_ZERO = (0, 0, 0, 0, 0, 0, 0, 0, 0, 0)


def _tokens(s):
    # The three placeholders cannot appear in an input. Preserve
    # adjacent operators before inserting spaces around single ones.
    s = s.replace("**", " ^ ").replace("//", " // ")
    s = s.replace("<=", " [ ").replace(">=", " ] ")
    s = s.replace("==", " == ").replace("!=", " != ")
    s = s.replace("<", " < ").replace(">", " > ")
    s = s.replace("(", " ( ").replace(")", " ) ")
    return s.replace("+", " + ").replace("-", " - ").replace("*", " * ").split()


def _number(token, params):
    if token[0].isdigit():
        if len(token) > 16 or not token.isdecimal() or (token[0] == "0" and len(token) > 1):
            raise ValueError
        value = int(token)
        if value > _LIMIT:
            raise ValueError
        return value
    return params[token]


def _leaf(t, i):
    # Parentheses around a divisor or exponent must enclose one atom.
    if t[i] != "(":
        return t[i], i+1
    start = i
    while t[i] == "(":
        i += 1
    value = t[i]
    for _ in range(i-start):
        i += 1
        if t[i] != ")":
            raise ValueError
    return value, i+1


def _add(p, q, sign):
    for k, v in q.items():
        v = p.get(k, 0) + sign*v
        if abs(v) > _BIG:
            raise ValueError
        if v:
            p[k] = v
        else:
            del p[k]
    return p


def _mul(p, q):
    out = {}
    for i, u in p.items():
        for j, v in q.items():
            k = i+j
            if k >= 16:
                raise ValueError
            z = out.get(k, 0) + u*v
            if abs(z) > _BIG:
                raise ValueError
            if z:
                out[k] = z
            else:
                del out[k]
    return out


def _horner(c):
    value = c[6]
    for coef in (c[3], c[1], c[0]):
        if value:
            value = ("*", value, "x")
            if coef:
                value = ("+", value, coef)
        else:
            value = coef
    return value


class _Reader:
    __slots__ = ("t", "params", "grid", "line", "rules", "pos", "testing",
                 "ops", "floors", "condition")

    def __init__(self, tokens, params, grid):
        self.t, self.params, self.grid = tokens, params, grid
        self.rules = [] if grid else None
        self.line = self.condition = None
        self.floors = 0
        self.pos = 2

    def compare(self, op, p, q):
        if op == "[":
            op = "<="
        elif op == "]":
            op = ">="
        if type(p) is tuple and type(q) is tuple:
            if self.grid or (self.line is not None and self.line != p):
                raise ValueError
            self.line = p
            self.condition = (p, op, q)
            return
        if type(p) is not dict or type(q) is not dict:
            raise ValueError
        d = _add(p, q, -1)
        x, offset = d.get(4, 0), d.get(0, 0)
        if self.grid:
            y = d.get(5, 0)
            if (op == "!=" or max(d, default=0) > 5 or abs(x) > _LIMIT
                    or abs(y) > _LIMIT):
                raise ValueError
            if op in ("<", "<=", "=="):
                self.rules.append((x, y, -offset-(op == "<")))
            if op in (">", ">=", "=="):
                self.rules.append((-x, -y, offset-(op == ">")))
            if len(self.rules) > 48 or abs(self.rules[-1][2]) > 10**30:
                raise ValueError
        else:
            if any(k not in (0, 4, 8) or abs(v) > 10**30 for k, v in d.items()):
                raise ValueError
            self.condition = (op, d.get(8, 0), x, offset)

    def expr(self, level=0):
        t, i, prior = self.t, self.pos, self.floors
        initial = i
        negative = False
        while t[i] in ("+", "-"):
            negative ^= t[i] == "-"
            i += 1
        signs = i-initial
        if signs:
            self.ops += signs
        token = t[i]
        i += 1
        if token == "(":
            self.pos = i
            p = self.expr()
            i = self.pos
            if t[i] != ")":
                raise ValueError
            i += 1
        elif token == "x":
            p = {4: 1}
        elif token == "y" and self.grid:
            p = {5: 1}
        else:
            number = _number(token, self.params)
            p = {0: number} if number else {}

        # Powers bind more tightly than leading signs.
        if t[i] == "^":
            power, i = _leaf(t, i+1)
            if type(p) is not dict or power not in ("2", "3"):
                raise ValueError
            square = _mul(p, p)
            p = square if power == "2" else _mul(square, p)
            self.ops += 1
        if signs and type(p) is not dict:
            raise ValueError
        if negative:
            for k in p:
                p[k] = -p[k]

        while True:
            op = t[i]
            if op in ("*", "//"):
                prec = 4
            elif op in ("+", "-"):
                prec = 3
            elif self.testing and op in ("<", ">", "[", "]", "==", "!="):
                prec = 2
            elif self.testing and self.grid and op == "and":
                prec = 1
            else:
                break
            if prec <= level:
                break
            if op == "//":
                # A nested floor stays forbidden even after cancellation.
                if self.grid or prior != self.floors or type(p) is not dict:
                    raise ValueError
                a, b = p.get(4, 0), p.get(0, 0)
                divisor, i = _leaf(t, i+1)
                d = _number(divisor, self.params)
                if d < 1 or max(p, default=0) > 4 or abs(a) > _LIMIT or abs(b) > _LIMIT:
                    raise ValueError
                line = (a, b, d)
                if self.testing:
                    p = line
                else:
                    if self.line is not None and self.line != line:
                        raise ValueError
                    self.line = line
                    p = {5: 1}
                self.floors += 1
                self.ops += 1
                continue
            self.pos = i+1
            q = self.expr(prec)
            i = self.pos
            if prec >= 3:
                if type(p) is not dict or type(q) is not dict:
                    raise ValueError
                self.ops += 1
                p = _mul(p, q) if op == "*" else _add(p, q, 1 if op == "+" else -1)
            elif prec == 2:
                self.compare(op, p, q)
                p = None
            elif p is not None or q is not None:
                raise ValueError
        self.pos = i
        return p

    def charge(self):
        self.testing, self.ops = False, 0
        p = self.expr()
        if self.ops > 31 or any(abs(v) > 10**6 for v in p.values()):
            raise ValueError
        get = p.get
        return (get(0, 0), get(4, 0), get(5, 0), get(8, 0), get(9, 0),
                get(10, 0), get(12, 0), get(13, 0), get(14, 0), get(15, 0))

    def test(self, start):
        self.testing, self.ops, self.pos = True, 0, start
        if self.expr() is not None or self.ops > 31:
            raise ValueError


def read(source, params):
    """Return a request or None under the caller's alphabet and parameter checks."""
    try:
        t = _tokens(source)
        # Tokens bound arithmetic nodes and parenthesis nesting. Per
        # part, at most 31 arithmetic operators imply depth at most 32.
        # Reserved words and loop variables cannot be parameter names.
        # In a successful full parse, every parameter token is consumed.
        if len(t) > 320 or (len(params) > 1 and not params.keys() <= set(t)):
            return None
        while t[0] == "(" and t[-1] == ")":
            t = t[1:-1]
        if t[:2] != ["sum", "("] or t[-1] != ")":
            return None
        n = params["n"]
        end = t.index("for")
        head = ()
        if t[2] == "(":
            # Retain one final closing parenthesis for the outer sum.
            head = t[2:end]
            groups = head.count("(")-head.count(")")
            if groups:
                if (groups < 0 or t[2:2+groups] != ["("]*groups
                        or t[-groups-1:] != [")"]*(groups+1)):
                    return None
                t = t[:2]+t[2+groups:-groups]
                end -= groups
        if n < 0 or t[end:end+7] != ["for", "x", "in", "range", "(", "n", ")"]:
            return None
        tail = end+7
        grid = t[tail] == "for"
        if grid:
            if (params["h"] < 0 or t.count("and") > 24
                    or t[tail:tail+7] != ["for", "y", "in", "range", "(", "h", ")"]):
                return None
            tail += 7
        r = _Reader(t, params, grid)
        # Permit parentheses around the entire conditional charge.
        if "if" in head:
            before = t[2:t.index("if")]
            extra = before.count("(")-before.count(")")
            if extra:
                if (extra < 0 or t[2:2+extra] != ["("]*extra
                        or t[end-extra:end] != [")"]*extra):
                    return None
                r.pos += extra
                end -= extra
        yes = r.charge()
        no = _ZERO
        if t[r.pos] == "if":
            if grid or tail != len(t)-1:
                return None
            r.test(r.pos+1)
            if t[r.pos] != "else":
                return None
            r.pos += 1
            no = r.charge()
        if r.pos != end:
            return None
        if tail != len(t)-1:
            if t[tail] != "if":
                return None
            r.test(tail+1)
            if r.pos != len(t)-1:
                return None

        if grid:
            return "grid", (n, params["h"], tuple(r.rules), yes)
        if r.condition is None:
            return "rounded", (n, *(r.line or (0, 0, 1)), yes)
        if len(r.condition) == 3:
            return "paired", (n, *r.condition, yes, no)
        if r.line is None:
            return "rate", (n, ("if", *r.condition, _horner(yes), _horner(no)))
    except (ValueError, KeyError, IndexError, TypeError, RecursionError, ArithmeticError):
        return None
    return None
