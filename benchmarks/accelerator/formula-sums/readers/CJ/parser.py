"""One pass through the arithmetic of each part of a generator sum.

Split the fixed loop and conditional syntax before doing algebra. Reserve
punctuation outside the input alphabet for compound operator tokens.
The precedence reader reduces directly into sparse exact coefficients.
A monomial key is four times total degree plus the second exponent, so
keys add under multiplication and a sum of 16 or more exceeds degree 3.

The caller has checked the alphabet and parameters. Unrecognised forms
return None. Limits on tokens and operators conservatively bound the
number of arithmetic nodes and their nesting depth.
"""

_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_LIMIT = 10**15
_BOUND = 10**60


def _add(p, q, sign):
    # The caller relinquishes the left operand after every addition.
    for k, y in q.items():
        z = p.get(k, 0) + sign*y
        if abs(z) > _BOUND:
            raise ValueError
        if z:
            p[k] = z
        else:
            del p[k]
    return p


def _mul(p, q):
    r = {}
    for i, x in p.items():
        for j, y in q.items():
            k = i+j
            if k >= 16:
                raise ValueError
            z = r.get(k, 0) + x*y
            if abs(z) > _BOUND:
                raise ValueError
            if z:
                r[k] = z
            else:
                del r[k]
    return r


def _weights(p):
    return tuple(p.get(k, 0) for k in _ORDER)


def _horner(p):
    v = p.get(12, 0)
    for k in (8, 4, 0):
        b = p.get(k, 0)
        if v:
            v = ("*", v, "x")
            if b:
                v = ("+", v, b)
        else:
            v = b
    return v


def _grouped_number(t, start):
    # Extra parentheses are harmless only around a single token.
    at = start+1
    while t[at] == "(":
        at += 1
    end = at+1
    for _ in range(at-start):
        if t[end] != ")":
            raise ValueError
        end += 1
    return t[at], end


def _strip(t, start, end):
    # Strip parentheses only when they wrap the whole expression.
    while start+1 < end and t[start] == "(" and t[end-1] == ")":
        depth = 1
        for j in range(start+1, end-1):
            if t[j] == "(":
                depth += 1
            elif t[j] == ")":
                depth -= 1
                if not depth:
                    return start, end
        if depth != 1:
            raise ValueError
        start += 1
        end -= 1
    return start, end


def _tests(t, lo, hi, depth=0):
    # A parenthesized conjunction adds one level, unlike a flat list.
    if depth > 24:
        raise ValueError
    lo, hi = _strip(t, lo, hi)
    balance = 0
    cuts = []
    for j in range(lo, hi):
        if t[j] == "(":
            balance += 1
        elif t[j] == ")":
            balance -= 1
            if balance < 0:
                raise ValueError
        elif t[j] == "and" and not balance:
            cuts.append(j)
    if balance:
        raise ValueError
    if cuts:
        for cut in cuts:
            yield from _tests(t, lo, cut, depth+1)
            lo = cut+1
        yield from _tests(t, lo, hi, depth+1)
    else:
        yield lo, hi


def read(source, params):
    try:
        return _parse(source, params)
    except (KeyError, ValueError, IndexError, RecursionError, OverflowError):
        return None


