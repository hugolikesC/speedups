"""Read compact cubic sums, returning None for the full reader on uncertainty."""

# A monomial x**i * y**j has key 4*i + 5*j. The keys of degree k
# run from 4*k to 5*k. Through degree three these intervals are disjoint,
# and every product of higher degree has key at least 16.
_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_BOUND = 10**15
_INTERMEDIATE = 10**60


def _product(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            k = i + j
            if k > 15:
                raise ValueError
            value = out.get(k, 0) + a * b
            if abs(value) > _INTERMEDIATE:
                raise ValueError
            if value:
                out[k] = value
            else:
                out.pop(k, None)
    return out


def _read(source, params):
    # Parameter names are prechecked by the caller. Only ASCII spaces may
    # separate tokens. Reserve ^ internally for an adjacent pair of stars.
    if not (1 <= len(source) <= 1024 and source.isascii() and source.isprintable()):
        return None
    if "^" in source or not (1 <= len(params) <= 64):
        return None
    n = params["n"]
    if type(n) is not int or not 0 <= n <= _BOUND:
        return None
    s = source.replace("**", " ^ ").replace("//", " // ")
    for mark in "()*+-":
        s = s.replace(mark, " " + mark + " ")
    tokens = s.split()
    if tokens[:2] != ["sum", "("] or tokens[-8:] != [
        "for", "x", "in", "range", "(", "n", ")", ")"
    ]:
        return None
    # Count parentheses too, conservatively limiting syntax and recursion.
    end = len(tokens) - 8
    if not 1 <= end - 2 <= 191:
        return None

    pos = 2
    used = {"n"}
    line = None
    floors = 0

    def parse(minimum):
        nonlocal pos, line, floors
        # Keep the number of floors seen before this subtree. Algebraic
        # cancellation must never hide a nested floor in either operand.
        before = floors
        token = tokens[pos]
        pos += 1
        height = 1
        if token in ("+", "-"):
            left, height = parse(3)
            height += 1
            if token == "-":
                left = {k: -v for k, v in left.items()}
        else:
            if token == "(":
                left, height = parse(1)
                if tokens[pos] != ")":
                    raise ValueError
                pos += 1
            elif token == "x":
                left = {4: 1}
            else:
                if token.isdecimal():
                    if len(token) > 16 or (len(token) > 1 and token[0] == "0"):
                        raise ValueError
                    value = int(token)
                else:
                    if token == "n" or not token[0].isalpha() or not token.isidentifier():
                        raise ValueError
                    value = params[token]
                    used.add(token)
                if type(value) is not int or abs(value) > _BOUND:
                    raise ValueError
                left = {0: value} if value else {}

            # Power binds before a leading sign. Parenthesized exponents
            # and right-associated powers are left to the ordinary reader.
            if tokens[pos] == "^":
                exponent = tokens[pos + 1]
                if exponent not in ("0", "1", "2", "3"):
                    raise ValueError
                pos += 2
                height += 1
                if exponent == "0":
                    left = {0: 1}
                elif exponent != "1":
                    square = _product(left, left)
                    left = square if exponent == "2" else _product(square, left)

        while True:
            op = tokens[pos]
            if op in ("+", "-"):
                precedence = 1
            elif op in ("*", "//"):
                precedence = 2
            else:
                break
            if precedence < minimum:
                break
            pos += 1
            right, rhs_height = parse(precedence + 1)
            height = max(height, rhs_height) + 1
            if op == "*":
                left = _product(left, right)
            elif op == "//":
                if floors != before or left.keys() - {0, 4} or right.keys() != {0}:
                    raise ValueError
                a, b, d = left.get(4, 0), left.get(0, 0), right[0]
                if not (0 < d <= _BOUND and abs(a) <= _BOUND and abs(b) <= _BOUND):
                    raise ValueError
                if line is None:
                    line = (a, b, d)
                else:
                    p, q, r = line
                    if a*r != p*d or b*r != q*d:
                        raise ValueError
                floors += 1
                left = {5: 1}
            else:
                sign = 1 if op == "+" else -1
                for k, v in right.items():
                    value = left.get(k, 0) + sign*v
                    if abs(value) > _INTERMEDIATE:
                        raise ValueError
                    if value:
                        left[k] = value
                    else:
                        left.pop(k, None)
        if height > 24:
            raise ValueError
        return left, height

    try:
        result, _ = parse(1)
    finally:
        del parse  # Release the recursive closure and its input on every exit.
    if pos != end or line is None or len(used) != len(params):
        return None
    if any(abs(v) > 10**6 for v in result.values()):
        return None
    return n, *line, tuple(result.get(k, 0) for k in _ORDER)


def read(source, params):
    """Try one generator with a single rational line and small literal powers."""
    if type(source) is not str or type(params) is not dict:
        return None
    try:
        return _read(source, params)
    except (IndexError, KeyError, ValueError, RecursionError):
        return None
