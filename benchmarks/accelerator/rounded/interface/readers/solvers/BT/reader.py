"""Small arithmetic reader for prechecked parameter dictionaries.

Names, including the exclusion of keywords and reserved names, are checked
by the caller. Restrict the body to 191 tokens including parentheses, require
bare decimal exponents and defer chained powers to the general reader.
"""

_LIMIT = 10**15
_INTERMEDIATE = 10**60
_PRIORITY = {"+": 1, "-": 1, "*": 2, "//": 2}
_END = ["for", "x", "in", "range", "(", "n", ")", ")"]

# Encode x**i * y**j as 4*(i+j)+j. Multiplication adds keys, and
# precisely the sums over 15 would exceed total degree three.
_KEYS = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)


def _multiply(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            k = i + j
            if k > 15:
                raise ValueError
            value = out.get(k, 0) + a*b
            # Conservatively bound partial coefficients too.
            if abs(value) > _INTERMEDIATE:
                raise ValueError
            if value:
                out[k] = value
            else:
                del out[k]
    return out


def _parse(source, params):
    n = params["n"]
    if type(n) is not int or not 0 <= n <= _LIMIT or len(params) > 64:
        return None
    if len(source) > 1024 or not source.isascii() or not source.isprintable() or "^" in source:
        return None
    # Split multi-character operators first. Never remove spaces between
    # identifiers, digits, or the two characters of a compound operator.
    words = (source.replace("**", " ^ ").replace("//", " // ")
             .replace("*", " * ").replace("+", " + ").replace("-", " - ")
             .replace("(", " ( ").replace(")", " ) ").split())
    end = len(words) - len(_END)
    if end - 2 > 191 or words[:2] != ["sum", "("] or words[end:] != _END:
        return None
    pos = 2
    used = {"n"}
    line = None
    floors = 0

    def expression(minimum):
        nonlocal pos, line, floors
        before = floors
        token = words[pos]
        pos += 1
        height = 1

        if token == "-" or token == "+":
            # Power binds more tightly than a leading sign.
            poly, child = expression(3)
            height = child + 1
            if token == "-":
                poly = {k: -v for k, v in poly.items()}
        else:
            if token == "(":
                poly, height = expression(1)
                if words[pos] != ")":
                    raise ValueError
                pos += 1
            elif token == "x":
                poly = {4: 1}
            else:
                if token.isdecimal():
                    if len(token) > 16 or (len(token) > 1 and token[0] == "0"):
                        raise ValueError
                    number = int(token)
                else:
                    if token == "n":
                        raise ValueError
                    number = params[token]
                    used.add(token)
                if type(number) is not int or abs(number) > _LIMIT:
                    raise ValueError
                poly = {0: number} if number else {}
            if words[pos] == "^":
                power = words[pos+1]
                if power not in ("0", "1", "2", "3"):
                    raise ValueError
                pos += 2
                height += 1
                if power == "0":
                    poly = {0: 1}
                elif power != "1":
                    square = _multiply(poly, poly)
                    poly = square if power == "2" else _multiply(square, poly)

        while (priority := _PRIORITY.get(words[pos], 0)) >= minimum:
            op = words[pos]
            pos += 1
            right, child = expression(priority + 1)
            height = max(height, child) + 1
            if op == "*":
                poly = _multiply(poly, right)
            elif op == "//":
                # Even a cancelled or zero-powered inner floor is forbidden.
                if before != floors or poly.keys() - {0, 4} or len(right) != 1:
                    raise ValueError
                a, b, d = poly.get(4, 0), poly.get(0, 0), right.get(0, 0)
                if not 0 < d <= _LIMIT or abs(a) > _LIMIT or abs(b) > _LIMIT:
                    raise ValueError
                if line is None:
                    line = a, b, d
                else:
                    p, q, r = line
                    if p*d != a*r or q*d != b*r:
                        raise ValueError
                floors += 1
                poly = {5: 1}
            else:
                sign = 1 if op == "+" else -1
                for k, value in right.items():
                    total = poly.get(k, 0) + sign*value
                    if abs(total) > _INTERMEDIATE:
                        raise ValueError
                    if total:
                        poly[k] = total
                    else:
                        del poly[k]
        if height > 24:
            raise ValueError
        return poly, height

    try:
        terms, _ = expression(1)
    finally:
        # Break the recursive closure's cycle so tokens can be freed now.
        del expression
    if pos != end or line is None or len(used) != len(params):
        return None
    if any(abs(v) > 10**6 for v in terms.values()):
        return None
    return n, *line, tuple(terms.get(k, 0) for k in _KEYS)


def read(source, params):
    if type(source) is not str or type(params) is not dict:
        return None
    try:
        return _parse(source, params)
    except (ValueError, KeyError, IndexError, RecursionError):
        return None
