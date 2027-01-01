"""Read short rounded sums directly and defer other forms to the general reader.

The outer form must be sum(body for x in range(n)) with ordinary token
boundaries. Only the body may have extra parentheses. Expressions use
decimal integers, prechecked parameters, x, signs, sums, products, literal
powers up to three and a single rational line rounded by floor division.
"""

import keyword

from ._reserved import _RESERVED

_LIMIT = 10**15
_INTERMEDIATE = 10**60
# Pack a monomial as 4 * total degree + power of y. Products add codes.
# Any product of degree above three has a code of at least 16.
_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_PRECEDENCE = {"+": 1, "-": 1, "*": 2, "%": 2, "^": 4}


def _product(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            k = i + j
            if k >= 16:
                raise ValueError
            value = out.get(k, 0) + a * b
            # Conservatively bound even partial coefficients within a product.
            if abs(value) > _INTERMEDIATE:
                raise ValueError
            if value:
                out[k] = value
            else:
                del out[k]
    return out


def _floor(top, bottom):
    if top.keys() - {0, 4} or len(bottom) != 1:
        raise ValueError
    a, b, d = top.get(4, 0), top.get(0, 0), bottom.get(0, 0)
    if not 1 <= d <= _LIMIT or abs(a) > _LIMIT or abs(b) > _LIMIT:
        raise ValueError
    return a, b, d


def _parse(words, i, minimum, params, used):
    """Return a polynomial, its tree height, its first rounded line and the next index."""
    token = words[i]
    i += 1
    height = 1
    line = None
    if token == "(":
        left, height, line, i = _parse(words, i, 1, params, used)
        if words[i] != ")":
            raise ValueError
        i += 1
    elif token == "x":
        left = {4: 1}
    elif token == "-" or token == "+":
        # Unary signs bind below exponentiation and above multiplication.
        left, h, line, i = _parse(words, i, 3, params, used)
        height = h + 1
        if token == "-":
            for key in left:
                left[key] = -left[key]
    else:
        if token.isdecimal():
            if len(token) > 16 or (len(token) > 1 and token[0] == "0"):
                raise ValueError
            value = int(token)
        else:
            if token == "n" or not token[0].isalpha():
                raise ValueError
            value = params[token]
            used.add(token)
        if abs(value) > _LIMIT:
            raise ValueError
        left = {0: value} if value else {}

    while (rank := _PRECEDENCE.get(words[i], 0)) >= minimum:
        op = words[i]
        i += 1
        if op == "^":
            # Parentheses can wrap a literal. A chain would make the right
            # operand a power expression instead of a literal.
            start = i
            while words[i] == "(":
                i += 1
            groups = i - start
            power = words[i]
            i += 1
            while groups:
                if words[i] != ")":
                    raise ValueError
                i += 1
                groups -= 1
            if power not in ("0", "1", "2", "3") or words[i] == "^":
                raise ValueError
            height += 1
            if power == "0":
                left = {0: 1}
            elif power != "1":
                square = _product(left, left)
                left = square if power == "2" else _product(square, left)
            continue

        right, h, other, i = _parse(words, i, rank + 1, params, used)
        height = max(height, h) + 1
        # Keep line information even when its polynomial cancels or is raised to zero.
        if op == "%":
            if line is not None or other is not None:
                raise ValueError
            line = _floor(left, right)
            left = {5: 1}
            continue
        if line is None:
            line = other
        elif other is not None and line != other:
            a, b, d = line
            p, q, r = other
            if a * r != p * d or b * r != q * d:
                raise ValueError
        if op == "*":
            left = _product(left, right)
        else:
            sign = 1 if op == "+" else -1
            for key, coefficient in right.items():
                value = left.get(key, 0) + sign * coefficient
                if abs(value) > _INTERMEDIATE:
                    raise ValueError
                if value:
                    left[key] = value
                else:
                    del left[key]

    if height > 24:
        raise ValueError
    return left, height, line, i


def _try_read(source, params):
    """Use the caller's prechecked names and integer parameters. Never run source."""
    if not 1 <= len(source) <= 1024 or not source.isascii() or not source.isprintable():
        return None
    if "^" in source or "%" in source or not 1 <= len(params) <= 64:
        return None
    # Shield contiguous two-character operators before splitting single characters.
    text = source.replace("**", " ^ ").replace("//", " % ")
    words = (text.replace("(", " ( ").replace(")", " ) ").replace("*", " * ")
             .replace("+", " + ").replace("-", " - ").split())
    end = len(words) - 8
    if end <= 2 or words[:2] != ["sum", "("]:
        return None
    if words[end:] != ["for", "x", "in", "range", "(", "n", ")", ")"]:
        return None
    # Each non-parenthesis body token is one node. Count parentheses only
    # for long inputs and conservatively limit all grouping pairs to 160.
    if end > 193:
        pairs = words.count("(") - 2
        if pairs > 160 or end - 2 - 2 * pairs > 191:
            return None
    used = {"n"}
    try:
        n = params["n"]
        if not 0 <= n <= _LIMIT:
            return None
        terms, _, line, i = _parse(words, 2, 1, params, used)
        if i != end or line is None or len(used) != len(params):
            return None
        for coefficient in terms.values():
            if abs(coefficient) > 10**6:
                return None
        return n, *line, tuple(terms.get(k, 0) for k in _ORDER)
    except (ValueError, KeyError, IndexError, RecursionError):
        return None


def read(source, params):
    """Check the public input contract before attempting the restricted reader."""
    if type(source) is not str or type(params) is not dict:
        raise TypeError("expected a plain expression string and parameter dictionary")
    if not 1 <= len(source) <= 1024 or not source.isascii():
        raise ValueError("use at most 1024 ASCII characters")
    if any(not (ch.isalnum() or ch in "_ ()+-*/") for ch in source):
        raise ValueError("unexpected character in sum")
    if not 1 <= len(params) <= 64:
        raise ValueError("expected 1 to 64 parameters")
    for key, value in params.items():
        if type(key) is not str or type(value) is not int:
            raise TypeError("use plain parameter names and integer values")
        if (not 1 <= len(key) <= 1024 or not key.isascii() or not key[0].isalpha()
                or not key.isidentifier() or keyword.iskeyword(key) or key == "x" or key in _RESERVED):
            raise ValueError("invalid parameter name")
        if abs(value) > _LIMIT:
            raise ValueError("parameter exceeds 10**15 in magnitude")
    if "n" not in params:
        raise ValueError("missing n")
    args = _try_read(source.strip(" "), params)
    if args is None:
        from ._rounded_query import read as fallback
        return fallback(source, params)
    return args
