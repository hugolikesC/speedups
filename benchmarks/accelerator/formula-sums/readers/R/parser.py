"""Read a subset of single-line integer sums without building a syntax tree.

The caller has checked the source alphabet, parameter names and input limits.
Split operators before splitting whitespace, reserving four characters that
cannot occur in the input. Match parentheses once. Arithmetic scans from the
right, jumping over closed groups to find the last low-precedence operator.
Each accepted subtree is immediately reduced to a sparse polynomial.
"""

_MAX = 10**60


def _add(p, q, sign):
    # Every expression owns its result, so the left operand is disposable.
    for k, v in q.items():
        z = p.get(k, 0) + sign * v
        if abs(z) > _MAX:
            raise ValueError
        if z:
            p[k] = z
        else:
            p.pop(k, None)
    return p


def _mul(p, q):
    # Encode x**i * y**j as 4*(i+j)+j. Adding keys multiplies monomials
    # and a key >= 16 detects degree overflow before any possible alias.
    out = {}
    for i, u in p.items():
        for j, v in q.items():
            k = i + j
            if k >= 16:
                raise ValueError
            z = out.get(k, 0) + u * v
            if abs(z) > _MAX:
                raise ValueError
            if z:
                out[k] = z
            else:
                out.pop(k, None)
    return out


def _horner(p):
    result = p[6]
    for k in (3, 1, 0):
        if result:
            result = ("*", result, "x")
            if p[k]:
                result = ("+", result, p[k])
        else:
            result = p[k]
    return result


