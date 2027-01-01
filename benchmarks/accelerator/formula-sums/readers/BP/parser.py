"""Read common sums directly from tokens after the caller's input checks.

A precedence parser reduces arithmetic to sparse coefficients as it goes.
A bare rounded line stays a triple until an arithmetic operation uses it.
This distinguishes a direct comparison of two floors from one involving
other arithmetic. Unsupported syntax, complex trees and uncertain bounds
return None for the full reader.
"""

_LIMIT = 10**15
_WIDE = 10**60
_ZERO = (0,) * 10


# For x^i y^j use key 4*(i+j)+j. Keys add under multiplication and any
# degree above three gives a key >= 16. Bound partial products too.
def _product(p, q):
    out = {}
    for i, a in p.items():
        for j, b in q.items():
            k = i+j
            if k >= 16:
                raise ValueError
            value = out.get(k, 0) + a*b
            if abs(value) > _WIDE:
                raise ValueError
            if value:
                out[k] = value
            else:
                out.pop(k, None)
    return out


def _add(out, q, sign):
    # Both operands belong to this expression and the left one is consumed.
    for k, b in q.items():
        value = out.get(k, 0) + sign*b
        if abs(value) > _WIDE:
            raise ValueError
        if value:
            out[k] = value
        else:
            out.pop(k, None)
    return out


def _weights(p):
    if type(p) is tuple:
        return (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)
    if not p:
        return _ZERO
    if max(map(abs, p.values())) > 10**6:
        raise ValueError
    g = p.get
    return (g(0,0), g(4,0), g(5,0), g(8,0), g(9,0), g(10,0),
            g(12,0), g(13,0), g(14,0), g(15,0))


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


def _outer(part):
    """Remove only parentheses surrounding an entire test or conditional."""
    while part[0] == "(" and part[-1] == ")":
        level = 0
        for i, token in enumerate(part):
            if token == "(":
                level += 1
            elif token == ")":
                level -= 1
                if not level:
                    break
        if level or i != len(part)-1:
            break
        part = part[1:-1]
    return part


def _conditions(part, depth=0):
    """Split conjunctions only at the current parenthesis level."""
    if depth > 24:
        raise ValueError
    part = _outer(part)
    if "and" not in part:
        yield part
        return
    start = level = 0
    for i, token in enumerate(part):
        if token == "(":
            level += 1
        elif token == ")":
            level -= 1
        elif token == "and" and not level:
            yield from _conditions(part[start:i], depth+1)
            start = i+1
    if not start or level:
        raise ValueError
    yield from _conditions(part[start:], depth+1)


