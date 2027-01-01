"""Read a restricted sum in one precedence pass with no syntax tree.

Operators reduce directly into sparse coefficient maps. Key i+8*j
stands for x**i times the second coordinate to power j. The stride
leaves room for overflow checks without a carry into the other exponent.
A rounded expression carries its line through cancellations, plus a
flag distinguishing a bare floor from arithmetic containing the floor.

The caller has checked the source alphabet and parameter declarations.
A refusal lets the full reader handle any uncommon syntax or larger job.
"""

_LIMIT = 10**15
_BOUND = 10**60
_ZERO = (0,)*10


def _plus(a, b, sign):
    c = a.copy()
    for k, v in b.items():
        v = c.get(k, 0) + sign*v
        if not v:
            c.pop(k, None)
        elif abs(v) > _BOUND:
            raise ValueError
        else:
            c[k] = v
    return c


def _times(a, b):
    c = {}
    for i, u in a.items():
        for j, v in b.items():
            k = i+j
            if (k & 7) + (k >> 3) > 3:
                raise ValueError
            z = c.get(k, 0) + u*v
            if not z:
                c.pop(k, None)
            elif abs(z) > _BOUND:
                raise ValueError
            else:
                c[k] = z
    return c


def _weights(poly):
    for v in poly.values():
        if abs(v) > 10**6:
            raise ValueError
    get = poly.get
    return (get(0, 0), get(1, 0), get(8, 0), get(2, 0), get(9, 0),
            get(16, 0), get(3, 0), get(10, 0), get(17, 0), get(24, 0))


def _horner(c):
    value = c[6]
    for term in (c[3], c[1], c[0]):
        if value:
            product = ("*", value, "x")
            value = ("+", product, term) if term else product
        else:
            value = term
    return value


def _wrapped(t, i, name):
    start = i
    while t[i] == "(":
        i += 1
    count = i-start
    if t[i] != name or t[i+1:i+1+count] != [")"]*count:
        raise ValueError
    return i+1+count


def _grouped_loop(t, i, axis, name):
    # Rare forms such as "for (x) in range((n))".
    if t[i] != "for":
        raise ValueError
    i = _wrapped(t, i+1, axis)
    if t[i:i+3] != ["in", "range", "("]:
        raise ValueError
    return _wrapped(t, i+2, name)


