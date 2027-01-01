"""Read bounded sums directly into coefficients, falling back on uncertainty.

Constants stay integers. A nonconstant expression owns its sparse coefficient
map, so a scalar multiplier or a translation can update it in place. The key
4*i+5*j for x**i*y**j adds under multiplication. The ten keys through degree
three are distinct, and every product of higher degree has key at least 16.
"""

_LIMIT = 10**15
_MAX = 10**60
_SIGNS = ("<", ">", "?", ":", "@", "~")
_OPS = ("<", ">", "<=", ">=", "==", "!=")


def _limit_int(a):
    if abs(a) > _MAX:
        raise ValueError
    return a


def _product(p, q):
    if type(p) is int:
        if type(q) is int:
            return _limit_int(p*q)
        p, q = q, p
    if type(q) is int:
        if not q:
            return 0
        if q != 1:
            for k in p:
                p[k] = _limit_int(p[k]*q)
        return p
    r = {}
    for i, a in p.items():
        for j, b in q.items():
            k = i+j
            if k >= 16:
                raise ValueError
            r[k] = r.get(k, 0) + a*b
    if r and max(map(abs, r.values())) > _MAX:
        raise ValueError
    return r


def _add(p, q, sign):
    if type(p) is int:
        if type(q) is int:
            return _limit_int(p + sign*q)
        if sign < 0:
            q = _product(q, -1)
        q[0] = _limit_int(q.get(0, 0) + p)
        return q
    if type(q) is int:
        p[0] = _limit_int(p.get(0, 0) + sign*q)
    else:
        for k, a in q.items():
            v = _limit_int(p.get(k, 0) + sign*a)
            if v:
                p[k] = v
            else:
                p.pop(k, None)
    return p


def _tree(c):
    p = c[6]
    for a in (c[3], c[1], c[0]):
        if p:
            p = ("*", p, "x")
            if a:
                p = ("+", p, a)
        else:
            p = a
    return p


def _unwrap(tokens):
    # Drop parentheses around a whole comparison or conditional, leaving
    # separate pairs such as (x+1) < (y-1) for the arithmetic reader.
    while tokens[0] == "(" and tokens[-1] == ")":
        depth = 0
        for t in tokens[1:-1]:
            if t == "(":
                depth += 1
            elif t == ")":
                depth -= 1
                if depth < 0:
                    return tokens
        if depth:
            raise ValueError
        tokens = tokens[1:-1]
    return tokens


def _clauses(tokens, depth=0):
    if depth > 24:
        raise ValueError
    if "and" not in tokens:
        yield tokens
        return
    tokens = _unwrap(tokens)
    level = start = 0
    for i, t in enumerate(tokens):
        if t == "(":
            level += 1
        elif t == ")":
            level -= 1
        elif t == "and" and level == 0:
            yield from _clauses(tokens[start:i], depth+1)
            start = i+1
    if not start:
        raise ValueError
    yield from _clauses(tokens[start:], depth+1)


def read(source, params):
    """Assume the checked alphabet and parameters. Decline unsupported forms."""
    try:
        return _read(source, params)
    except (ValueError, KeyError, IndexError, RecursionError, TypeError):
        return None


