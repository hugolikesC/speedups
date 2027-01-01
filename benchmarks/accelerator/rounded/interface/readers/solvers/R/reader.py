"""Read a single rounded sum, returning None for the ordinary parser to try."""

# Encode x**i * y**j by 4*(i+j)+j. Codes add under multiplication,
# and every degree above three has a code greater than 15.
_CODES = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_LIMIT = 10**15
_INTERMEDIATE = 10**60
_END = " for x in range(n))"


def _product(p, q):
    out = {}
    for i, a in p.items():
        for j, b in q.items():
            k = i + j
            if k > 15:
                raise ValueError
            v = out.get(k, 0) + a*b
            # Conservatively check partial sums too.
            if abs(v) > _INTERMEDIATE:
                raise ValueError
            if v:
                out[k] = v
            else:
                del out[k]
    return out


def _divide(p, q, lines):
    if any(k != 0 and k != 4 for k in p) or len(q) != 1:
        raise ValueError
    a, b, d = p.get(4, 0), p.get(0, 0), q.get(0, 0)
    if not 0 < d <= _LIMIT or abs(a) > _LIMIT or abs(b) > _LIMIT:
        raise ValueError
    if lines:
        u, v, w = lines[0]
        if u*d != a*w or v*d != b*w:
            raise ValueError
    lines.append((a, b, d))
    return {5: 1}


def _parse(tokens, params, used, lines, precedence=0):
    # Keeping the number of floors seen on entry catches nesting even
    # when a power of zero or cancellation erases a rounded term.
    before = len(lines)
    signs = 0
    negate = False
    token = tokens.pop()
    while token == "-" or token == "+":
        signs += 1
        if token == "-":
            negate = not negate
        token = tokens.pop()

    depth = 1
    if token == "(":
        left, depth = _parse(tokens, params, used, lines)
        if tokens.pop() != ")":
            raise ValueError
    elif token == "x":
        left = {4: 1}
    elif token.isdecimal():
        if len(token) > 16 or (len(token) > 1 and token[0] == "0"):
            raise ValueError
        value = int(token)
        if value > _LIMIT:
            raise ValueError
        left = {0: value} if value else {}
    elif token != "n" and token in params:
        used.add(token)
        value = params[token]
        if type(value) is not int or abs(value) > _LIMIT:
            raise ValueError
        left = {0: value} if value else {}
    else:
        raise ValueError

    # One unsigned literal exponent per atom. A second power requires
    # parentheses. In Python the power binds more tightly than the signs.
    if tokens[-1] == "^":
        tokens.pop()
        exponent = tokens.pop()
        if exponent == "0":
            left = {0: 1}
        elif exponent == "2":
            left = _product(left, left)
        elif exponent == "3":
            left = _product(_product(left, left), left)
        elif exponent != "1":
            raise ValueError
        depth += 1
    if negate:
        for k in left:
            left[k] = -left[k]
    depth += signs

    # Equal ranks stay in this loop for left association. Only a tighter
    # operator is absorbed by the recursive call for the right operand.
    while True:
        op = tokens[-1]
        if op == "+" or op == "-":
            rank = 1
        elif op == "*" or op == "//":
            rank = 2
        else:
            break
        if rank <= precedence:
            break
        tokens.pop()
        right, other = _parse(tokens, params, used, lines, rank)
        depth = 1 + max(depth, other)
        if op == "*":
            left = _product(left, right)
        elif op == "//":
            if len(lines) != before:
                raise ValueError
            left = _divide(left, right, lines)
        else:
            for k, value in right.items():
                v = left.get(k, 0) + (value if op == "+" else -value)
                if abs(v) > _INTERMEDIATE:
                    raise ValueError
                if v:
                    left[k] = v
                else:
                    del left[k]
    return left, depth


def read(source, params):
    # Parameter names are prechecked by the caller. Accept the usual
    # wrapper spelling and at most 64 pairs of grouping parentheses.
    if type(source) is not str or type(params) is not dict:
        return None
    if not 1 <= len(params) <= 64 or not 1 <= len(source) <= 1024:
        return None
    if not source.isascii() or not source.isprintable() or "^" in source:
        return None
    source = source.strip(" ")
    if not source.startswith("sum(") or not source.endswith(_END):
        return None
    n = params.get("n")
    if type(n) is not int or not 0 <= n <= _LIMIT:
        return None

    # Isolate operators before splitting so spaces never join two tokens.
    # A caret, forbidden in the original input, stands for adjacent stars.
    body = source[4:-len(_END)]
    tokens = (body.replace("**", " ^ ").replace("//", " // ")
              .replace("*", " * ").replace("+", " + ").replace("-", " - ")
              .replace("(", " ( ").replace(")", " ) ").split())
    # Each token except a grouping parenthesis accounts for one node,
    # including each unary sign and each literal exponent.
    groups = tokens.count("(")
    if groups > 64 or groups != tokens.count(")") or len(tokens)-2*groups > 191:
        return None

    tokens.append("")
    tokens.reverse()
    used, lines = {"n"}, []
    try:
        terms, depth = _parse(tokens, params, used, lines)
    except (IndexError, KeyError, ValueError, RecursionError):
        return None
    if len(tokens) != 1 or depth > 24 or not lines or len(used) != len(params):
        return None
    if any(abs(v) > 10**6 for v in terms.values()):
        return None
    return (n, *lines[0], tuple(terms.get(k, 0) for k in _CODES))