class _Formula:
    __slots__ = ("t", "mate", "params", "used", "grid", "line")

    def __init__(self, s, params):
        # Never interpret a literal placeholder as an operator, even if
        # the caller omits the alphabet check when testing this component.
        if "^" in s or "%" in s or "[" in s or "]" in s:
            raise ValueError
        s = s.replace("(", " ( ").replace(")", " ) ")
        s = s.replace("+", " + ").replace("-", " - ")
        if "*" in s:
            s = s.replace("**", " ^ ").replace("*", " * ")
        if "/" in s:
            s = s.replace("//", " % ")
        if "=" in s:
            s = s.replace("<=", " [ ").replace(">=", " ] ")
            s = s.replace("==", " == ").replace("!=", " != ")
        t = s.replace("<", " < ").replace(">", " > ").split()
        # Each polynomial node consumes a separate token. This conservative
        # budget also keeps parenthesis nesting below the Python limit.
        if len(t) > 300 or t.count("and") > 23:
            raise ValueError
        mate = [-1] * len(t)
        stack = []
        for i, tok in enumerate(t):
            if tok == "(":
                stack.append(i)
            elif tok == ")":
                mate[i] = stack.pop()
        if stack or t[0] != "sum" or t[1] != "(" or mate[-1] != 1:
            raise ValueError
        self.t, self.mate = t, mate
        self.params, self.used = params, {"n"}
        self.grid, self.line = False, None

    def unwrap(self, a, b):
        while b > a and self.mate[b - 1] == a:
            a += 1
            b -= 1
        if a >= b:
            raise ValueError
        return a, b

    def number(self, token):
        if token in self.params:
            self.used.add(token)
            return self.params[token]
        if (len(token) <= 16 and token.isdecimal()
                and (len(token) == 1 or token[0] != "0")):
            v = int(token)
            if v <= 10**15:
                return v
        raise ValueError

    def expr(self, a, b, mode=0, depth=1):
        # Mode 0 forbids floors, 1 admits a common line in a charge,
        # 2 admits a floor only at the root of one comparison operand.
        if depth > 32:
            raise ValueError
        t, m = self.t, self.mate
        while b > a and m[b - 1] == a:
            a += 1
            b -= 1
        if b <= a:
            raise ValueError
        if b == a + 1:
            tok = t[a]
            if tok == "x":
                return {4: 1}
            if tok == "y" and self.grid:
                return {5: 1}
            v = self.number(tok)
            return {0: v} if v else {}

        # A leading sign or one following another operator is unary.
        # It binds more tightly than multiplication, less than a power.
        j, product, power = b - 1, -1, -1
        submode = 1 if mode == 1 else 0
        while j > a:
            op = t[j]
            if op == ")":
                j = m[j]
            elif op in ("+", "-"):
                if t[j - 1] not in ("+", "-", "*", "%", "^"):
                    p = self.expr(a, j, submode, depth + 1)
                    q = self.expr(j + 1, b, submode, depth + 1)
                    return _add(p, q, 1 if op == "+" else -1)
            elif op in ("*", "%") and product < 0:
                product = j
            elif op == "^":
                # Powers associate to the right, so split at the leftmost.
                power = j
            j -= 1

        if product >= 0:
            j = product
            if t[j] == "*":
                return _mul(self.expr(a, j, submode, depth + 1),
                            self.expr(j + 1, b, submode, depth + 1))
            if not mode or self.grid:
                raise ValueError
            p = self.expr(a, j, 0, depth + 1)
            l, r = self.unwrap(j + 1, b)
            if r != l + 1 or max(p, default=0) > 4:
                raise ValueError
            d = self.number(t[l])
            u, v = p.get(4, 0), p.get(0, 0)
            if d < 1 or abs(u) > 10**15 or abs(v) > 10**15:
                raise ValueError
            line = u, v, d
            if mode == 2:
                return line
            if self.line is not None and self.line != line:
                raise ValueError
            self.line = line
            return {5: 1}

        if t[a] in ("+", "-"):
            p = self.expr(a + 1, b, submode, depth + 1)
            if t[a] == "-":
                for k in p:
                    p[k] = -p[k]
            return p
        if power >= 0:
            l, r = self.unwrap(power + 1, b)
            if r != l + 1 or t[l] not in ("2", "3"):
                raise ValueError
            p = self.expr(a, power, submode, depth + 1)
            square = _mul(p, p)
            return square if t[l] == "2" else _mul(square, p)
        raise ValueError

    def weights(self, bounds, mode=0):
        if bounds is None:
            return (0,) * 10
        p = self.expr(bounds[0], bounds[1], mode)
        for v in p.values():
            if abs(v) > 10**6:
                raise ValueError
        get = p.get
        return (get(0, 0), get(4, 0), get(5, 0), get(8, 0), get(9, 0),
                get(10, 0), get(12, 0), get(13, 0), get(14, 0), get(15, 0))

    def comparison(self, a, b, mode):
        for i in range(a, b):
            op = self.t[i]
            if op in ("<", ">", "[", "]", "==", "!="):
                if op == "[":
                    op = "<="
                elif op == "]":
                    op = ">="
                return op, self.expr(a, i, mode), self.expr(i + 1, b, mode)
        raise ValueError

    def grid_rules(self, a, b, out):
        a, b = self.unwrap(a, b)
        j = b - 1
        while j >= a:
            if self.t[j] == ")":
                j = self.mate[j]
            elif self.t[j] == "and":
                self.grid_rules(a, j, out)
                self.grid_rules(j + 1, b, out)
                return
            j -= 1
        op, p, q = self.comparison(a, b, 0)
        p = _add(p, q, -1)
        if op == "!=" or max(p, default=0) > 5:
            raise ValueError
        u, v, w = p.get(4, 0), p.get(5, 0), -p.get(0, 0)
        if abs(u) > 10**15 or abs(v) > 10**15:
            raise ValueError
        if op in ("<", "<=", "=="):
            out.append((u, v, w - (op == "<")))
        if op in (">", ">=", "=="):
            out.append((-u, -v, -w - (op == ">")))
        if abs(out[-1][2]) > 10**30:
            raise ValueError

    def parse(self):
        t = self.t
        n = self.params["n"]
        a, end = self.unwrap(2, len(t) - 1)
        f = t.index("for", a, end)
        if n < 0 or t[f:f+7] != ["for", "x", "in", "range", "(", "n", ")"]:
            raise ValueError
        i = f + 7
        if i < end and t[i] == "for":
            if t[i:i+7] != ["for", "y", "in", "range", "(", "h", ")"]:
                raise ValueError
            h = self.params["h"]
            if h < 0:
                raise ValueError
            self.used.add("h")
            self.grid = True
            i += 7
        # An inline conditional and a final filter cannot coexist. If a
        # filter is present, the charge must parse as plain arithmetic.
        if i > end or (i < end and t[i] != "if"):
            raise ValueError
        charge, other = (a, f), None
        if self.grid:
            rules = []
            if i < end:
                self.grid_rules(i + 1, end, rules)
            return "grid", (n, h, tuple(rules), self.weights(charge))

        if i < end:
            cond = self.unwrap(i + 1, end)
        elif "if" in t:
            a, f = self.unwrap(a, f)
            mid = t.index("if", a, f)
            sep = t.index("else", mid + 1, f)
            cond = self.unwrap(mid + 1, sep)
            charge, other = (a, mid), (sep + 1, f)
        else:
            weights = self.weights(charge, 1)
            return "rounded", (n, *(self.line or (0, 0, 1)), weights)

        op, p, q = self.comparison(cond[0], cond[1], 2)
        if type(p) is tuple or type(q) is tuple:
            if type(p) is not tuple or type(q) is not tuple:
                raise ValueError
            self.line = p
            return "paired", (n, p, op, q, self.weights(charge, 1),
                              self.weights(other, 1))
        p = _add(p, q, -1)
        if max(p, default=0) > 8 or any(abs(v) > 10**30 for v in p.values()):
            raise ValueError
        return "rate", (n, ("if", op, p.get(8, 0), p.get(4, 0), p.get(0, 0),
                            _horner(self.weights(charge)), _horner(self.weights(other))))


def read(source, params):
    """Return a complete arithmetic request or decline for the full reader."""
    try:
        job = _Formula(source, params)
        result = job.parse()
        if len(job.used) == len(params):
            return result
    except (ValueError, KeyError, IndexError, TypeError, OverflowError, RecursionError):
        pass
    return None
