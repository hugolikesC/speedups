"""Optional first pass for prechecked rounded sums. None requests full parsing."""

# Encode x**i * y**j as 4*(i+j)+j. Products add codes, and any sum
# of codes for a product above degree three is at least 16.
_ORDER = (0, 4, 5, 8, 9, 10, 12, 13, 14, 15)
_PRECEDENCE = {"+": 1, "-": 1, "*": 2, "//": 2, "^": 3}
_LIMIT = 10**15
_WIDE = 10**60


def _product(left, right):
    out = {}
    for i, a in left.items():
        for j, b in right.items():
            key = i + j
            if key >= 16:
                raise ValueError
            value = out.get(key, 0) + a*b
            # Conservatively decline even an oversized partial coefficient.
            if abs(value) > _WIDE:
                raise ValueError
            if value:
                out[key] = value
            else:
                out.pop(key, None)
    return out


def _combine(left, right, sign):
    # Operand dictionaries are private to each occurrence in the source.
    for key, value in right.items():
        v = left.get(key, 0) + sign*value
        if abs(v) > _WIDE:
            raise ValueError
        if v:
            left[key] = v
        else:
            left.pop(key, None)
    return left


def _parse(source, params):
    # Mark double operators before splitting single ones. A caret cannot
    # occur in the input alphabet. Never concatenate fragments across spaces.
    words = (source.replace("**", " ^ ").replace("//", " // ")
             .replace("*", " * ").replace("+", " + ").replace("-", " - ")
             .replace("(", " ( ").replace(")", " ) ").split())
    if words[:2] != ["sum", "("] or words[-8:] != [
            "for", "x", "in", "range", "(", "n", ")", ")"]:
        return None
    # Each expression node takes at least one token. Parentheses count
    # against this conservative budget as well. Keep 'for' as a sentinel.
    end = len(words) - 8
    if not 1 <= end - 2 <= 191:
        return None
    pos = 2
    used = {"n"}
    first = None
    floors = 0

    def expression(level=1):
        nonlocal pos, floors, first
        prior = floors
        token = words[pos]
        pos += 1
        if token == "(":
            left, height = expression()
            if words[pos] != ")":
                raise ValueError
            pos += 1
        elif token == "+" or token == "-":
            # Python binds exponentiation more tightly than a leading sign.
            left, height = expression(3)
            height += 1
            if token == "-":
                left = {key: -v for key, v in left.items()}
        elif token == "x":
            left, height = {4: 1}, 1
        else:
            if token.isdecimal():
                if len(token) > 16 or len(token) > 1 and token[0] == "0":
                    raise ValueError
                v = int(token)
            else:
                if token == "n" or not token[0].isalpha() or not token.isidentifier():
                    raise ValueError
                v = params[token]
                used.add(token)
            if type(v) is not int or abs(v) > _LIMIT:
                raise ValueError
            left, height = ({0: v} if v else {}), 1

        while (rank := _PRECEDENCE.get(words[pos], 0)) >= level:
            op = words[pos]
            pos += 1
            if op == "^":
                # Only a bare one-digit exponent is supported. A chain of
                # powers would give the first power a nonliteral exponent.
                exponent = words[pos]
                pos += 1
                if exponent not in ("0", "1", "2", "3") or words[pos] == "^":
                    raise ValueError
                if exponent == "0":
                    left = {0: 1}
                elif exponent != "1":
                    square = _product(left, left)
                    left = square if exponent == "2" else _product(square, left)
                height += 1
                continue
            right, other = expression(rank + 1)
            height = max(height, other) + 1
            if op == "//":
                # Count floor occurrences even if multiplication by zero
                # or a zero power has removed them from the polynomial.
                if floors != prior or left.keys() - {0, 4} or right.keys() != {0}:
                    raise ValueError
                a, b, d = left.get(4, 0), left.get(0, 0), right[0]
                if not 0 < d <= _LIMIT or abs(a) > _LIMIT or abs(b) > _LIMIT:
                    raise ValueError
                if first is None:
                    first = (a, b, d)
                else:
                    slope, offset, divisor = first
                    if a*divisor != slope*d or b*divisor != offset*d:
                        raise ValueError
                floors += 1
                left = {5: 1}
            elif op == "*":
                left = _product(left, right)
            else:
                left = _combine(left, right, 1 if op == "+" else -1)
        if height > 24:
            raise ValueError
        return left, height

    try:
        terms, _ = expression()
    finally:
        # Break the recursive closure so it releases tokens and parameters.
        del expression
    if pos != end or first is None or len(used) != len(params):
        return None
    if any(abs(v) > 10**6 for v in terms.values()):
        return None
    return (params["n"], *first, tuple(terms.get(key, 0) for key in _ORDER))


def read(source, params):
    """Use the caller's prechecked alphabet and legal parameter names."""
    if type(source) is not str or type(params) is not dict:
        return None
    if not 1 <= len(params) <= 64 or not 1 <= len(source) <= 1024:
        return None
    if "//" not in source or "^" in source or not source.isascii():
        return None
    if any(ch in source for ch in "\t\r\n\v\f\x1c\x1d\x1e\x1f"):
        return None
    n = params.get("n")
    if type(n) is not int or not 0 <= n <= _LIMIT:
        return None
    try:
        return _parse(source, params)
    except (ValueError, KeyError, IndexError, RecursionError):
        return None
