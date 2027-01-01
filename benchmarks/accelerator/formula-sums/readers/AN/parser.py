"""Read a conservative subset of generator sums in one arithmetic pass.

The caller checks the ASCII alphabet, length, names and input values.
Separate multi-character operators before single ones, using markers
absent from that alphabet. Parse directly into polynomials, without an
expression tree. Distinct comparisons retain their operand types until
we know which output shape is required. Conservative token counts,
zero monomials and bounds on partial products can send valid but
unusual formulas to the full reader.
"""

_LIMIT = 10**15
_CAP = 10**60
_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_ZERO = (0,) * 10
_TESTS = ("<", ">", "[", "]", "%", "~")
_SIGNS = ("<", ">", "<=", ">=", "==", "!=")


def _add(p, q, sign):
    # Each subtree owns its dictionary, including leaves.
    for k, v in q.items():
        value = p.get(k, 0) + sign*v
        if abs(value) > _CAP:
            raise ValueError
        p[k] = value
    return p


def _mul(p, q):
    # Encode x^i y^j by 4*(i+j)+j. Key addition is multiplication
    # of monomials. Any degree above three gives a key above 15.
    # Keep zero terms so cancellation cannot conceal a nested floor.
    out = {}
    for a, u in p.items():
        for b, v in q.items():
            k = a+b
            value = out.get(k, 0) + u*v
            if k > 15 or abs(value) > _CAP:
                raise ValueError
            out[k] = value
    return out


def _single(t, i):
    """Read one atom, possibly wrapped in redundant parentheses."""
    start = i
    while t[i] == "(":
        i += 1
    atom = t[i]
    count = i-start
    i += 1
    for _ in range(count):
        if t[i] != ")":
            raise ValueError
        i += 1
    return atom, i


def _loop(t, i, target, extent):
    if t[i:i+7] == ["for", target, "in", "range", "(", extent, ")"]:
        return i+7
    if t[i] != "for":
        raise ValueError
    name, i = _single(t, i+1)
    if name != target or t[i:i+3] != ["in", "range", "("]:
        raise ValueError
    size, i = _single(t, i+3)
    if size != extent or t[i] != ")":
        raise ValueError
    return i+1


def _weights(p):
    if max(p.values()) > 10**6 or min(p.values()) < -10**6:
        raise ValueError
    return tuple(map(p.get, _ORDER, _ZERO))


def _tree(c):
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
    """Return a plain request, or None for the caller's full reader."""
    try:
        return _read(source, params)
    except (ValueError, LookupError, RecursionError, TypeError, AttributeError):
        return None


