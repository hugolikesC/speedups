"""One pass over a checked ASCII sum, with a single token of lookahead.

Arithmetic reduces to sparse polynomials during precedence parsing. A bare
floor stays a tuple until it participates in arithmetic, so a comparison
can distinguish a rounded line from a polynomial involving that line.
A list represents a conjunction of comparisons. No syntax tree is built.
"""

_LIMIT = 10**15
_BOUND = 10**60
_ORDER = (0, 1, 8, 2, 9, 16, 3, 10, 17, 24)
_ZERO = (0,) * 10
_CMP = ("<", "<=", ">", ">=", "==", "!=")


def _tokens(text):
    # Counting all tokens bounds the node count and parenthesis nesting.
    # At most 31 operators per arithmetic operand also bounds tree depth.
    i, end, ops = 0, len(text), 0
    text += " "
    for _ in range(320):
        while i < end and text[i] == " ":
            i += 1
        if i == end:
            yield None
            return
        start, t = i, text[i]
        i += 1
        if t.isalpha():
            while text[i].isalnum() or text[i] == "_":
                i += 1
            t = text[start:i]
            if t in ("if", "else", "for", "and"):
                ops = 0
        elif t.isdigit():
            while text[i].isdigit():
                i += 1
            if (i-start > 16 or (t == "0" and i-start > 1)
                    or text[i].isalpha() or text[i] == "_"):
                raise ValueError
            t = int(text[start:i])
            if t > _LIMIT:
                raise ValueError
        elif t not in ("(", ")"):
            if text[start:i+1] in ("//", "**", "==", "!=", "<=", ">="):
                i += 1
                t = text[start:i]
            if t in _CMP:
                ops = 0
            else:
                ops += 1
                if ops > 31:
                    raise ValueError
        yield t
    raise ValueError


def _poly(p):
    if type(p) is tuple:
        return {8: 1}
    if type(p) is dict:
        return p
    raise ValueError


def _add(a, b, sign):
    # The left operand is consumed. No intermediate is ever reused.
    for k, v in b.items():
        z = a.get(k, 0) + sign*v
        if not z:
            del a[k]
        elif abs(z) > _BOUND:
            raise ValueError
        else:
            a[k] = z
    return a


def _mul(a, b):
    # Key i + 8*j encodes x**i y**j. Even before degree rejection
    # the sum of two x exponents cannot carry into the y exponent.
    out = {}
    for i, u in a.items():
        for j, v in b.items():
            k = i+j
            if k not in _ORDER:
                raise ValueError
            z = out.get(k, 0) + u*v
            if not z:
                del out[k]
            elif abs(z) > _BOUND:
                raise ValueError
            else:
                out[k] = z
    return out


def _weights(p):
    p = _poly(p)
    for v in p.values():
        if abs(v) > 10**6:
            raise ValueError
    return tuple(p.get(i, 0) for i in _ORDER)


def _horner(c):
    value = c[6]
    for i in (3, 1, 0):
        if value:
            value = ("*", value, "x")
            if c[i]:
                value = ("+", value, c[i])
        else:
            value = c[i]
    return value


def _grid(n, h, tests, weights):
    rules = []
    for p, op, q in tests:
        if op == "!=" or type(p) is tuple:
            return None
        p = _add(p, q, -1)
        if any(k not in (0, 1, 8) for k in p):
            return None
        a, b, c = p.get(1, 0), p.get(8, 0), p.get(0, 0)
        if op in ("<", "<=", "=="):
            rules.append((a, b, -c - (op == "<")))
        if op in (">", ">=", "=="):
            rules.append((-a, -b, c - (op == ">")))
        if abs(a) > _LIMIT or abs(b) > _LIMIT or abs(rules[-1][2]) > 10**30:
            return None
    return "grid", (n, h, tuple(rules), weights)


