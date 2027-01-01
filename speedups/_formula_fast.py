"""One-pass arithmetic for small, already screened ASCII sum requests.

Evaluate polynomials symbolically in base B=2**112. X=B**4 and Y=B**5
give distinct digit positions 4*(i+j)+j through total degree three.
Track an upper bound on the sum of absolute coefficients independently.
This keeps carries away from adjacent digits, including after subtraction.
Fall back on long or highly cancelling formulas and unfamiliar syntax.
"""

_LIMIT = 10**15
_MASK = (1 << 112) - 1
_HALF = 1 << 111
_X = 1 << 448
_Y = 1 << 560
_BIAS = (((1 << 1792) - 1) // _MASK) << 111
_ZERO = (0,) * 10


def _number(token, params, used):
    if token in params:
        used.add(token)
        return params[token]
    if len(token) <= 16 and token.isdecimal() and (token == "0" or token[0] != "0"):
        v = int(token)
        if v <= _LIMIT:
            return v
    raise ValueError


def _check(p, bound):
    # Any product of degree >= 4 has leading position >= 16. Each
    # nonzero factor with leading position j has magnitude at least
    # (1 - 1/8)*B**j, so multiplying cannot disguise excess degree.
    if bound >= 1 << 109 or p.bit_length() >= 1792:
        raise ValueError


def _poly(tokens, params, used, grid, test=False):
    # A conservative upper bound on tree depth is one plus the number
    # of arithmetic operators in this expression.
    if len(tokens) > 31 and sum(tokens.count(op) for op in "+-*^%") > 31:
        raise ValueError
    tokens.append("")
    p, _, line, i = _expr((tokens, params, used, grid, test), 0, 0)
    if i != len(tokens)-1:
        raise ValueError
    return p, line


def _leaf(tokens, start):
    i = start
    while tokens[i] == "(":
        i += 1
    token = tokens[i]
    end = i+1
    while i > start:
        if tokens[end] != ")":
            raise ValueError
        i -= 1
        end += 1
    return token, end


def _expr(ctx, i, level):
    tokens, params, used, grid, test = ctx
    start = i
    negative = False
    while tokens[i] in ("-", "+"):
        if tokens[i] == "-":
            negative = not negative
        i += 1
    signed = i != start
    value = tokens[i]
    i += 1
    line = None
    if value == "x":
        p, bound = _X, 1
    elif value == "y" and grid:
        p, bound = _Y, 1
    elif (value == "(" and not grid and level < 2 and not signed
          and i+8 < len(tokens) and tokens[i+1] == "*" and tokens[i+2] == "x"
          and tokens[i+3] in ("+", "-") and tokens[i+4] != "x"
          and tokens[i+5] == ")" and tokens[i+6] == "%"
          and tokens[i+7] != "(" and tokens[i+8] != "^"):
        # A frequent paired line has a signed offset after a*x. Only
        # consume the floor when it cannot belong to an outer product.
        a = _number(tokens[i], params, used)
        b = _number(tokens[i+4], params, used)
        d = _number(tokens[i+7], params, used)
        if d < 1:
            raise ValueError
        line = (a, b if tokens[i+3] == "+" else -b, d)
        p, bound, i = _Y, 1, i+8
    elif value == "(":
        p, bound, line, i = _expr(ctx, i, 0)
        if tokens[i] != ")":
            raise ValueError
        i += 1
    else:
        p = _number(value, params, used)
        bound = abs(p)

    # The literal exponent binds inside a leading unary sign.
    if tokens[i] == "^":
        exp, i = _leaf(tokens, i+1)
        if exp not in ("2", "3") or (test and line):
            raise ValueError
        if exp == "2":
            p, bound = p*p, bound*bound
        else:
            p, bound = p*p*p, bound*bound*bound
        _check(p, bound)
    if test and signed and line:
        raise ValueError
    if negative:
        p = -p

    while True:
        op = tokens[i]
        if op in ("+", "-"):
            priority = 1
        elif op in ("*", "%"):
            priority = 2
        else:
            break
        if priority <= level:
            break
        if op == "%":
            # A floor is a single symbolic Y, even if its numerator
            # is constant. Preserve the dependency through zeroes.
            if grid or line:
                raise ValueError
            divisor, i = _leaf(tokens, i+1)
            d = _number(divisor, params, used)
            a = (p + _HALF) >> 448
            b = p - (a << 448)
            if d < 1 or abs(a) > _LIMIT or abs(b) > _LIMIT:
                raise ValueError
            line = (a, b, d)
            p, bound = _Y, 1
            continue
        q, size, other, i = _expr(ctx, i+1, priority)
        if line or other:
            if test or (line and other and line != other):
                raise ValueError
            line = line or other
        if op == "*":
            p *= q
            bound *= size
        else:
            p = p+q if op == "+" else p-q
            bound += size
        _check(p, bound)
    return p, bound, line, i


def _compare(tokens, params, used, grid):
    for i, op in enumerate(tokens):
        if op in ("<", ">", "[", "]", "==", "!="):
            if op == "[":
                op = "<="
            elif op == "]":
                op = ">="
            left, right = tokens[:i], tokens[i+1:]
            # Strip parentheses around a whole comparison only. Both
            # remaining sides must independently parse to completion.
            n = left.count("(") - left.count(")")
            if n:
                if n < 0 or left[:n] != ["("]*n or right[-n:] != [")"]*n:
                    raise ValueError
                left, right = left[n:], right[:-n]
            p, a = _poly(left, params, used, grid, True)
            q, b = _poly(right, params, used, grid, True)
            if (a is None) != (b is None):
                raise ValueError
            return op, p-q, a, b
    raise ValueError


def _weights(p):
    if -1000000 <= p <= 1000000:
        return (p, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    # Bias every digit before extraction to absorb any signed borrows.
    z = p + _BIAS
    mask, h = _MASK, _HALF
    w = ((z & mask)-h, ((z>>448) & mask)-h, ((z>>560) & mask)-h)
    if p.bit_length() <= 672:
        w += (0,)*7
    else:
        w += (((z>>896) & mask)-h, ((z>>1008) & mask)-h,
              ((z>>1120) & mask)-h, ((z>>1344) & mask)-h,
              ((z>>1456) & mask)-h, ((z>>1568) & mask)-h,
              ((z>>1680) & mask)-h)
    if max(w) > 1000000 or min(w) < -1000000:
        raise ValueError
    return w


def _horner(w):
    out = w[6]
    for v in (w[3], w[1], w[0]):
        if out:
            out = ("*", out, "x")
            if v:
                out = ("+", out, v)
        else:
            out = v
    return out


def _grid(tokens, params, used):
    rules = []
    start = depth = 0
    if tokens:
        tokens.append("and")
    while start < len(tokens):
        end = tokens.index("and", start)
        part = tokens[start:end]
        # Grouping a conjunction preserves rule order. Unmatched opens
        # must precede a complete test and closes must follow one.
        delta = part.count("(") - part.count(")")
        depth += delta
        if not 0 <= depth <= 23:
            raise ValueError
        if delta > 0 and part[:delta] == ["("]*delta:
            part = part[delta:]
        elif delta < 0 and part[delta:] == [")"]*(-delta):
            part = part[:delta]
        op, p, _, _ = _compare(part, params, used, True)
        if op == "!=":
            raise ValueError
        # All higher terms, if present, would make v too large.
        w = _HALF - ((p+_HALF) & _MASK)
        rest = ((p+_HALF) >> 448) + _HALF
        u = (rest & _MASK) - _HALF
        v = rest >> 112
        if abs(u) > _LIMIT or abs(v) > _LIMIT:
            raise ValueError
        if op in ("<", "<=", "=="):
            rules.append((u, v, w-int(op == "<")))
        if op in (">", ">=", "=="):
            rules.append((-u, -v, -w-int(op == ">")))
        if len(rules) > 48 or abs(rules[-1][2]) > 10**30:
            raise ValueError
        start = end+1
    if depth:
        raise ValueError
    return tuple(rules)


def _read(source, params):
    # Single-character placeholders cannot occur in the screened input.
    t = (source.replace("**"," ^ ").replace("//"," % ")
         .replace("<="," [ ").replace(">="," ] ").replace("=="," == ")
         .replace("!="," != ").replace("<"," < ").replace(">"," > ")
         .replace("("," ( ").replace(")"," ) ").replace("*"," * ")
         .replace("+"," + ").replace("-"," - ").split())
    # Each reference polynomial node consumes a distinct token.
    if len(t) > 320 or t[:2] != ["sum", "("] or t[-1] != ")":
        return None
    pos = t.index("for", 2)
    if t[pos:pos+7] != ["for", "x", "in", "range", "(", "n", ")"]:
        return None
    n = params["n"]
    if n < 0:
        return None
    used = {"n"}
    i = pos+7
    grid = t[i] == "for"
    if grid:
        if t[i:i+7] != ["for", "y", "in", "range", "(", "h", ")"]:
            return None
        if params["h"] < 0:
            return None
        used.add("h")
        i += 7
        if i >= len(t):
            return None
    charge = t[2:pos]
    alt = None
    test = None
    if i < len(t)-1:
        if t[i] != "if" or i+1 == len(t)-1:
            return None
        test = t[i+1:-1]
    elif "if" in charge and not grid:
        start = charge.index("if")
        end = charge.index("else", start+1)
        charge, test, alt = charge[:start], charge[start+1:end], charge[end+1:]
        depth = charge.count("(") - charge.count(")")
        if depth:
            if depth < 0 or charge[:depth] != ["("]*depth or alt[-depth:] != [")"]*depth:
                return None
            charge, alt = charge[depth:], alt[:-depth]

    p, first = _poly(charge, params, used, grid)
    yes = _weights(p)
    if grid:
        result = "grid", (n, params["h"], _grid(test or [], params, used), yes)
    elif test is None:
        result = "rounded", (n, *(first or (0, 0, 1)), yes)
    else:
        op, diff, left, right = _compare(test, params, used, False)
        no, second = _ZERO, None
        if alt is not None:
            q, second = _poly(alt, params, used, False)
            no = _weights(q)
        if (first and first != left) or (second and second != left):
            return None
        if left:
            result = "paired", (n, left, op, right, yes, no)
        else:
            v = ((diff+_HALF) & _MASK) - _HALF
            rest = ((diff+_HALF) >> 448) + _HALF
            b = (rest & _MASK) - _HALF
            a = rest >> 448
            if max(abs(a), abs(b), abs(v)) > 10**30:
                return None
            result = "rate", (n, ("if", op, a, b, v, _horner(yes), _horner(no)))
    return result if len(used) == len(params) else None


def read(source, params):
    """Read an ordinary formula or return None for the full parser."""
    try:
        return _read(source, params)
    except (ValueError, IndexError, KeyError, RecursionError, OverflowError):
        return None