def _read(source, params):
    n = params["n"]
    if n < 0 or not source.startswith("sum") or not source.endswith(")"):
        return None
    t = (source.replace("**", " ^ ").replace("//", " @ ")
         .replace("<=", " [ ").replace(">=", " ] ")
         .replace("==", " % ").replace("!=", " ~ ")
         .replace("(", " ( ").replace(")", " ) ")
         .replace("+", " + ").replace("-", " - ").replace("*", " * ")
         .replace("<", " < ").replace(">", " > ").split())
    # Tokens bound the total arithmetic nodes from above. Likewise
    # every level of a conjunction uses at least one 'and'.
    if t[:2] != ["sum", "("] or t.count("if") > 1 or t.count("and") > 24:
        return None
    if len(t) > 320:
        groups = t.count("(")
        if groups > 190 or len(t)-groups-t.count(")") > 320:
            return None
    grid = t.count("for") == 2
    used = {"n"}
    if grid:
        if params["h"] < 0:
            return None
        used.add("h")
    line = None
    testing = False
    i = 2
    end = len(t)-1
    if t[2] == "(":
        # Parentheses open across 'for' must wrap the entire generator.
        head = t[2:t.index("for")]
        extra = head.count("(")-head.count(")")
        if extra:
            if extra < 0 or t[2:2+extra] != ["("]*extra or t[-extra:] != [")"]*extra:
                return None
            i += extra
            end -= extra

    def number(s):
        if s.isdecimal():
            if len(s) > 16 or (s[0] == "0" and len(s) > 1):
                raise ValueError
            val = int(s)
            if val > _LIMIT:
                raise ValueError
            return val
        val = params[s]
        used.add(s)
        return val

    def parse(level=-1):
        # Binding levels -1 through 3 stop before a generator keyword,
        # conjunction, comparison, additive sign or product respectively.
        # The second return value is the arithmetic height, independent
        # of spelling and including all left-associated operations.
        nonlocal i, line, testing
        token = t[i]
        i += 1
        depth = 1
        if token == "+" or token == "-":
            p, depth = parse(3)
            if type(p) is not dict:
                raise ValueError
            if token == "-":
                for key in p:
                    p[key] = -p[key]
            depth += 1
        else:
            if token == "(":
                p, depth = parse()
                if t[i] != ")":
                    raise ValueError
                i += 1
            elif token == "x":
                p = {4: 1}
            elif grid and token == "y":
                p = {5: 1}
            else:
                p = {0: number(token)}
            # A power binds above unary signs. Accept only a single
            # literal exponent here. Unconsumed powers force a decline.
            if t[i] == "^":
                exponent = t[i+1]
                i += 2
                if exponent == "(":
                    exponent, i = _single(t, i-1)
                if type(p) is not dict or exponent not in ("2", "3"):
                    raise ValueError
                square = _mul(p, p)
                p = square if exponent == "2" else _mul(square, p)
                depth += 1
        while level < 3:
            op = t[i]
            if op == "@":
                if grid or type(p) is not dict:
                    raise ValueError
                # A nonzero low digit identifies a rounded quantity
                # inside a numerator, even if its coefficient is zero.
                if max(p) > 4 and any(k % 4 or (k > 4 and v) for k, v in p.items()):
                    raise ValueError
                divisor = t[i+1]
                i += 2
                if divisor == "(":
                    divisor, i = _single(t, i-1)
                a, b, d = p.get(4, 0), p.get(0, 0), number(divisor)
                if d < 1 or abs(a) > _LIMIT or abs(b) > _LIMIT:
                    raise ValueError
                depth += 1
                exact = (a, b, d)
                if testing:
                    # A line in a test must be the complete operand.
                    p = exact
                else:
                    if line is not None and line != exact:
                        raise ValueError
                    line = exact
                    p = {5: 1}
                continue
            if op == "*":
                bound = 3
            elif level < 2 and (op == "+" or op == "-"):
                bound = 2
            else:
                break
            i += 1
            q, rhs = parse(bound)
            if type(p) is not dict or type(q) is not dict:
                raise ValueError
            if op == "*":
                p = _mul(p, q)
            else:
                p = _add(p, q, 1 if op == "+" else -1)
            depth = max(depth, rhs)+1
        if depth > 32:
            raise ValueError
        if testing and level <= 0:
            if t[i] in _TESTS:
                op = _SIGNS[_TESTS.index(t[i])]
                i += 1
                q, _ = parse(1)
                if type(p) is list or type(q) is list:
                    raise ValueError
                p = [(op, p, q)]
            if grid and level == -1:
                while t[i] == "and":
                    i += 1
                    q, _ = parse(0)
                    if type(p) is not list or type(q) is not list:
                        raise ValueError
                    p.extend(q)
        elif not testing and level == -1 and t[i] == "if":
            if grid:
                raise ValueError
            testing = True
            i += 1
            test, _ = parse()
            if t[i] != "else":
                raise ValueError
            i += 1
            testing = False
            other, _ = parse()
            p = (p, test, other)
        return p, depth

    try:
        charge, _ = parse()
        i = _loop(t, i, "x", "n")
        if grid:
            i = _loop(t, i, "y", "h")
        cond = None
        no = _ZERO
        if t[i] == "if":
            testing = True
            i += 1
            cond, _ = parse()
        elif type(charge) is tuple:
            charge, cond, other = charge
            no = _weights(other)
    finally:
        # Break the recursive closure's link to the per-call tokens.
        del parse
    if i != end or t[i] != ")" or len(used) != len(params):
        return None
    if cond is not None and type(cond) is not list:
        return None
    yes = _weights(charge)
    if grid:
        rules = []
        for op, a, b in cond or ():
            p = _add(a, b, -1)
            if op == "!=" or (max(p) > 5 and any(k > 5 and v for k, v in p.items())):
                return None
            u, v, w = p.get(4, 0), p.get(5, 0), -p.get(0, 0)
            if op in ("<", "<=", "=="):
                rules.append((u, v, w-(op == "<")))
            if op in (">", ">=", "=="):
                rules.append((-u, -v, -w-(op == ">")))
            if (len(rules) > 48 or abs(u) > _LIMIT or abs(v) > _LIMIT
                    or abs(rules[-1][2]) > 10**30):
                return None
        return "grid", (n, params["h"], tuple(rules), yes)
    if cond is None:
        return "rounded", (n, *(line or (0, 0, 1)), yes)
    op, a, b = cond[0]
    if type(a) is tuple:
        if type(b) is not tuple or (line is not None and line != a):
            return None
        return "paired", (n, a, op, b, yes, no)
    if line is not None or type(b) is not dict:
        return None
    p = _add(a, b, -1)
    if max(p) > 8 and any(k > 8 and v for k, v in p.items()):
        return None
    if max(p.values()) > 10**30 or min(p.values()) < -10**30:
        return None
    return "rate", (n, ("if", op, p.get(8, 0), p.get(4, 0), p.get(0, 0),
                        _tree(yes), _tree(no)))
