"""Read common validated ASCII sums without importing a syntax tree library.

Separate punctuation with string operations so names and decimal runs stay
intact. Fold arithmetic directly into sparse coefficients during precedence
parsing. Unusual syntax and conservative complexity cutoffs return None.
"""

_LIMIT = 10**15
_BIG = 10**60
_DEG = (0, 1, 2, 3, 1, 2, 3, 4, 2, 3, 4, 5, 3)
_ZERO = (0,) * 10

# Four temporary symbols outside the caller's alphabet keep consecutive
# operator characters distinct from separate operators with spaces.
_LEX = (("**", " ^ "), ("//", " % "), ("<=", " [ "), (">=", " ] "),
        ("!=", " != "), ("==", " == "), ("(", " ( "), (")", " ) "),
        ("+", " + "), ("-", " - "), ("*", " * "), ("<", " < "), (">", " > "))


def _unwrap(t):
    while t[0] == "(" and t[-1] == ")":
        depth = 0
        for i, token in enumerate(t):
            depth += (token == "(") - (token == ")")
            if not depth:
                break
        if i != len(t) - 1 or depth:
            break
        t = t[1:-1]
    return t


def _clauses(t):
    """Break on outer conjunctions, descending only into grouped tests."""
    start = depth = 0
    for i, tok in enumerate(t):
        if tok == "(":
            depth += 1
        elif tok == ")":
            depth -= 1
        elif tok == "and" and depth == 0:
            yield from _clauses(_unwrap(t[start:i]))
            start = i + 1
    if start:
        yield from _clauses(_unwrap(t[start:]))
    else:
        yield t


def _add(a, b, sign):
    # The left dictionary belongs to this subexpression alone.
    for k, v in b.items():
        value = a.get(k, 0) + sign * v
        if abs(value) > _BIG:
            raise ValueError
        if value:
            a[k] = value
        else:
            del a[k]
    return a


def _mul(a, b):
    # The key of x**i * y**j is i + 4*j. Check degree before adding
    # keys so the x exponent can never carry into the y exponent.
    result = {}
    for i, v in a.items():
        for j, w in b.items():
            if _DEG[i] + _DEG[j] > 3:
                raise ValueError
            k = i + j
            value = result.get(k, 0) + v * w
            if abs(value) > _BIG:
                raise ValueError
            if value:
                result[k] = value
            else:
                del result[k]
    return result


def _tree(c):
    acc = c[6]
    for v in (c[3], c[1], c[0]):
        if not acc:
            acc = v
        else:
            acc = ("*", acc, "x")
            if v:
                acc = ("+", acc, v)
    return acc


def read(source, params):
    """The caller has checked source characters and parameter names and types."""
    try:
        return _read(source, params)
    except Exception:
        return None


