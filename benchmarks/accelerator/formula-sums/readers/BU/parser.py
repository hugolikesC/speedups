"""First-call subset reader for integer sum generators.

Bind scalars while parsing. A variable term is a (key, coefficient) tuple
until a sum needs a sparse dictionary. The key is four times total degree
plus the exponent of the second variable. Keys add under multiplication,
and any product whose key reaches 16 exceeds the cubic degree limit.

The caller has checked the character set and parameter types and names.
Leave noncanonical generator syntax, nested conjunctions and unusually
long expressions to the full reader. No expression or plan is retained.
"""

_LIMIT = 10**15
_MAX = 10**60
_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_ZERO = (0,) * 10


def _mapping(p):
    if type(p) is dict:
        return p
    if type(p) is tuple:
        return {p[0]: p[1]}
    return {0: p} if p else {}


def _add(p, q, sign):
    if not q:
        return p
    if type(p) is not dict and type(q) is not dict:
        a, u = p if type(p) is tuple else (0, p)
        b, v = q if type(q) is tuple else (0, q)
        if a != b:
            if not u:
                return q if sign == 1 else (b, -v)
            return {a: u, b: sign*v}
        r = u + sign*v
        if abs(r) > _MAX:
            raise ValueError
        return (a, r) if a and r else r
    out = p.copy() if type(p) is dict else _mapping(p)
    for k, v in _mapping(q).items():
        r = out.get(k, 0) + sign*v
        if abs(r) > _MAX:
            raise ValueError
        if r:
            out[k] = r
        else:
            del out[k]
    return out


def _mul(p, q):
    if not p or not q:
        return 0
    if type(p) is not dict and type(q) is not dict:
        a, u = p if type(p) is tuple else (0, p)
        b, v = q if type(q) is tuple else (0, q)
        k, value = a+b, u*v
        if k >= 16 or abs(value) > _MAX:
            raise ValueError
        return (k, value) if k else value
    out = {}
    right = _mapping(q).items()
    for a, u in _mapping(p).items():
        for b, v in right:
            k = a+b
            if k >= 16:
                raise ValueError
            r = out.get(k, 0) + u*v
            if abs(r) > _MAX:
                raise ValueError
            if r:
                out[k] = r
            else:
                del out[k]
    return out