def _read(source, params):
    n = params["n"]
    if n < 0:
        return None
    tokens = _tokens(source)
    token = next(tokens)
    used, lines = {"n"}, []
    has_y = False
    wrappers = 0
    priority = {"and": 1, "<": 2, ">": 2, "<=": 2, ">=": 2, "==": 2, "!=": 2,
                "+": 3, "-": 3, "*": 4, "//": 4, "**": 5}

    def take(word):
        nonlocal token
        if token != word:
            raise ValueError
        token = next(tokens)

    def number(t):
        if type(t) is int:
            return t
        used.add(t)
        return params[t]

    def expression(level=0, head=False):
        nonlocal token, has_y, tests, no, wrappers
        start = len(lines)
        t, token = token, next(tokens)
        if t == "(":
            p = expression(0, head)
            if head and token == "for":
                # The parentheses enclose the entire generator.
                wrappers += 1
                return p
            take(")")
            # A conditional can have enclosing parentheses, but it
            # must be the entire charge. Leave trailing operators for
            # the caller to reject when expecting ')' or 'for'.
            if head and tests:
                return p
        elif t == "x":
            p = {1: 1}
        elif t == "y":
            has_y = True
            p = {8: 1}
        elif t in ("+", "-"):
            p = _poly(expression(4))
            if t == "-":
                p = {k: -v for k, v in p.items()}
        else:
            v = number(t)
            p = {0: v} if v else {}

        while (power := priority.get(token, 0)) > level:
            op, token = token, next(tokens)
            if op in ("//", "**"):
                # A divisor or literal exponent may be parenthesized.
                # A following power would bind to the operand itself.
                wraps = 0
                while token == "(":
                    wraps += 1
                    token = next(tokens)
                arg, token = token, next(tokens)
                while wraps:
                    take(")")
                    wraps -= 1
                if token == "**":
                    raise ValueError
                if op == "**":
                    if arg not in (2, 3):
                        raise ValueError
                    q = _poly(p)
                    p = _mul(q, q)
                    if arg == 3:
                        p = _mul(p, q)
                else:
                    d = number(arg)
                    if d <= 0 or len(lines) != start or type(p) is not dict:
                        raise ValueError
                    for k, v in p.items():
                        if k > 1 or abs(v) > _LIMIT:
                            raise ValueError
                    p = (p.get(1, 0), p.get(0, 0), d)
                    lines.append(p)
            else:
                q = expression(power)
                if power == 1:
                    if type(p) is not list or type(q) is not list or len(p)+len(q) > 24:
                        raise ValueError
                    p.extend(q)
                elif power == 2:
                    if type(p) is list or type(q) is list:
                        raise ValueError
                    p = [(p, op, q)]
                elif op == "*":
                    p = _mul(_poly(p), _poly(q))
                else:
                    p = _add(_poly(p), _poly(q), 1 if op == "+" else -1)
        if head and token == "if":
            tests = condition()
            take("else")
            no = _weights(expression())
        return p

    def condition():
        take("if")
        before = len(lines)
        tests = expression()
        if type(tests) is not list:
            raise ValueError
        if len(lines) > before:
            a, _, b = tests[0]
            if len(tests) != 1 or type(a) is not tuple or type(b) is not tuple:
                raise ValueError
            # Only charge floors must match the left side of the test.
            del lines[before:]
        return tests

    try:
        while token == "(":
            take("(")
            wrappers += 1
        take("sum")
        take("(")
        tests, no = (), _ZERO
        yes = _weights(expression(0, True))
        branch = bool(tests)
        for word in ("for", "x", "in", "range", "(", "n", ")"):
            take(word)
        grid = token == "for"
        if grid:
            if branch or lines or params["h"] < 0:
                return None
            for word in ("for", "y", "in", "range", "(", "h", ")"):
                take(word)
            used.add("h")
        if not branch and token == "if":
            tests = condition()
        take(")")
        while wrappers:
            take(")")
            wrappers -= 1
    finally:
        # Break the recursive closure cycle to release this input promptly.
        del expression
    if token is not None or used != params.keys():
        return None
    if grid:
        return _grid(n, params["h"], tests, yes)
    if has_y or len(tests) > 1:
        return None
    if not tests:
        line = lines[0] if lines else (0, 0, 1)
        if lines.count(line) != len(lines):
            return None
        return "rounded", (n, *line, yes)
    a, op, b = tests[0]
    if type(a) is tuple:
        if lines.count(a) != len(lines):
            return None
        return "paired", (n, a, op, b, yes, no)
    if lines:
        return None
    test = _add(a, b, -1)
    for k, v in test.items():
        if k > 2 or abs(v) > 10**30:
            return None
    return "rate", (n, ("if", op, test.get(2, 0), test.get(1, 0),
                        test.get(0, 0), _horner(yes), _horner(no)))


def read(source, params):
    """Return a request, or delegate unsupported syntax to the full reader."""
    try:
        return _read(source, params)
    except (KeyError, ValueError, StopIteration, RecursionError):
        return None
