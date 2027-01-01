"""Parse plain rounded sums with prechecked parameter names.

Require the ordinary generator header and a bare digit after **. Decline
more than 100 body parentheses pairs or an oversized partial product sum.
A declined expression can still go to the full reader.
"""

_BOUND = 10**15
_LIMIT = 10**60

# Encode x**i * y**j by 4*(i+j) + j. Addition of codes multiplies
# monomials, and every product of degree above three has code >= 16.
_KEYS = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)


def _multiply(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            key = i + j
            if key >= 16:
                raise ValueError
            v = out.get(key, 0) + a * b
            if abs(v) > _LIMIT:
                raise ValueError
            if v:
                out[key] = v
            else:
                del out[key]
    return out


def _floor(left, right, lines):
    # Only the constant and linear x codes are at most 4.
    if max(left, default=0) > 4 or len(right) != 1 or 0 not in right:
        raise ValueError
    a, b, d = left.get(4, 0), left.get(0, 0), right[0]
    if abs(a) > _BOUND or abs(b) > _BOUND or not 1 <= d <= _BOUND:
        raise ValueError
    if lines:
        p, q, r = lines[0]
        if a * r != p * d or b * r != q * d:
            raise ValueError
        lines.append(lines[0])
    else:
        lines.append((a, b, d))
    return {5: 1}


def _parse(tokens, pos, level, params, used, lines):
    # The result carries tree height and the first unconsumed token.
    # Record floors even when multiplication by zero erases their terms.
    before = len(lines)
    token = tokens[pos]
    pos += 1
    if token in ("+", "-"):
        left, height, pos = _parse(tokens, pos, 3, params, used, lines)
        if token == "-":
            left = {k: -v for k, v in left.items()}
        height += 1
    else:
        height = 1
        if token == "(":
            left, height, pos = _parse(tokens, pos, 1, params, used, lines)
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
                if token == "n":
                    raise ValueError
                value = params[token]
                used.add(token)
            if type(value) is not int or abs(value) > _BOUND:
                raise ValueError
            left = {0: value} if value else {}

        # Power binds before unary signs. Only one power per primary,
        # since a chained exponent would itself be an expression.
        if tokens[pos] == "^":
            exponent = tokens[pos + 1]
            if exponent == "0":
                left = {0: 1}
            elif exponent == "2":
                left = _multiply(left, left)
            elif exponent == "3":
                left = _multiply(_multiply(left, left), left)
            elif exponent != "1":
                raise ValueError
            pos += 2
            height += 1

    # Each right operand admits only operators of higher precedence.
    while level < 3:
        op = tokens[pos]
        if op in ("*", "//"):
            next_level = 3
        elif level == 1 and op in ("+", "-"):
            next_level = 2
        else:
            break
        right, h, pos = _parse(tokens, pos + 1, next_level, params, used, lines)
        height = 1 + max(height, h)
        if op == "//":
            if len(lines) != before:
                raise ValueError
            left = _floor(left, right, lines)
        elif op == "*":
            left = _multiply(left, right)
        else:
            sign = 1 if op == "+" else -1
            for k, v in right.items():
                total = left.get(k, 0) + sign * v
                if abs(total) > _LIMIT:
                    raise ValueError
                if total:
                    left[k] = total
                else:
                    del left[k]
    return left, height, pos


def read(source, params):
    """Return the five exact arguments, or None for the ordinary reader."""
    if type(source) is not str or type(params) is not dict:
        return None
    if not 1 <= len(source) <= 1024 or not 1 <= len(params) <= 64:
        return None
    if "//" not in source or "^" in source or not source.isascii() or not source.isprintable():
        return None
    n = params.get("n")
    if type(n) is not int or not 0 <= n <= _BOUND:
        return None

    # Mark adjacent stars before splitting. Spaces never join tokens.
    words = (source.replace("**", " ^ ").replace("//", " // ")
             .replace("*", " * ").replace("+", " + ").replace("-", " - ")
             .replace("(", " ( ").replace(")", " ) ").split())
    if words[:2] != ["sum", "("] or words[-8:] != [
            "for", "x", "in", "range", "(", "n", ")", ")"]:
        return None
    # Each body node contributes one token, excluding grouping parentheses.
    pairs = words.count("(") - 2
    if pairs > 100 or words.count(")") != pairs + 2 or len(words) - 10 - 2 * pairs > 191:
        return None
    used = {"n"}
    lines = []
    try:
        poly, height, pos = _parse(words, 2, 1, params, used, lines)
    except (ValueError, IndexError, KeyError, RecursionError):
        return None
    if pos != len(words) - 8 or height > 24 or not lines or len(used) != len(params):
        return None
    if any(abs(v) > 10**6 for v in poly.values()):
        return None
    return n, *lines[0], tuple(poly.get(k, 0) for k in _KEYS)