def _read(source, params):
    # These six private tokens cannot occur in the caller's alphabet.
    s = (source.replace("**", " ^ ").replace("//", " % ").replace("<=", " ? ")
         .replace(">=", " : ").replace("==", " @ ").replace("!=", " ~ "))
    for op in "()+-*<>":
        s = s.replace(op, " "+op+" ")
    ts = s.split()
    if len(ts) > 320 or ts[:2] != ["sum", "("] or ts[-1] != ")":
        return None
    n = params["n"]
    at = ts.index("for", 2)
    if n < 0 or ts[at+1:at+7] != ["x", "in", "range", "(", "n", ")"]:
        return None
    end = at+7
    grid = ts[end] == "for"
    if grid:
        if params["h"] < 0 or ts[end+1:end+7] != ["y", "in", "range", "(", "h", ")"]:
            return None
        end += 7
    if not params.keys() <= set(ts):
        return None
    body = ts[2:at]
    test = other = None
    if end != len(ts)-1:
        if ts[end] != "if":
            return None
        test = ts[end+1:-1]
    elif not grid and "if" in body:
        body = _unwrap(body)
        a, b = body.index("if"), body.index("else")
        test, other, body = body[a+1:b], body[b+1:], body[:a]

    pos = floors = 0
    part = None
    line = None
    checking = False

    def number(t):
        if t.isdecimal():
            if len(t) > 16 or (t[0] == "0" and len(t) > 1):
                raise ValueError
            v = int(t)
            if v > _LIMIT:
                raise ValueError
            return v
        return params[t]

    def atom():
        # Read a parenthesized single token for a power or divisor.
        # No sign, second operand or subsequent power is allowed here.
        nonlocal pos
        start = pos
        while part[pos] == "(":
            pos += 1
        t, depth = part[pos], pos-start
        pos += 1
        while depth:
            if part[pos] != ")":
                raise ValueError
            pos += 1
            depth -= 1
        return t

    def expression(level):
        nonlocal pos, floors, line
        before = floors
        t = part[pos]
        pos += 1
        if t == "(":
            value = expression(0)
            if part[pos] != ")":
                raise ValueError
            pos += 1
        elif t == "x":
            value = {4: 1}
        elif t == "y" and grid:
            value = {5: 1}
        elif t in ("+", "-"):
            value = expression(2)
            if type(value) is tuple:
                raise ValueError
            if t == "-":
                value = _product(value, -1)
        else:
            value = number(t)
        while True:
            op = part[pos]
            if op == "^":
                exponent = part[pos+1]
                if exponent == "(":
                    pos += 1
                    exponent = atom()
                else:
                    pos += 2
                if type(value) is tuple or exponent not in ("2", "3") or part[pos] == "^":
                    raise ValueError
                square = _product(value, value)
                value = square if exponent == "2" else _product(square, value)
            elif level < 2 and op == "%":
                # A denominator must be a single literal or parameter.
                # Also forbid a nested floor hidden by cancellation.
                if grid or floors != before:
                    raise ValueError
                if part[pos+1] == "(":
                    pos += 1
                    d = number(atom())
                else:
                    d = number(part[pos+1])
                    pos += 2
                if d < 1 or part[pos] == "^":
                    raise ValueError
                if type(value) is int:
                    a, b = 0, value
                else:
                    if any(k not in (0, 4) and v for k, v in value.items()):
                        raise ValueError
                    a, b = value.get(4, 0), value.get(0, 0)
                if abs(a) > _LIMIT or abs(b) > _LIMIT:
                    raise ValueError
                floors += 1
                exact = a, b, d
                if checking:
                    # Tuples are only legal as a complete comparison side.
                    value = exact
                else:
                    if line is not None and line != exact:
                        raise ValueError
                    line = exact
                    value = {5: 1}
            elif (level < 2 and op == "*") or (not level and op in ("+", "-")):
                pos += 1
                right = expression(2 if op == "*" else 1)
                if type(value) is tuple or type(right) is tuple:
                    raise ValueError
                if op == "*":
                    value = _product(value, right)
                else:
                    value = _add(value, right, 1 if op == "+" else -1)
            else:
                return value

    def parse(tokens, predicate=False):
        nonlocal pos, part, checking
        # Total tokens bound arithmetic node count. Within each side or
        # branch, at most 31 operators bound arithmetic depth by 32.
        if len(tokens) > 32 and sum(tokens.count(k) for k in "+-*^%") > 31:
            raise ValueError
        part, pos, checking = tokens + [""], 0, predicate
        p = expression(0)
        if pos != len(tokens):
            raise ValueError
        return {0: p} if type(p) is int else p

    def compare(tokens):
        tokens = _unwrap(tokens)
        for i, token in enumerate(tokens):
            if token in _SIGNS:
                op = _OPS[_SIGNS.index(token)]
                return op, parse(tokens[:i], True), parse(tokens[i+1:], True)
        raise ValueError

    def weights(tokens):
        if tokens is None:
            return (0,)*10
        p = parse(tokens)
        if p and max(map(abs, p.values())) > 10**6:
            raise ValueError
        at = p.get
        return (at(0, 0), at(4, 0), at(5, 0), at(8, 0), at(9, 0), at(10, 0),
                at(12, 0), at(13, 0), at(14, 0), at(15, 0))

    yes = weights(body)
    if grid:
        rules = []
        if test is not None:
            for clause in _clauses(test):
                op, p, q = compare(clause)
                delta = _add(p, q, -1)
                if op == "!=" or any(k > 5 and v for k, v in delta.items()):
                    return None
                u, v, w = delta.get(4, 0), delta.get(5, 0), -delta.get(0, 0)
                if abs(u) > _LIMIT or abs(v) > _LIMIT:
                    return None
                if op in ("<", "<=", "=="):
                    rules.append((u, v, w - (op == "<")))
                if op in (">", ">=", "=="):
                    rules.append((-u, -v, -w - (op == ">")))
                if len(rules) > 48 or abs(rules[-1][2]) > 10**30:
                    return None
        return "grid", (n, params["h"], tuple(rules), yes)
    if test is None:
        return "rounded", (n, *(line or (0, 0, 1)), yes)
    no = weights(other)
    op, p, q = compare(test)
    if type(p) is tuple and type(q) is tuple:
        if line is not None and p != line:
            return None
        return "paired", (n, p, op, q, yes, no)
    if line is not None or type(p) is tuple or type(q) is tuple:
        return None
    delta = _add(p, q, -1)
    if any((k > 8 and v) or abs(v) > 10**30 for k, v in delta.items()):
        return None
    return "rate", (n, ("if", op, delta.get(8, 0), delta.get(4, 0),
                        delta.get(0, 0), _tree(yes), _tree(no)))
