"""Read a bounded sum by precedence without building an expression tree.

The caller checks the ASCII alphabet and parameter dictionary. Replace
operators with spaced tokens in C, using punctuation outside that alphabet
for overlapping operators. Unsupported input goes back to the caller.

Pack a polynomial into an integer evaluated at X=B, Y=B**4. Exponents
i+4*j are unique for total degree at most three. Carry the syntactic
degree and an upper bound on the sum of absolute coefficients. Decline
before either could exceed the reference limits, even when cancellation
might have rescued the result. Adding half a digit to every slot then
recovers each signed coefficient by shifts, including for negative sums.
"""

_X = 1 << 208
_Y = 1 << 832
_HALF = _X >> 1
_MASK = _X - 1
_BIAS = (((1 << 2704) - 1) // _MASK) * _HALF
_TEST_BIAS = _HALF * (1 + _X + _X*_X + _Y)
_SHIFTS = (0, 208, 832, 416, 1040, 1664, 624, 1248, 1872, 2496)
_LIMIT = 10**15
_BOUND = 10**60


def _weights(value):
    v = value + _BIAS
    c = tuple(((v >> s) & _MASK) - _HALF for s in _SHIFTS)
    if min(c) < -1000000 or max(c) > 1000000:
        raise ValueError
    return c


def _horner(c):
    out = c[6]
    for i in (3, 1, 0):
        if out:
            out = ("*", out, "x")
            if c[i]:
                out = ("+", out, c[i])
        else:
            out = c[i]
    return out


def read(source, params):
    """Return a request for the supported subset, or None for fallback."""
    try:
        return _read(source, params)
    except (ValueError, TypeError, IndexError, KeyError, RecursionError, OverflowError):
        return None


def _read(source, params):
    # Only a whole token can be a number or name. In particular the
    # scanner never glues separated stars, slashes or comparison signs.
    words = (source.replace("**", " ^ ").replace("//", " // ")
             .replace("<=", " [ ").replace(">=", " ] ")
             .replace("==", " == ").replace("!=", " != ")
             .replace("<", " < ").replace(">", " > ")
             .replace("+", " + ").replace("-", " - ").replace("*", " * ")
             .replace("(", " ( ").replace(")", " ) ").split())
    # Every arithmetic node consumes at least one token. A nested
    # "and" below the first needs another pair of parentheses.
    if len(words) > 320 or (words.count("and") > 24 and words.count("(") >= 27):
        return None
    while words[0] == "(" and words[-1] == ")":
        words = words[1:-1]
    if words[-1] != ")" or words[:2] != ["sum", "("]:
        return None
    i = words.index("for")
    if words[i+1:i+7] != ["x", "in", "range", "(", "n", ")"]:
        return None
    n = params["n"]
    if n < 0:
        return None
    used = {"n"}
    head = words[2:i]
    if head[0] == "(":
        # A generator itself can have extra enclosing pairs.
        layers = head.count("(") - head.count(")")
        if layers:
            if (layers < 0 or head[:layers] != ["("]*layers
                    or words[-1-layers:-1] != [")"]*layers):
                return None
            head = head[layers:]
            words = words[:-layers]
    i += 7
    grid = words[i] == "for"
    if grid:
        if words[i+1:i+7] != ["y", "in", "range", "(", "h", ")"]:
            return None
        if params["h"] < 0:
            return None
        used.add("h")
        i += 7
    where = other = None
    if words[i] == "if":
        where = words[i+1:-1]
    elif i != len(words)-1:
        return None
    if "if" in head:
        if grid or where is not None:
            return None
        j = head.index("if")
        k = head.index("else", j+1)
        # Strip only parentheses around the complete conditional. Each
        # separated part still has to balance and parse on its own.
        pre = head[:j]
        depth = pre.count("(") - pre.count(")")
        end = len(head)-depth
        if depth and (depth < 0 or head[:depth] != ["("]*depth
                      or head[end:] != [")"]*depth):
            return None
        head, where, other = head[depth:j], head[j+1:k], head[k+1:end]

    def number(token):
        if token in params:
            used.add(token)
            return params[token]
        if (len(token) <= 16 and token.isdecimal()
                and (len(token) == 1 or token[0] != "0")):
            v = int(token)
            if v <= _LIMIT:
                return v
        raise ValueError

    def operand():
        # A divisor or exponent is one atom, possibly parenthesized.
        # A following power binds to this atom, so decline it.
        nonlocal pos
        pos += 1
        start = pos
        while tokens[pos] == "(":
            pos += 1
        end = pos
        word = tokens[pos]
        pos += 1
        while end > start:
            if tokens[pos] != ")":
                raise ValueError
            pos += 1
            end -= 1
        if tokens[pos] == "^":
            raise ValueError
        return word

    rules = []
    test = None
    paired = False
    line = None

    def compare(op, a, b, left, right, degree):
        nonlocal test, paired, line
        if op == "[":
            op = "<="
        elif op == "]":
            op = ">="
        if left or right:
            if not left or not right or grid:
                raise ValueError
            paired = True
            line = left
            test = left, op, right
            return
        z = a-b + _TEST_BIAS
        const = (z & _MASK) - _HALF
        u = ((z >> 208) & _MASK) - _HALF
        if grid:
            v = ((z >> 832) & _MASK) - _HALF
            if degree > 1 or op == "!=" or abs(u) > _LIMIT or abs(v) > _LIMIT:
                raise ValueError
            if op in ("<", "<=", "=="):
                rules.append((u, v, -const-(op == "<")))
            if op in (">", ">=", "=="):
                rules.append((-u, -v, const-(op == ">")))
            if len(rules) > 48 or abs(rules[-1][2]) > 10**30:
                raise ValueError
        else:
            square = ((z >> 416) & _MASK) - _HALF
            if degree > 2 or max(abs(square), abs(u), abs(const)) > 10**30:
                raise ValueError
            test = op, square, u, const

    def expr(level=0):
        # Return value, degree, norm bound, arithmetic depth and line.
        # Degree -1 denotes a predicate. A test may contain a floor
        # only as an entire operand on either side of the comparison.
        nonlocal pos
        token = tokens[pos]
        pos += 1
        if token == "(":
            a, d, size, height, left = expr()
            if tokens[pos] != ")":
                raise ValueError
            pos += 1
        elif token in ("+", "-"):
            a, d, size, height, left = expr(5)
            if d < 0 or (testing and left) or height >= 32:
                raise ValueError
            if token == "-":
                a = -a
            height += 1
        else:
            left = None
            height = 1
            if token == "x":
                a, d, size = _X, 1, 1
            elif token == "y" and grid:
                a, d, size = _Y, 1, 1
            else:
                a = number(token)
                d, size = 0, abs(a)

        while True:
            op = tokens[pos]
            if op == "^":
                exponent = operand()
                if d < 0 or (testing and left) or exponent not in ("2", "3"):
                    raise ValueError
                power = 2 if exponent == "2" else 3
                d *= power
                size **= power
                if d > 3 or size > _BOUND:
                    raise ValueError
                a **= power
            elif op == "//":
                if level > 4:
                    break
                if grid or left or d not in (0, 1):
                    raise ValueError
                den = number(operand())
                slope = (a+_HALF) >> 208
                offset = a - (slope << 208)
                if den <= 0 or abs(slope) > _LIMIT or abs(offset) > _LIMIT:
                    raise ValueError
                left = slope, offset, den
                a, d, size = _Y, 1, 1
            elif op in ("+", "-", "*"):
                prec = 4 if op == "*" else 3
                if prec < level:
                    break
                pos += 1
                b, e, mag, depth, right = expr(prec+1)
                if d < 0 or e < 0:
                    raise ValueError
                if left or right:
                    if testing or (left and right and left != right):
                        raise ValueError
                    left = left or right
                if depth > height:
                    height = depth
                if op == "*":
                    d += e
                    size *= mag
                    if d > 3 or size > _BOUND:
                        raise ValueError
                    a *= b
                else:
                    if e > d:
                        d = e
                    size += mag
                    if size > _BOUND:
                        raise ValueError
                    a = a+b if op == "+" else a-b
            elif testing and level <= 2 and op in ("[", "]", "<", ">", "==", "!="):
                pos += 1
                b, e, _, _, right = expr(3)
                if d < 0 or e < 0:
                    raise ValueError
                compare(op, a, b, left, right, max(d, e))
                d, left = -1, None
                continue
            elif testing and grid and level <= 1 and op == "and":
                pos += 1
                if d != -1 or expr(2)[1] != -1:
                    raise ValueError
                continue
            else:
                break
            # With every digit bounded, zero means exact cancellation.
            # Keep the line marker because even cancelled reads count.
            if not a:
                d = size = 0
            height += 1
            if height > 32:
                raise ValueError
        return a, d, size, height, left

    testing = where is not None
    if testing:
        tokens, pos = where + [""], 0
        if expr()[1] != -1 or pos != len(where):
            return None
        testing = False

    def charge(part):
        nonlocal tokens, pos, line
        if part is None:
            return (0,)*10
        tokens, pos = part + [""], 0
        a, d, _, _, used_line = expr()
        if d < 0 or pos != len(part):
            raise ValueError
        if used_line:
            if (where is not None and not paired) or (line and line != used_line):
                raise ValueError
            line = used_line
        return _weights(a)

    yes = charge(head)
    no = charge(other)
    if len(used) != len(params):
        return None
    if grid:
        return "grid", (n, params["h"], tuple(rules), yes)
    if paired:
        return "paired", (n, *test, yes, no)
    if test:
        return "rate", (n, ("if", *test, _horner(yes), _horner(no)))
    return "rounded", (n, *(line or (0, 0, 1)), yes)