def _read(s, params):
    # Protect multi-character operators before splitting single ones.
    # The three placeholders cannot occur in the supplied alphabet.
    t = (s.replace("**", " ^ ").replace("//", " // ")
         .replace("<=", " [ ").replace(">=", " ] ")
         .replace("==", " == ").replace("!=", " != ")
         .replace("<", " < ").replace(">", " > ")
         .replace("(", " ( ").replace(")", " ) ")
         .replace("+", " + ").replace("-", " - ").replace("*", " * ").split())
    # Each arithmetic node consumes a separate token. Nested conjunctions
    # need a parenthesis pair per extra level. Flat chains use one level.
    if len(t) > 320 or (t.count("and") > 24 and t.count("(") > 25):
        return None
    if t[0] == "(":
        outer = t.index("sum")
        if t[:outer] != ["("]*outer or t[-outer:] != [")"]*outer:
            return None
        t = t[outer:-outer]
    if t[:2] != ["sum", "("] or t[-1] != ")":
        return None
    if t[2] == "(" and t[-2] == ")" and (t[-3] == ")" or "if" in t):
        # Extra pairs can surround the entire generator. Leave the
        # balanced parentheses around its charge for the arithmetic pass.
        body = t[2:t.index("for", 2)]
        pairs = body.count("(") - body.count(")")
        if pairs > 0:
            if t[2:2+pairs] != ["("]*pairs or t[-pairs:] != [")"]*pairs:
                return None
            t = t[:2] + t[2+pairs:-pairs]
            if t[-1] != ")":
                return None
    grid = t.count("for") == 2
    n = params["n"]
    if n < 0 or (grid and params["h"] < 0):
        return None
    used = {"n"}
    if grid:
        used.add("h")
    priority = {"if": 1, "and": 2, "<": 3, ">": 3, "[": 3, "]": 3,
                "==": 3, "!=": 3, "+": 4, "-": 4, "*": 5, "//": 5, "^": 7}
    i = 2

    def number(word):
        value = params.get(word)
        if value is not None:
            used.add(word)
            return value
        if not word.isdecimal() or len(word) > 16 or (word[0] == "0" and len(word) > 1):
            raise ValueError
        value = int(word)
        if value > _LIMIT:
            raise ValueError
        return value

    def parse(bound):
        # Arithmetic is (height, coefficients, line, bare_floor).
        # Zero height denotes a list of comparisons, -1 a conditional.
        nonlocal i
        word = t[i]
        i += 1
        if word == "(":
            left = parse(0)
            if t[i] != ")":
                raise ValueError
            i += 1
        elif word == "+" or word == "-":
            # Power binds more tightly than unary signs.
            level, p, line, _ = parse(6)
            if not 0 < level < 32:
                raise ValueError
            if word == "-":
                p = {k: -v for k, v in p.items()}
            left = level+1, p, line, False
        elif word == "x":
            left = 1, {1: 1}, None, False
        elif grid and word == "y":
            left = 1, {8: 1}, None, False
        else:
            value = number(word)
            left = 1, {0: value} if value else {}, None, False

        while (rank := priority.get(t[i], 0)) > bound:
            op = t[i]
            i += 1
            if rank == 1:
                if grid or left[0] <= 0:
                    raise ValueError
                test = parse(1)
                if test[0] != 0 or t[i] != "else":
                    raise ValueError
                i += 1
                other = parse(1)
                if other[0] <= 0:
                    raise ValueError
                left = -1, left, test[1], other
                continue
            if rank == 2:
                right = parse(2)
                if not grid or left[0] != 0 or right[0] != 0:
                    raise ValueError
                left[1].extend(right[1])
                continue
            if left[0] <= 0:
                raise ValueError
            level, p, line, _ = left
            if op == "^" or op == "//":
                # Both restricted right operands are single atoms with
                # optional parentheses. A following power would apply
                # to that atom, so reject an ungrouped power chain.
                opened = i
                while t[i] == "(":
                    i += 1
                pairs = i-opened
                atom = t[i]
                i += 1
                while pairs:
                    if t[i] != ")":
                        raise ValueError
                    i += 1
                    pairs -= 1
                if t[i] == "^" or level >= 32:
                    raise ValueError
                if op == "^":
                    if atom not in ("2", "3"):
                        raise ValueError
                    square = _times(p, p)
                    out = square if atom == "2" else _times(square, p)
                    left = level+1, out, line, False
                else:
                    d = number(atom)
                    if grid or line is not None or d < 1:
                        raise ValueError
                    for key, value in p.items():
                        if key > 1 or abs(value) > _LIMIT:
                            raise ValueError
                    exact = p.get(1, 0), p.get(0, 0), d
                    left = level+1, {8: 1}, exact, True
                continue

            right = parse(rank)
            if right[0] <= 0:
                raise ValueError
            if rank == 3:
                op = "<=" if op == "[" else ">=" if op == "]" else op
                left = 0, [(op, left, right)]
                continue
            depth, q, second, _ = right
            if depth > level:
                level = depth
            if level >= 32 or (line and second and line != second):
                raise ValueError
            out = _times(p, q) if op == "*" else _plus(p, q, 1 if op == "+" else -1)
            left = level+1, out, line or second, False
        return left

    try:
        charge = parse(0)
        if t[i:i+7] == ["for", "x", "in", "range", "(", "n", ")"]:
            i += 7
        else:
            i = _grouped_loop(t, i, "x", "n")
        if grid:
            if t[i:i+7] == ["for", "y", "in", "range", "(", "h", ")"]:
                i += 7
            else:
                i = _grouped_loop(t, i, "y", "h")
        tests, other = (), None
        if charge[0] == -1:
            _, charge, tests, other = charge
        elif charge[0] == 0:
            return None
        elif t[i] == "if":
            i += 1
            test = parse(0)
            if test[0] != 0:
                return None
            tests = test[1]
        if i != len(t)-1 or used != params.keys():
            return None
    finally:
        # Break the self-reference so this call's tokens can be released.
        del parse

    yes = _weights(charge[1])
    line = charge[2]
    if grid:
        rules = []
        for op, lhs, rhs in tests:
            p = _plus(lhs[1], rhs[1], -1)
            u, v, w = p.pop(1, 0), p.pop(8, 0), -p.pop(0, 0)
            if p or op == "!=" or abs(u) > _LIMIT or abs(v) > _LIMIT:
                return None
            if op in ("<", "<=", "=="):
                rules.append((u, v, w-int(op == "<")))
            if op in (">", ">=", "=="):
                rules.append((-u, -v, -w-int(op == ">")))
            if len(rules) > 48 or abs(rules[-1][2]) > 10**30:
                return None
        return "grid", (n, params["h"], tuple(rules), yes)
    if not tests:
        return "rounded", (n, *(line or (0, 0, 1)), yes)

    no = _ZERO if other is None else _weights(other[1])
    alt = None if other is None else other[2]
    (op, lhs, rhs), = tests
    if lhs[3] and rhs[3]:
        if (line and line != lhs[2]) or (alt and alt != lhs[2]):
            return None
        return "paired", (n, lhs[2], op, rhs[2], yes, no)
    if lhs[2] or rhs[2] or line or alt:
        return None
    p = _plus(lhs[1], rhs[1], -1)
    for key, value in p.items():
        if key > 2 or abs(value) > 10**30:
            return None
    node = ("if", op, p.get(2, 0), p.get(1, 0), p.get(0, 0), _horner(yes), _horner(no))
    return "rate", (n, node)


def read(source, params):
    """Return a checked arithmetic request, or decline unsupported syntax."""
    try:
        return _read(source, params)
    except (IndexError, KeyError, ValueError, TypeError, RecursionError):
        return None
