"""Read a subset of bounded integer sums without building a syntax tree.

The caller checks the alphabet, parameters and source length. Short sums
of signed monomials accumulate directly. A precedence parser handles the
other arithmetic, tracking tree height and the scope of every floor.
Monomial x**i*y**j has key 4*(i+j)+j. Multiplication adds keys, and a
sum of keys above 15 would exceed degree three.
"""

_SMALL = 10**15
_BOUND = 10**60
_KEYS = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_SIGNS = ("<", ">", "[", "]", ":", "~")
_REL = ("<", ">", "<=", ">=", "==", "!=")


def _tokens(s):
    # The temporary punctuation is absent from the input alphabet.
    # Replace two-character operators before isolating single ones.
    s = (s.replace("**", " ^ ").replace("//", " % ").replace("==", " : ")
         .replace("!=", " ~ ").replace("<=", " [ ").replace(">=", " ] "))
    for op in "()+-*<>":
        s = s.replace(op, " "+op+" ")
    return s.split()


def _unwrap(t):
    while t[0] == "(" and t[-1] == ")":
        depth = 0
        for op in t[1:-1]:
            if op == "(":
                depth += 1
            elif op == ")":
                if not depth:
                    return t
                depth -= 1
        if depth:
            raise ValueError
        t = t[1:-1]
    return t


def _add(p, k, v):
    v += p.get(k, 0)
    if abs(v) > _BOUND:
        raise ValueError
    if v:
        p[k] = v
    else:
        p.pop(k, None)


def _product(p, q):
    out = {}
    for i, u in p.items():
        for j, v in q.items():
            if i+j > 15:
                raise ValueError
            _add(out, i+j, u*v)
    return out


def _tree(c):
    value = c[6]
    for k in (3, 1, 0):
        if not value:
            value = c[k]
        else:
            term = ("*", value, "x")
            value = ("+", term, c[k]) if c[k] else term
    return value


class _Reader:
    def __init__(self, params, grid):
        self.params, self.grid = params, grid
        self.used = {"n", "h"} if grid else {"n"}

    def number(self, name):
        if name in self.params:
            self.used.add(name)
            return self.params[name]
        if name.isdecimal() and len(name) <= 16 and (len(name) == 1 or name[0] != "0"):
            value = int(name)
            if value <= _SMALL:
                return value
        raise ValueError

    def flat(self, t):
        # Each multiply commits before the next one. A leading minus
        # applies to the powered atom, so -x**2 has coefficient -1.
        i = key = 0
        factor = 1
        p = {}
        while True:
            token = t[i]
            i += 1
            while token in ("+", "-"):
                if token == "-":
                    factor = -factor
                token = t[i]
                i += 1
            exponent = 1
            if i < len(t) and t[i] == "^":
                if t[i+1] not in ("2", "3"):
                    raise ValueError
                exponent = int(t[i+1])
                i += 2
            if token == "x":
                key += 4*exponent
            elif token == "y" and self.grid:
                key += 5*exponent
            else:
                factor *= self.number(token)**exponent
            if (key > 15 and factor) or abs(factor) > _BOUND:
                raise ValueError
            if i == len(t):
                _add(p, key, factor)
                return p
            op = t[i]
            i += 1
            if op == "*":
                continue
            if op not in ("+", "-"):
                raise ValueError
            _add(p, key, factor)
            factor = 1 if op == "+" else -1
            key = 0

    def expression(self, minimum):
        t = self.tokens
        i, initial = self.pos, self.floors
        token = t[i]
        i += 1
        height = 1
        if token == "x":
            p = {4: 1}
        elif token == "y" and self.grid:
            p = {5: 1}
        elif token == "(":
            self.pos = i
            p, height = self.expression(1)
            i = self.pos
            if t[i] != ")":
                raise ValueError
            i += 1
        elif token in ("+", "-"):
            self.pos = i
            p, h = self.expression(3)
            height, i = h+1, self.pos
            if token == "-":
                p = {k: -v for k, v in p.items()}
        else:
            v = self.number(token)
            p = {0: v} if v else {}

        while height <= 32:
            op = t[i]
            if op == "^" or op == "%" and minimum <= 2:
                # Parentheses may surround a single literal or divisor.
                # A power on the right binds first and is not an atom.
                j = i+1
                while t[j] == "(":
                    j += 1
                arg = t[j]
                pairs = j-i-1
                i = j+1+pairs
                if t[i] == "^" or (pairs and t[j+1:i] != [")"]*pairs):
                    raise ValueError
            if op == "^":
                if arg not in ("2", "3"):
                    raise ValueError
                q = _product(p, p)
                p = q if arg == "2" else _product(q, p)
                height += 1
            elif op == "%" and minimum <= 2:
                # The numerator cannot itself contain a rounded value,
                # even if the inner occurrence cancelled algebraically.
                if self.grid or self.floors != initial:
                    raise ValueError
                d = self.number(arg)
                if d < 1 or any(k > 4 or abs(v) > _SMALL for k, v in p.items()):
                    raise ValueError
                line = (p.get(4, 0), p.get(0, 0), d)
                if self.line is not None and line != self.line:
                    raise ValueError
                self.line = line
                height += 1
                self.floor_height = height
                self.floors += 1
                p = {5: 1}
            else:
                prec = 2 if op == "*" else 1 if op in ("+", "-") else 0
                if prec < minimum:
                    self.pos = i
                    return p, height
                self.pos = i+1
                q, h = self.expression(prec+1)
                i, height = self.pos, max(height, h)+1
                if op == "*":
                    p = _product(p, q)
                else:
                    for k, v in q.items():
                        _add(p, k, v if op == "+" else -v)
        raise ValueError

    def poly(self, t, test=False):
        self.line = None
        if len(t) <= 32 and "(" not in t and "%" not in t:
            return self.flat(t)
        self.tokens, self.pos, self.floors = t+[""], 0, 0
        p, h = self.expression(1)
        if self.pos != len(t):
            raise ValueError
        # A comparison with a floor needs that exact operator at the
        # root. Any enclosing arithmetic strictly increases its height.
        if test and self.line and (self.floors != 1 or h != self.floor_height):
            raise ValueError
        return p

    def comparison(self, tokens):
        t = _unwrap(tokens)
        for i, token in enumerate(t):
            if token in _SIGNS:
                op = _REL[_SIGNS.index(token)]
                p = self.poly(t[:i], True)
                left = self.line
                q = self.poly(t[i+1:], True)
                if left or self.line:
                    if not (left and self.line):
                        raise ValueError
                    return op, left, self.line
                for k, v in q.items():
                    _add(p, k, -v)
                return op, p, None
        raise ValueError

    def cost(self, t, line=None, allow_new=False):
        if t is None:
            return (0,)*10
        p = self.poly(t)
        if self.line and not allow_new and line != self.line:
            raise ValueError
        if any(abs(v) > 10**6 for v in p.values()):
            raise ValueError
        return tuple(p.get(k, 0) for k in _KEYS)

    def grid_rules(self, t, depth=0, rules=None):
        if t is None:
            return ()
        if depth > 24:
            raise ValueError
        if rules is None:
            rules = []
        t = _unwrap(t)
        if "and" in t:
            level = start = 0
            for i, word in enumerate(t+["and"]):
                level += (word == "(") - (word == ")")
                if word == "and" and level == 0:
                    self.grid_rules(t[start:i], depth+1, rules)
                    start = i+1
            if level or start != len(t)+1:
                raise ValueError
        else:
            op, p, _ = self.comparison(t)
            if op == "!=" or any(k > 5 for k in p):
                raise ValueError
            u, v, w = p.get(4, 0), p.get(5, 0), -p.get(0, 0)
            if op in ("<", "<=", "=="):
                rules.append((u, v, w-(op == "<")))
            if op in (">", ">=", "=="):
                rules.append((-u, -v, -w-(op == ">")))
            if len(rules) > 48 or max(abs(u), abs(v)) > _SMALL or abs(rules[-1][2]) > 10**30:
                raise ValueError
        return tuple(rules) if not depth else None


