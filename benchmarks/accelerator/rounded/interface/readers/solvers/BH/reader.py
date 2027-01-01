"""Read a compact sum directly into its polynomial, or decline with None.

The caller prechecks parameter names, including keywords and reserved names.
We require an exact generator wrapper, bare exponents and at most 64 levels
of parser recursion including grouping parentheses.
"""

_END = " for x in range(n))"
_BOUND = 10**15
_LIMIT = 10**60


# A monomial key is 8 * total degree + exponent of y. Even two cubics
# have at most six y factors, so adding keys cannot carry into the degree.
def _product(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            key = i + j
            if key >= 32:
                raise ValueError
            v = out.get(key, 0) + a * b
            # Conservatively bound partial coefficients too.
            if abs(v) > _LIMIT:
                raise ValueError
            if v:
                out[key] = v
            else:
                del out[key]
    return out


def _merge(left, right, sign):
    # Every branch creates fresh storage, so the left operand is private.
    for key, b in right.items():
        v = left.get(key, 0) + sign * b
        if abs(v) > _LIMIT:
            raise ValueError
        if v:
            left[key] = v
        else:
            del left[key]
    return left


def read(source, params):
    """Accept only the supported grammar and return the first floor's units."""
    if type(source) is not str or type(params) is not dict:
        return None
    if not 1 <= len(source) <= 1024 or not source.isascii() or not 1 <= len(params) <= 64:
        return None
    source = source.strip(" ")
    if not source.startswith("sum(") or not source.endswith(_END):
        return None

    # A sentinel closes only the outer expression. Missing real closing
    # parentheses consume it and fail the final position check.
    body = source[4:-len(_END)] + ")"
    i = nodes = 0
    line = None
    used = {"n"}

    def parse(limit, level):
        nonlocal i, nodes, line
        if level > 64:
            raise ValueError
        while body[i] == " ":
            i += 1
        ch = body[i]
        i += 1
        if ch == "+" or ch == "-":
            # Unary signs bind less tightly than powers, more than products.
            value, depth, rounded = parse(2, level + 1)
            nodes += 1
            depth += 1
            if ch == "-":
                for key in value:
                    value[key] = -value[key]
        else:
            depth, rounded = 1, False
            if ch == "(":
                value, depth, rounded = parse(0, level + 1)
                if body[i] != ")":
                    raise ValueError
                i += 1
            elif ch.isalpha():
                begin = i - 1
                while body[i].isalnum() or body[i] == "_":
                    i += 1
                name = body[begin:i]
                nodes += 1
                if name == "x":
                    value = {8: 1}
                elif name == "n":
                    raise ValueError
                else:
                    v = params[name]
                    if type(v) is not int or abs(v) > _BOUND:
                        raise ValueError
                    used.add(name)
                    value = {0: v} if v else {}
            elif ch.isdigit():
                begin = i - 1
                while body[i].isdigit():
                    i += 1
                size = i - begin
                if size > 16 or (ch == "0" and size != 1):
                    raise ValueError
                v = int(body[begin:i])
                if v > _BOUND:
                    raise ValueError
                value = {0: v} if v else {}
                nodes += 1
            else:
                raise ValueError

            while body[i] == " ":
                i += 1
            if body[i] == "*" and body[i + 1] == "*":
                i += 2
                while body[i] == " ":
                    i += 1
                exponent = body[i]
                i += 1
                nodes += 2
                depth += 1
                if exponent == "0":
                    value = {0: 1}
                elif exponent == "2":
                    value = _product(value, value)
                elif exponent == "3":
                    value = _product(_product(value, value), value)
                elif exponent != "1":
                    raise ValueError

        while True:
            while body[i] == " ":
                i += 1
            op = body[i]
            if op == ")":
                break
            if op == "+" or op == "-":
                precedence = 1
            elif op == "*" or (op == "/" and body[i + 1] == "/"):
                precedence = 2
            else:
                raise ValueError
            if precedence <= limit:
                break
            i += 2 if op == "/" else 1
            other, height, nested = parse(precedence, level + 1)
            nodes += 1
            depth = max(depth, height) + 1
            if op == "/":
                # Remember syntax even if a prior floor vanished algebraically.
                if rounded or nested or value.keys() - {0, 8} or other.keys() != {0}:
                    raise ValueError
                a, b, d = value.get(8, 0), value.get(0, 0), other[0]
                if d <= 0 or max(abs(a), abs(b), d) > _BOUND:
                    raise ValueError
                if line is None:
                    line = a, b, d
                elif line[0] * d != a * line[2] or line[1] * d != b * line[2]:
                    raise ValueError
                value, rounded = {9: 1}, True
            else:
                if op == "*":
                    value = _product(value, other)
                else:
                    value = _merge(value, other, 1 if op == "+" else -1)
                rounded = rounded or nested
        if depth > 24 or nodes > 191:
            raise ValueError
        return value, depth, rounded

    try:
        n = params["n"]
        if type(n) is not int or not 0 <= n <= _BOUND:
            return None
        terms, _, _ = parse(0, 1)
        if i != len(body) - 1 or line is None or len(used) != len(params):
            return None
        for v in terms.values():
            if abs(v) > 10**6:
                return None
        get = terms.get
        c = (get(0, 0), get(8, 0), get(9, 0), get(16, 0), get(17, 0),
             get(18, 0), get(24, 0), get(25, 0), get(26, 0), get(27, 0))
        return (n, *line, c)
    except (ValueError, KeyError, IndexError, RecursionError):
        return None
    finally:
        # Drop the recursive closure and the inputs it holds on either path.
        parse = None