def _parse(s, params):
    t = (s.replace("**", " ^ ").replace("//", " ~ ")
         .replace("<=", " [ ").replace(">=", " ] ")
         .replace("==", " @ ").replace("!=", " : ")
         .replace("<", " < ").replace(">", " > ")
         .replace("(", " ( ").replace(")", " ) ")
         .replace("*", " * ").replace("+", " + ").replace("-", " - ").split())
    if len(t) > 320 or t[:2] != ["sum", "("] or t[-1] != ")":
        return None
    begin, end = 2, len(t)-1
    if t[2] == "(" and t[-3] == ")":
        begin, end = _strip(t, begin, end)
    sep = t.index("for", begin, end)
    if t[sep:sep+7] != ["for", "x", "in", "range", "(", "n", ")"]:
        return None
    n = params["n"]
    if n < 0:
        return None
    used = {"n"}
    k = sep+7
    grid = t[k] == "for"
    if grid:
        if t[k:k+7] != ["for", "y", "in", "range", "(", "h", ")"] or params["h"] < 0:
            return None
        k += 7
        used.add("h")
    fee = begin, sep
    cond = other = None
    if k != end:
        if t[k] != "if":
            return None
        cond = k+1, end
    elif not grid and "if" in t[begin:sep]:
        lo, hi = _strip(t, begin, sep)
        cut = t.index("if", lo, hi)
        alt = t.index("else", cut+1, hi)
        fee, cond, other = (lo, cut), (cut+1, alt), (alt+1, hi)

    def number(tok):
        if tok in params:
            used.add(tok)
            return params[tok]
        if not tok.isdecimal() or len(tok) > 16 or (len(tok) > 1 and tok[0] == "0"):
            raise ValueError
        v = int(tok)
        if v > _LIMIT:
            raise ValueError
        return v

    pos = hits = 0
    line = None

    def expr(level=0):
        nonlocal pos, line, hits
        before = hits
        atom = t[pos]
        pos += 1
        root = False
        if atom == "x":
            p = {4: 1}
        elif atom == "y" and grid:
            p = {5: 1}
        elif atom == "(":
            p, root = expr()
            if t[pos] != ")":
                raise ValueError
            pos += 1
        elif atom in ("+", "-"):
            p = expr(2)[0]
            if atom == "-":
                p = {k: -v for k, v in p.items()}
        else:
            v = number(atom)
            p = {0: v} if v else {}
        while True:
            op = t[pos]
            if op in ("+", "-") and level < 1:
                pos += 1
                p = _add(p, expr(1)[0], 1 if op == "+" else -1)
            elif op == "*" and level < 2:
                pos += 1
                p = _mul(p, expr(2)[0])
            elif op == "^":
                power = t[pos+1]
                pos += 2
                if power == "(":
                    power, pos = _grouped_number(t, pos-1)
                if power not in ("2", "3") or t[pos] == "^":
                    raise ValueError
                square = _mul(p, p)
                p = square if power == "2" else _mul(square, p)
            elif op == "~" and level < 2:
                # A divisor is a single parameter or literal. A second
                # floor within this numerator is forbidden even when
                # its coefficient has cancelled or been multiplied by 0.
                if grid or hits != before:
                    raise ValueError
                arg = t[pos+1]
                pos += 2
                if arg == "(":
                    arg, pos = _grouped_number(t, pos-1)
                if t[pos] == "^":
                    raise ValueError
                d = number(arg)
                if d <= 0 or any(i not in (0, 4) or abs(v) > _LIMIT for i, v in p.items()):
                    raise ValueError
                found = p.get(4, 0), p.get(0, 0), d
                if line and found != line:
                    raise ValueError
                line = found
                hits += 1
                p, root = {5: 1}, True
                continue
            else:
                return p, root
            root = False

    def part(start, stop=None, test=False):
        nonlocal pos, line
        pos, line = start, None
        p, root = expr()
        if stop is not None and pos != stop:
            raise ValueError
        if pos-start > 32 and sum(z in ("+", "-", "*", "~", "^")
                                 for z in t[start:pos]) > 31:
            raise ValueError
        if test:
            if line and not root:
                raise ValueError
        elif any(abs(z) > 10**6 for z in p.values()):
            raise ValueError
        return p, line

    def compare(start, stop):
        start, stop = _strip(t, start, stop)
        a, left = part(start, test=True)
        index = ("<", ">", "[", "]", "@", ":").index(t[pos])
        op = ("<", ">", "<=", ">=", "==", "!=")[index]
        b, right = part(pos+1, stop, True)
        if left or right:
            if not (left and right):
                raise ValueError
            return op, left, right, None
        return op, None, None, _add(a, b, -1)

    yes, first = part(*fee)
    if grid:
        rules = []
        if cond:
            for lo, hi in _tests(t, *cond):
                op, _, _, delta = compare(lo, hi)
                if op == "!=" or any(i >= 8 for i in delta):
                    return None
                u, v, w = delta.get(4, 0), delta.get(5, 0), -delta.get(0, 0)
                if abs(u) > _LIMIT or abs(v) > _LIMIT:
                    return None
                if op in ("<", "<=", "=="):
                    rules.append((u, v, w-(op == "<")))
                if op in (">", ">=", "=="):
                    rules.append((-u, -v, -w-(op == ">")))
                if len(rules) > 48 or abs(rules[-1][2]) > 10**30:
                    return None
        result = "grid", (n, params["h"], tuple(rules), _weights(yes))
    elif not cond:
        result = "rounded", (n, *(first or (0, 0, 1)), _weights(yes))
    else:
        op, left, right, delta = compare(*cond)
        no, second = part(*other) if other else ({}, None)
        if (first and first != left) or (second and second != left):
            return None
        if left:
            result = "paired", (n, left, op, right, _weights(yes), _weights(no))
        else:
            if any(i > 8 or abs(v) > 10**30 for i, v in delta.items()):
                return None
            result = "rate", (n, ("if", op, delta.get(8, 0), delta.get(4, 0),
                                  delta.get(0, 0), _horner(yes), _horner(no)))
    if used == params.keys():
        return result