def _request(source, params):
    n = params["n"]
    if n < 0 or not source.startswith(("sum", "(")) or not source.endswith(")"):
        return None
    # Protect compound operators with characters outside the input alphabet.
    # Keep each name or decimal intact, including a malformed joined token.
    if "^" in source or "{" in source or "}" in source:
        return None
    s = source.replace("**", " ^ ").replace("//", " // ")
    if "<" in s or ">" in s or "=" in s:
        s = (s.replace("<=", " { ").replace(">=", " } ")
             .replace("==", " == ").replace("!=", " != ")
             .replace("<", " < ").replace(">", " > "))
    tokens = (s.replace("(", " ( ").replace(")", " ) ").replace("*", " * ")
              .replace("+", " + ").replace("-", " - ").split())
    # Every visited arithmetic node consumes at least one token.
    if len(tokens) > 280:
        return None
    if tokens[0] == "(":
        tokens = _outer(tokens)
    if tokens[:2] != ["sum", "("] or tokens[-1] != ")":
        return None
    if tokens[2] == "(" and tokens[-3] == ")":
        tokens = ["sum", "("] + _outer(tokens[2:-1]) + [")"]
    end = tokens.index("for")
    charge = tokens[2:end]
    loops = tokens[end:-1]
    if loops[:7] != ["for", "x", "in", "range", "(", "n", ")"]:
        return None
    used = {"n"}
    grid = loops[7:8] == ["for"]
    i = 7
    if grid:
        if loops[7:14] != ["for", "y", "in", "range", "(", "h", ")"] or params["h"] < 0:
            return None
        used.add("h")
        i = 14
    cond = other = None
    if i < len(loops):
        if loops[i] != "if":
            return None
        cond = loops[i+1:]
    if "if" in charge:
        if grid or cond is not None:
            return None
        body = _outer(charge)
        i = body.index("if")
        j = body.index("else", i+1)
        charge, cond, other = body[:i], body[i+1:j], body[j+1:]

    def number(token):
        if token.isdecimal():
            if len(token) > 16 or (token[0] == "0" and len(token) > 1):
                raise ValueError
            value = int(token)
            if value > _LIMIT:
                raise ValueError
            return value
        value = params[token]
        used.add(token)
        return value

    def arithmetic(part):
        # Each part is a fresh local slice. A sentinel ends the infix loop.
        part.append("")
        pos = ops = floors = 0
        line = None

        def expr(level):
            nonlocal pos, ops, floors, line
            before = floors
            token = part[pos]
            pos += 1
            if token == "(":
                p = expr(0)
                if part[pos] != ")":
                    raise ValueError
                pos += 1
            elif token in ("+", "-"):
                ops += 1
                # A power binds inside a leading sign, a floor outside.
                p = expr(2)
                if type(p) is tuple:
                    p = {5: 1}
                if token == "-":
                    p = {k: -v for k, v in p.items()}
            elif token == "x":
                p = {4: 1}
            elif token == "y" and grid:
                p = {5: 1}
            else:
                v = number(token)
                p = {0: v} if v else {}
            while True:
                op = part[pos]
                if op in ("+", "-"):
                    rank = 1
                elif op in ("*", "//"):
                    rank = 2
                elif op == "^":
                    rank = 3
                else:
                    return p
                if rank <= level:
                    return p
                pos += 1
                ops += 1
                if op in ("//", "^"):
                    # Only an atomic divisor or literal exponent, possibly
                    # wrapped. A following power would bind to this operand.
                    start = pos
                    while part[pos] == "(":
                        pos += 1
                    atom = part[pos]
                    wraps = pos-start
                    pos += 1
                    while wraps:
                        if part[pos] != ")":
                            raise ValueError
                        pos += 1
                        wraps -= 1
                    if part[pos] == "^":
                        raise ValueError
                if op == "//":
                    # The numerator must be free of rounded terms, even
                    # if such terms would cancel in its coefficients.
                    if grid or before != floors or type(p) is tuple or not p.keys() <= {0, 4}:
                        raise ValueError
                    d = number(atom)
                    a, b = p.get(4, 0), p.get(0, 0)
                    if d < 1 or abs(a) > _LIMIT or abs(b) > _LIMIT:
                        raise ValueError
                    p = (a, b, d)
                    if line is not None and p != line:
                        raise ValueError
                    line = p
                    floors += 1
                    continue
                if type(p) is tuple:
                    p = {5: 1}
                if op == "^":
                    if atom not in ("2", "3"):
                        raise ValueError
                    square = _product(p, p)
                    p = square if atom == "2" else _product(square, p)
                else:
                    q = expr(rank)
                    if type(q) is tuple:
                        q = {5: 1}
                    p = _product(p, q) if op == "*" else _add(p, q, 1 if op == "+" else -1)

        try:
            out = expr(0)
        finally:
            del expr  # Release the recursive closure and its local tokens.
        # Even a completely skewed tree has depth at most 1 + ops.
        if pos != len(part)-1 or ops > 31:
            raise ValueError
        return out, line

    def compare(part):
        part = _outer(part)
        for i, op in enumerate(part):
            if op in ("<", ">", "==", "!=", "{", "}"):
                op = "<=" if op == "{" else ">=" if op == "}" else op
                a, la = arithmetic(part[:i])
                b, lb = arithmetic(part[i+1:])
                if la is not None or lb is not None:
                    if type(a) is not tuple or type(b) is not tuple:
                        raise ValueError
                    return op, a, b
                return op, _add(a, b, -1), None
        raise ValueError

    p, line = arithmetic(charge)
    yes = _weights(p)
    if grid:
        rules = []
        if cond is not None:
            for term in _conditions(cond):
                op, p, _ = compare(term)
                if op == "!=" or not p.keys() <= {0, 4, 5}:
                    return None
                u, v, w = p.get(4, 0), p.get(5, 0), -p.get(0, 0)
                if op in ("<", "<=", "=="):
                    rules.append((u, v, w-int(op == "<")))
                if op in (">", ">=", "=="):
                    rules.append((-u, -v, -w-int(op == ">")))
                if len(rules)>48 or abs(u)>_LIMIT or abs(v)>_LIMIT or abs(rules[-1][2])>10**30:
                    return None
        result = "grid", (n, params["h"], tuple(rules), yes)
    elif cond is None:
        result = "rounded", (n, *(line or (0, 0, 1)), yes)
    else:
        no, alt = _ZERO, None
        if other is not None:
            p, alt = arithmetic(other)
            no = _weights(p)
        op, p, right = compare(cond)
        if right is not None:
            if (line is not None and line != p) or (alt is not None and alt != p):
                return None
            result = "paired", (n, p, op, right, yes, no)
        else:
            if line or alt or not p.keys() <= {0, 4, 8} or max(map(abs, p.values()), default=0)>10**30:
                return None
            tree = ("if", op, p.get(8, 0), p.get(4, 0), p.get(0, 0), _tree(yes), _tree(no))
            result = "rate", (n, tree)
    return result if used == params.keys() else None


def read(source, params):
    """Try the bounded token grammar. Decline unsupported forms."""
    try:
        return _request(source, params)
    except (ValueError, KeyError, IndexError, RecursionError, TypeError, OverflowError):
        return None