def _weights(p):
    if not p:
        return _ZERO
    if type(p) is int:
        if abs(p) > 10**6:
            raise ValueError
        return (p, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    terms = _mapping(p)
    for value in terms.values():
        if abs(value) > 10**6:
            raise ValueError
    return tuple(terms.get(k, 0) for k in _ORDER)


def _tree(c):
    value = c[6]
    for k in (3, 1, 0):
        if value:
            value = ("*", value, "x")
            if c[k]:
                value = ("+", value, c[k])
        else:
            value = c[k]
    return value


def read(source, params):
    try:
        # Placeholders are outside the caller's alphabet. Split operators
        # before splitting whitespace, so '* *' cannot become a power.
        t = (source.replace("**", " ^ ").replace("//", " % ")
             .replace("<=", " [ ").replace(">=", " ] ")
             .replace("==", " == ").replace("!=", " != ")
             .replace("(", " ( ").replace(")", " ) ")
             .replace("+", " + ").replace("-", " - ").replace("*", " * ")
             .replace("<", " < ").replace(">", " > ").split())
        if len(t) > 256 or t[:2] != ["sum", "("] or t[-1] != ")":
            return None
        return _read(t, params)
    except (ValueError, KeyError, IndexError, RecursionError):
        return None


def _read(t, params):
    unused = params.copy()
    n = unused.pop("n")
    loop = t.index("for")
    tail = loop + 7
    last = len(t) - 1
    if n < 0 or t[loop:tail] != ["for", "x", "in", "range", "(", "n", ")"]:
        return None
    grid = t[tail] == "for"
    if grid:
        h = unused.pop("h")
        if h < 0 or t[tail:tail+7] != ["for", "y", "in", "range", "(", "h", ")"]:
            return None
        tail += 7

    pos = 2
    line = None
    exact = False
    floors = 0

    def number(token):
        if token.isdecimal():
            if len(token) > 16 or (len(token) > 1 and token[0] == "0"):
                raise ValueError
            value = int(token)
            if value > _LIMIT:
                raise ValueError
            return value
        unused.pop(token, None)
        return params[token]

    # Pass the recursive function explicitly to avoid retaining the input.
    def expression(rank, recurse):
        nonlocal pos, line, exact, floors
        before = floors
        sign = 1
        signed = False
        while t[pos] in ("+", "-"):
            signed = True
            if t[pos] == "-":
                sign = -sign
            pos += 1
        token = t[pos]
        pos += 1
        exact = False
        if token == "(":
            value = recurse(0, recurse)
            if t[pos] != ")":
                raise ValueError
            pos += 1
        elif token == "x":
            value = (4, 1)
        elif grid and token == "y":
            value = (5, 1)
        else:
            value = number(token)
        if t[pos] == "^":
            power = t[pos+1]
            if power not in ("2", "3"):
                raise ValueError
            pos += 2
            squared = _mul(value, value)
            value = squared if power == "2" else _mul(squared, value)
            exact = False
        if signed:
            if sign < 0:
                value = _mul(-1, value)
            exact = False
        while rank < 2:
            op = t[pos]
            if op == "*":
                pos += 1
                value = _mul(value, recurse(2, recurse))
            elif op == "%":
                # A floor anywhere in this numerator invalidates it,
                # even if that earlier term cancelled algebraically.
                if grid or floors != before:
                    raise ValueError
                d = number(t[pos+1])
                p = _mapping(value)
                a, b = p.get(4, 0), p.get(0, 0)
                if d < 1 or abs(a) > _LIMIT or abs(b) > _LIMIT or p.keys() - {0, 4}:
                    raise ValueError
                if line is not None and line != (a, b, d):
                    raise ValueError
                line = (a, b, d)
                pos += 2
                floors += 1
                value = (5, 1)
                exact = True
                continue
            elif not rank and op in ("+", "-"):
                pos += 1
                value = _add(value, recurse(1, recurse), 1 if op == "+" else -1)
            else:
                break
            exact = False
        return value

    def part():
        nonlocal line
        line = None
        start = pos
        value = expression(0, expression)
        # A leaf plus all unary and binary operators bounds tree depth.
        # The whole token cap also bounds aggregate nodes and nesting.
        if pos-start > 31 and sum(s in ("+", "-", "*", "%", "^")
                                  for s in t[start:pos]) > 31:
            raise ValueError
        return value, line, exact

    # Parentheses enclosing an entire conditional are outside its three
    # arithmetic parts. Count unmatched opens in the first part only.
    if t[pos] == "(" and t[loop-1] == ")" and "if" in t[pos:loop]:
        head = t[pos:t.index("if")]
        wrap = head.count("(") - head.count(")")
        if wrap:
            if wrap < 0 or t[pos:pos+wrap] != ["("]*wrap or t[loop-wrap:loop] != [")"]*wrap:
                return None
            pos += wrap
            loop -= wrap
    price, charge_line, _ = part()
    yes = _weights(price)
    branch = pos != loop
    if branch:
        if grid or t[pos] != "if" or tail != last:
            return None
    else:
        pos = tail
        if pos == last:
            if unused:
                return None
            if grid:
                return "grid", (n, h, (), yes)
            return "rounded", (n, *(charge_line or (0, 0, 1)), yes)
        if t[pos] != "if":
            return None

    rules = []
    while True:
        pos += 1
        # Is an opening parenthesis around the whole comparison, or
        # just its left operand? Only unmatched leading opens can wrap it.
        wrap = 0
        if t[pos] == "(":
            j = pos
            while t[j] not in ("[", "]", "<", ">", "==", "!="):
                wrap += (t[j] == "(") - (t[j] == ")")
                j += 1
            if wrap < 0 or t[pos:pos+wrap] != ["("]*wrap:
                return None
            pos += wrap
        a, left, left_floor = part()
        op = t[pos]
        if op == "[":
            op = "<="
        elif op == "]":
            op = ">="
        elif op not in ("<", ">", "==", "!="):
            return None
        pos += 1
        b, right, right_floor = part()
        if wrap:
            if t[pos:pos+wrap] != [")"]*wrap:
                return None
            pos += wrap
        if not grid:
            break
        p = _mapping(_add(a, b, -1))
        if op == "!=" or p.keys() - {0, 4, 5}:
            return None
        u, v, w = p.get(4, 0), p.get(5, 0), -p.get(0, 0)
        if op in ("<", "<=", "=="):
            rules.append((u, v, w - (op == "<")))
        if op in (">", ">=", "=="):
            rules.append((-u, -v, -w - (op == ">")))
        if abs(u) > _LIMIT or abs(v) > _LIMIT or abs(rules[-1][2]) > 10**30 or len(rules) > 48:
            return None
        if pos == last:
            if unused:
                return None
            return "grid", (n, h, tuple(rules), yes)
        if t[pos] != "and":
            return None

    no, alt = _ZERO, None
    if branch:
        if t[pos] != "else":
            return None
        pos += 1
        price, alt, _ = part()
        no = _weights(price)
    if pos != (loop if branch else last) or unused:
        return None
    if left or right:
        if not (left_floor and right_floor) or charge_line not in (None, left) or alt not in (None, left):
            return None
        return "paired", (n, left, op, right, yes, no)
    if charge_line or alt:
        return None
    p = _mapping(_add(a, b, -1))
    if p.keys() - {0, 4, 8} or any(abs(v) > 10**30 for v in p.values()):
        return None
    return "rate", (n, ("if", op, p.get(8, 0), p.get(4, 0), p.get(0, 0),
                         _tree(yes), _tree(no)))