def read(source, params):
    try:
        t = _tokens(source)
        # Every arithmetic node consumes at least one distinct token.
        if len(t) > 320 or params["n"] < 0:
            return None
        t = _unwrap(t)
        if t[:2] != ["sum", "("] or t[-1] != ")":
            return None
        t = _unwrap(t[2:-1])
        i = t.index("for")
        body = t[:i]
        if t[i:i+7] != ["for", "x", "in", "range", "(", "n", ")"]:
            return None
        i += 7
        grid = i < len(t) and t[i] == "for"
        if grid:
            if t[i:i+7] != ["for", "y", "in", "range", "(", "h", ")"] or params["h"] < 0:
                return None
            i += 7
        cond = other = None
        if i != len(t):
            if t[i] != "if":
                return None
            cond = t[i+1:]
        if "if" in body:
            if grid or cond is not None:
                return None
            body = _unwrap(body)
            i, j = body.index("if"), body.index("else")
            body, cond, other = body[:i], body[i+1:j], body[j+1:]
        r = _Reader(params, grid)
        n = params["n"]
        if grid:
            result = "grid", (n, params["h"], r.grid_rules(cond), r.cost(body))
        elif cond is None:
            c = r.cost(body, allow_new=True)
            result = "rounded", (n, *(r.line or (0, 0, 1)), c)
        else:
            op, a, b = r.comparison(cond)
            if b:
                result = "paired", (n, a, op, b, r.cost(body, a), r.cost(other, a))
            else:
                if any(k not in (0, 4, 8) or abs(v) > 10**30 for k, v in a.items()):
                    return None
                yes, no = _tree(r.cost(body)), _tree(r.cost(other))
                result = "rate", (n, ("if", op, a.get(8,0), a.get(4,0), a.get(0,0), yes, no))
        return result if r.used == params.keys() else None
    except (ValueError, KeyError, IndexError, RecursionError, OverflowError):
        return None