def _read(s, params):
    n = params["n"]
    if n < 0 or not s.startswith("sum") or s[-1] != ")":
        return None
    for old, new in _LEX:
        s = s.replace(old, new)
    toks = s.split()
    # Each counted arithmetic node consumes at least one token.
    if len(toks) > 320 or toks[:2] != ["sum", "("]:
        return None
    body = _unwrap(toks[2:-1])
    i = body.index("for")
    if body[i:i+7] != ["for", "x", "in", "range", "(", "n", ")"]:
        return None
    yes = body[:i]
    i += 7
    grid = body[i:i+1] == ["for"]
    used = {"n"}
    if grid:
        if body[i:i+7] != ["for", "y", "in", "range", "(", "h", ")"] or params["h"] < 0:
            return None
        i += 7
        used.add("h")
    other = cond = None
    if i < len(body):
        if body[i] != "if":
            return None
        cond = _unwrap(body[i+1:])
    elif not grid and "if" in yes:
        yes = _unwrap(yes)
        start, end = yes.index("if"), yes.index("else")
        if end <= start:
            return None
        cond = _unwrap(yes[start+1:end])
        other, yes = yes[end+1:], yes[:start]

    line = None
    tape = pos = budget = floors = testing = None

    def number(token):
        if token[0].isdigit():
            if len(token) == 1:
                return ord(token) - 48
            if len(token) > 16 or token[0] == "0" or not token.isdecimal():
                raise ValueError
            v = int(token)
            if v > _LIMIT:
                raise ValueError
            return v
        v = params[token]
        used.add(token)
        return v

    def atom(token):
        if token == "x":
            return {1: 1}
        if grid and token == "y":
            return {4: 1}
        v = number(token)
        return {0: v} if v else {}

    # Pass the recursive function explicitly. A self-referencing closure
    # would hold input names and coefficients until cyclic collection.
    def expression(level, recur):
        nonlocal pos, budget, floors, line
        before = floors
        token = tape[pos]
        pos += 1
        if token == "(":
            a = recur(1, recur)
            if tape[pos] != ")":
                raise ValueError
            pos += 1
        elif token in ("-", "+"):
            budget -= 1
            a = recur(3, recur)
            if type(a) is not dict:
                raise ValueError
            if token == "-":
                a = {k: -v for k, v in a.items()}
        else:
            a = atom(token)
        while True:
            op = tape[pos]
            if op in ("+", "-"):
                rank = 1
            elif op in ("*", "%"):
                rank = 2
            elif op == "^":
                rank = 4
            else:
                return a
            if rank < level:
                return a
            if type(a) is not dict:
                raise ValueError
            budget -= 1
            pos += 1
            if rank == 4 or op == "%":
                # Only a single atom inside any grouping parentheses.
                # A following power would bind to this operand.
                opened = pos
                while tape[pos] == "(":
                    pos += 1
                pairs = pos - opened
                arg = tape[pos]
                pos += 1
                for _ in range(pairs):
                    if tape[pos] != ")":
                        raise ValueError
                    pos += 1
                if tape[pos] == "^":
                    raise ValueError
                if rank == 4:
                    if arg not in ("2", "3"):
                        raise ValueError
                    square = _mul(a, a)
                    a = square if arg == "2" else _mul(square, a)
                else:
                    d = number(arg)
                    if grid or floors != before or d < 1 or a.keys() - {0, 1}:
                        raise ValueError
                    slope, intercept = a.get(1, 0), a.get(0, 0)
                    if abs(slope) > _LIMIT or abs(intercept) > _LIMIT:
                        raise ValueError
                    floors += 1
                    triple = (slope, intercept, d)
                    if testing:
                        # A rounded test operand must remain a bare floor.
                        a = triple
                    else:
                        if line is not None and line != triple:
                            raise ValueError
                        line = triple
                        a = {4: 1}
            else:
                b = recur(rank + 1, recur)
                if type(b) is not dict:
                    raise ValueError
                a = _mul(a, b) if rank == 2 else _add(a, b, 1 if op == "+" else -1)

    def parse(part, test=False):
        nonlocal tape, pos, budget, floors, testing
        if len(part) == 1:
            return atom(part[0])
        # At most 31 arithmetic nodes above any leaf, even counting
        # siblings towards this conservative depth bound.
        tape, pos, budget, floors, testing = part + [""], 0, 31, 0, test
        result = expression(1, expression)
        if pos != len(part) or budget < 0:
            raise ValueError
        return result

    def weights(part):
        p = parse(part)
        for v in p.values():
            if abs(v) > 10**6:
                raise ValueError
        get = p.get
        return (get(0, 0), get(1, 0), get(4, 0), get(2, 0), get(5, 0),
                get(8, 0), get(3, 0), get(6, 0), get(9, 0), get(12, 0))

    def comparison(t):
        for j, op in enumerate(t):
            if op in ("<", ">", "[", "]", "==", "!="):
                op = "<=" if op == "[" else ">=" if op == "]" else op
                return op, parse(t[:j], True), parse(t[j+1:], True)
        raise ValueError

    c = weights(yes)
    if grid:
        rules = []
        if cond is not None:
            if cond.count("and") > 24:
                return None
            for clause in _clauses(cond):
                op, a, b = comparison(clause)
                p = _add(a, b, -1)
                if p.keys() - {0, 1, 4} or op == "!=":
                    return None
                u, v, w = p.get(1, 0), p.get(4, 0), -p.get(0, 0)
                if op in ("<", "<=", "=="):
                    rules.append((u, v, w - int(op == "<")))
                if op in (">", ">=", "=="):
                    rules.append((-u, -v, -w - int(op == ">")))
                if len(rules) > 48 or abs(u) > _LIMIT or abs(v) > _LIMIT or abs(rules[-1][2]) > 10**30:
                    return None
        out = "grid", (n, params["h"], tuple(rules), c)
    elif cond is None:
        out = "rounded", (n, *(line or (0, 0, 1)), c)
    else:
        fallback = weights(other) if other is not None else _ZERO
        op, a, b = comparison(cond)
        if type(a) is tuple:
            if type(b) is not tuple or (line is not None and line != a):
                return None
            out = "paired", (n, a, op, b, c, fallback)
        else:
            if line is not None or type(b) is not dict:
                return None
            p = _add(a, b, -1)
            if p.keys() - {0, 1, 2} or any(abs(v) > 10**30 for v in p.values()):
                return None
            tree = ("if", op, p.get(2, 0), p.get(1, 0), p.get(0, 0), _tree(c), _tree(fallback))
            out = "rate", (n, tree)
    return out if len(used) == len(params) else None
